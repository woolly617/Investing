"""Technical analysis helper functions."""
from __future__ import annotations

from typing import Dict

import pandas as pd

__all__ = [
    "calculate_sma",
    "calculate_ema",
    "calculate_rsi",
    "calculate_macd",
    "compile_indicators",
]


def _validate_window(window: int) -> None:
    if window <= 0:
        raise ValueError("window must be positive")


def calculate_sma(series: pd.Series, window: int) -> pd.Series:
    """Simple moving average."""

    _validate_window(window)
    return series.rolling(window=window, min_periods=window).mean()


def calculate_ema(series: pd.Series, window: int) -> pd.Series:
    """Exponential moving average."""

    _validate_window(window)
    return series.ewm(span=window, adjust=False).mean()


def calculate_rsi(series: pd.Series, window: int = 14) -> pd.Series:
    """Relative Strength Index (RSI)."""

    _validate_window(window)
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / window, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / window, adjust=False).mean()
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi.fillna(0)


def calculate_macd(series: pd.Series) -> pd.DataFrame:
    """Moving Average Convergence Divergence."""

    ema_fast = calculate_ema(series, 12)
    ema_slow = calculate_ema(series, 26)
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=9, adjust=False).mean()
    histogram = macd_line - signal_line
    return pd.DataFrame(
        {
            "macd": macd_line,
            "macd_signal": signal_line,
            "macd_hist": histogram,
        }
    )


def compile_indicators(data: pd.DataFrame, price_column: str = "Close") -> pd.DataFrame:
    """Append a curated set of indicators to ``data``."""

    if price_column not in data:
        raise KeyError(f"DataFrame missing required column '{price_column}'")

    price_series = data[price_column]
    indicators: Dict[str, pd.Series | pd.DataFrame] = {
        "sma_20": calculate_sma(price_series, 20),
        "sma_50": calculate_sma(price_series, 50),
        "ema_12": calculate_ema(price_series, 12),
        "ema_26": calculate_ema(price_series, 26),
        "rsi_14": calculate_rsi(price_series, 14),
    }

    macd_df = calculate_macd(price_series)
    for column in macd_df:
        indicators[column] = macd_df[column]

    result = data.copy()
    for name, series in indicators.items():
        result[name] = series
    return result
