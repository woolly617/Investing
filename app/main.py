"""FastAPI application providing live stock analysis via Yahoo Finance."""

from datetime import datetime
from functools import lru_cache
from typing import Any, Dict, Optional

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

    history = history.reset_index()
    history["Datetime"] = history["Datetime"].map(_format_timestamp)

    records = history[
        ["Datetime", "Open", "High", "Low", "Close", "Volume", "Dividends", "Stock Splits"]
    ].to_dict(orient="records")

    return {"symbol": symbol.upper(), "records": records}


@app.get("/stock/{symbol}/insights")
def stock_insights(symbol: str) -> Dict[str, Any]:
    """Calculate high-level insights for the given symbol."""

    ticker = _get_ticker(symbol)
    history = ticker.history(period="1mo", interval="1d")

    if history.empty:
        raise HTTPException(status_code=404, detail="Unable to fetch historical data for insights")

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
