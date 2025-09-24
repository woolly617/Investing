from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.analysis import technical


def test_sma_and_ema():
    series = pd.Series([1, 2, 3, 4, 5])
    sma = technical.calculate_sma(series, 3)
    ema = technical.calculate_ema(series, 3)

    assert sma.iloc[2] == pytest.approx(2.0)
    assert not np.isnan(ema.iloc[-1])


def test_rsi_bounds():
    series = pd.Series([1, 2, 3, 4, 5, 4, 3, 2, 1])
    rsi = technical.calculate_rsi(series, window=3)
    assert ((rsi >= 0) & (rsi <= 100)).all()


def test_compile_indicators_adds_columns():
    df = pd.DataFrame(
        {
            "Close": np.linspace(100, 110, 15),
            "Volume": np.arange(15),
        }
    )
    enriched = technical.compile_indicators(df)
    expected_cols = {"sma_20", "sma_50", "ema_12", "ema_26", "rsi_14", "macd", "macd_signal", "macd_hist"}
    missing = expected_cols - set(enriched.columns)
    assert not missing
