"""FastAPI application providing live stock analysis via Yahoo Finance."""

from datetime import datetime
from functools import lru_cache
from typing import Any, Dict, Iterable, List, Optional, Tuple

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
import yfinance as yf


app = FastAPI(title="Live Stock Analysis API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@lru_cache(maxsize=256)
def _get_ticker(symbol: str) -> yf.Ticker:
    """Return a cached ticker instance for the requested symbol."""

    return yf.Ticker(symbol)


def _format_timestamp(value: Any) -> Optional[str]:
    """Return an ISO formatted string if ``value`` is a datetime like object."""

    if value is None or pd.isna(value):
        return None

    if isinstance(value, datetime):
        return value.isoformat()

    try:
        return pd.to_datetime(value).to_pydatetime().isoformat()
    except (TypeError, ValueError):
        return None


def _append_datetime_column(frame: pd.DataFrame) -> pd.DataFrame:
    """Ensure a ``Datetime`` column exists for serialized historical frames."""

    frame = frame.copy()
    datetime_column = next((col for col in ("Datetime", "Date") if col in frame.columns), None)

    if datetime_column is None:
        datetime_columns = [
            col
            for col in frame.columns
            if pd.api.types.is_datetime64_any_dtype(frame[col])
            or isinstance(frame[col].dtype, pd.DatetimeTZDtype)
        ]
        if datetime_columns:
            datetime_column = datetime_columns[0]
        elif frame.columns.size:
            first_column = frame.columns[0]
            sample = frame[first_column].iloc[0]
            if isinstance(sample, (datetime, pd.Timestamp)):
                datetime_column = first_column

    if datetime_column is None:
        return frame

    frame["Datetime"] = frame[datetime_column].map(_format_timestamp)

    if datetime_column != "Datetime":
        frame = frame.drop(columns=[datetime_column])

    return frame


def _ensure_not_empty(history: pd.DataFrame, *, error: str) -> pd.DataFrame:
    """Validate that the provided history dataframe contains rows."""

    if history.empty:
        raise HTTPException(status_code=404, detail=error)

    return history


def _calculate_sma(series: pd.Series, windows: Iterable[int]) -> Dict[str, List[Optional[float]]]:
    """Return simple moving averages for each requested window."""

    result: Dict[str, List[Optional[float]]] = {}
    for window in windows:
        sma = series.rolling(window=window, min_periods=1).mean().astype(float)
        result[f"sma_{window}"] = [float(x) if pd.notna(x) else None for x in sma]
    return result


def _calculate_ema(series: pd.Series, spans: Iterable[int]) -> Dict[str, List[Optional[float]]]:
    """Return exponential moving averages for each requested span."""

    result: Dict[str, List[Optional[float]]] = {}
    for span in spans:
        ema = series.ewm(span=span, adjust=False, min_periods=1).mean().astype(float)
        result[f"ema_{span}"] = [float(x) if pd.notna(x) else None for x in ema]
    return result


def _calculate_rsi(prices: pd.Series, period: int = 14) -> List[Optional[float]]:
    """Calculate Relative Strength Index values for the provided price series."""

    if prices.empty:
        return []

    delta = prices.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)

    avg_gain = gain.rolling(window=period, min_periods=period).mean()
    avg_loss = loss.rolling(window=period, min_periods=period).mean()

    # Wilder's smoothing
    avg_gain = avg_gain.combine_first(gain.ewm(alpha=1 / period, adjust=False).mean())
    avg_loss = avg_loss.combine_first(loss.ewm(alpha=1 / period, adjust=False).mean())

    rs = avg_gain / avg_loss.replace({0: np.nan})
    rsi = 100 - (100 / (1 + rs))

    return [float(x) if pd.notna(x) else None for x in rsi]


def _generate_signals(
    closes: pd.Series, short_window: int = 20, long_window: int = 50
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Generate entry and exit signals using a simple moving average crossover strategy."""

    if closes.empty:
        return [], []

    short_ma = closes.rolling(short_window, min_periods=1).mean()
    long_ma = closes.rolling(long_window, min_periods=1).mean()

    signal = (short_ma > long_ma).astype(int)
    positions = signal.diff().fillna(0)

    entries = []
    exits = []

    for timestamp, change in positions.items():
        iso_time = _format_timestamp(timestamp)
        if change == 1:
            entries.append({"time": iso_time, "price": float(closes.loc[timestamp])})
        elif change == -1:
            exits.append({"time": iso_time, "price": float(closes.loc[timestamp])})

    return entries, exits


@app.get("/health")
def health() -> Dict[str, str]:
    """Basic endpoint used for health checks."""

    return {"status": "ok"}


@app.get("/stock/{symbol}")
def stock_overview(symbol: str) -> Dict[str, Any]:
    """Return a summary of the given stock symbol."""

    ticker = _get_ticker(symbol)
    info = ticker.fast_info

    if not info:
        raise HTTPException(status_code=404, detail=f"Symbol '{symbol}' not found")

    return {
        "symbol": symbol.upper(),
        "currency": info.get("currency"),
        "last_price": info.get("lastPrice"),
        "open": info.get("open"),
        "previous_close": info.get("previousClose"),
        "day_low": info.get("dayLow"),
        "day_high": info.get("dayHigh"),
        "year_low": info.get("yearLow"),
        "year_high": info.get("yearHigh"),
        "volume": info.get("volume"),
        "market_cap": info.get("marketCap"),
        "regular_market_time": _format_timestamp(info.get("regularMarketTime")),
    }


@app.get("/stock/{symbol}/history")
def stock_history(
    symbol: str,
    period: str = Query("1d", description="Period of data to download, e.g. 1d,5d,1mo"),
    interval: str = Query("5m", description="Sampling interval, e.g. 1m,5m,1h,1d"),
) -> Dict[str, Any]:
    """Return recent historical pricing data for the given symbol."""

    ticker = _get_ticker(symbol)

    try:
        history = ticker.history(period=period, interval=interval)
    except ValueError as exc:  # invalid combinations raise ValueError
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if history.empty:
        raise HTTPException(status_code=404, detail="No data returned for the given parameters")

    history = _append_datetime_column(history.reset_index())

    records = history[
        ["Datetime", "Open", "High", "Low", "Close", "Volume", "Dividends", "Stock Splits"]
    ].to_dict(orient="records")

    return {"symbol": symbol.upper(), "records": records}


@app.get("/stock/{symbol}/insights")
def stock_insights(symbol: str) -> Dict[str, Any]:
    """Calculate high-level insights for the given symbol."""

    ticker = _get_ticker(symbol)
    history = ticker.history(period="1mo", interval="1d")

    history = _ensure_not_empty(
        history,
        error="Unable to fetch historical data for insights",
    )

    history = history.dropna(subset=["Close"])
    close_prices = history["Close"]

    returns = close_prices.pct_change().dropna()
    volatility = float(returns.std() * (252 ** 0.5)) if not returns.empty else None
    average_volume = float(history["Volume"].mean()) if "Volume" in history else None

    return {
        "symbol": symbol.upper(),
        "insights": {
            "latest_close": float(close_prices.iloc[-1]),
            "moving_average_20": float(close_prices.tail(20).mean()),
            "moving_average_50": float(close_prices.tail(50).mean()) if close_prices.size >= 50 else None,
            "volatility_annualized": volatility,
            "average_volume": average_volume,
        },
    }


@app.get("/stock/{symbol}/chart")
def stock_chart(
    symbol: str,
    period: str = Query("5d", description="Period of data to download, e.g. 1d,5d,1mo"),
    interval: str = Query("30m", description="Sampling interval, e.g. 1m,5m,1h,1d"),
    sma_windows: Tuple[int, ...] = Query((20, 50), description="Simple moving average windows"),
    ema_spans: Tuple[int, ...] = Query((12, 26), description="Exponential moving average spans"),
) -> Dict[str, Any]:
    """Return data for charting along with moving averages and RSI."""

    ticker = _get_ticker(symbol)

    try:
        history = ticker.history(period=period, interval=interval)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    history = _ensure_not_empty(
        history,
        error="No historical data available for charting",
    ).dropna(subset=["Close"])

    history = _append_datetime_column(history.reset_index())

    closes = history["Close"].reset_index(drop=True)

    sma = _calculate_sma(closes, sma_windows)
    ema = _calculate_ema(closes, ema_spans)
    rsi = _calculate_rsi(closes)

    chart_data = history[
        ["Datetime", "Open", "High", "Low", "Close", "Volume"]
    ].to_dict(orient="records")

    return {
        "symbol": symbol.upper(),
        "chart": {
            "records": chart_data,
            "sma": sma,
            "ema": ema,
            "rsi": rsi,
        },
    }


@app.get("/stock/{symbol}/options")
def stock_options(
    symbol: str,
    expiration: Optional[str] = Query(
        None,
        description="Specific expiration date to fetch; defaults to the nearest expiration",
    ),
) -> Dict[str, Any]:
    """Return options chain data and high level analytics for a symbol."""

    ticker = _get_ticker(symbol)
    expirations = list(getattr(ticker, "options", []) or [])

    if not expirations:
        raise HTTPException(status_code=404, detail="No options expirations available for this symbol")

    if expiration is None:
        expiration = expirations[0]
    elif expiration not in expirations:
        raise HTTPException(status_code=400, detail="Requested expiration is not available")

    chain = ticker.option_chain(expiration)

    def _format_option_frame(frame: pd.DataFrame) -> List[Dict[str, Any]]:
        frame = frame.fillna(value=pd.NA)
        keep_columns = [
            "contractSymbol",
            "strike",
            "lastPrice",
            "bid",
            "ask",
            "change",
            "percentChange",
            "volume",
            "openInterest",
            "impliedVolatility",
            "inTheMoney",
        ]
        result = []
        for _, row in frame.iterrows():
            payload = {}
            for column in keep_columns:
                value = row.get(column)
                if isinstance(value, (np.generic, np.floating, np.integer)):
                    payload[column] = float(value)
                elif pd.isna(value):
                    payload[column] = None
                else:
                    payload[column] = value
            result.append(payload)
        return result

    calls = _format_option_frame(chain.calls)
    puts = _format_option_frame(chain.puts)

    def _most_active(options: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        if not options:
            return None
        sorted_options = sorted(options, key=lambda item: item.get("volume") or 0, reverse=True)
        return sorted_options[0]

    return {
        "symbol": symbol.upper(),
        "expiration": expiration,
        "available_expirations": expirations,
        "calls": calls,
        "puts": puts,
        "highlights": {
            "most_active_call": _most_active(calls),
            "most_active_put": _most_active(puts),
        },
    }


@app.get("/stock/{symbol}/analyst-price-targets")
def stock_analyst_price_targets(symbol: str) -> Dict[str, Any]:
    """Return analyst price target data for the given symbol."""

    ticker = _get_ticker(symbol)

    targets = ticker.get_analyst_price_target()

    if not targets:
        raise HTTPException(status_code=404, detail="No analyst price target data available")

    try:
        payload = {key: float(value) if value is not None else None for key, value in targets.items()}
    except AttributeError:
        raise HTTPException(status_code=500, detail="Unexpected analyst target format")

    return {"symbol": symbol.upper(), "analyst_price_targets": payload}


@app.get("/stock/{symbol}/ideas")
def stock_trading_ideas(symbol: str) -> Dict[str, Any]:
    """Generate trading ideas, entry and exit points based on technical indicators."""

    ticker = _get_ticker(symbol)
    history = ticker.history(period="6mo", interval="1d")
    history = _ensure_not_empty(
        history,
        error="Unable to build trading ideas without historical data",
    ).dropna(subset=["Close"])

    entries, exits = _generate_signals(history["Close"])
    rsi_values = _calculate_rsi(history["Close"])
    latest_rsi = rsi_values[-1] if rsi_values else None

    idea: str
    if latest_rsi is None:
        idea = "Insufficient data for a momentum-based idea."
    elif latest_rsi < 30:
        idea = "RSI suggests the stock is oversold; consider monitoring for a bounce."
    elif latest_rsi > 70:
        idea = "RSI suggests the stock is overbought; consider waiting for a pullback."
    else:
        idea = "RSI is neutral; rely on trend and moving average crossovers for decisions."

    latest_close = float(history["Close"].iloc[-1])
    trend = "bullish" if history["Close"].iloc[-1] > history["Close"].rolling(50, min_periods=1).mean().iloc[-1] else "bearish"

    return {
        "symbol": symbol.upper(),
        "latest_close": latest_close,
        "trend": trend,
        "rsi": latest_rsi,
        "entries": entries,
        "exits": exits,
        "idea": idea,
    }
