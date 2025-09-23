from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import sys

import pandas as pd
from fastapi.testclient import TestClient

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.main import _get_ticker, app  # noqa: E402


client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@patch("app.main.yf.Ticker")
def test_stock_overview(mock_ticker) -> None:
    _get_ticker.cache_clear()
    mock_ticker.return_value.fast_info = {"lastPrice": 100.0, "regularMarketTime": pd.Timestamp("2024-01-01")}

    response = client.get("/stock/AAPL")

    assert response.status_code == 200
    data = response.json()
    assert data["symbol"] == "AAPL"
    assert data["last_price"] == 100.0
    assert data["regular_market_time"].startswith("2024-01-01")


@patch("app.main.yf.Ticker")
def test_stock_history(mock_ticker) -> None:
    _get_ticker.cache_clear()
    history = pd.DataFrame(
        {
            "Datetime": pd.date_range("2024-01-01", periods=2, freq="min"),
            "Open": [1.0, 1.5],
            "High": [1.2, 1.6],
            "Low": [0.9, 1.4],
            "Close": [1.1, 1.55],
            "Volume": [100, 200],
            "Dividends": [0.0, 0.0],
            "Stock Splits": [0.0, 0.0],
        }
    )
    mock_ticker.return_value.history.return_value = history

    response = client.get("/stock/TSLA/history")

    assert response.status_code == 200
    records = response.json()["records"]
    assert len(records) == 2
    assert records[0]["Open"] == 1.0


@patch("app.main.yf.Ticker")
def test_stock_insights(mock_ticker) -> None:
    _get_ticker.cache_clear()
    history = pd.DataFrame(
        {
            "Close": [1, 2, 3, 4],
            "Volume": [100, 150, 120, 130],
        },
        index=pd.date_range("2024-01-01", periods=4, freq="D"),
    )
    mock_ticker.return_value.history.return_value = history

    response = client.get("/stock/MSFT/insights")

    assert response.status_code == 200
    insights = response.json()["insights"]
    assert insights["latest_close"] == 4.0
    assert insights["moving_average_20"] == history["Close"].tail(20).mean()


@patch("app.main.yf.Ticker")
def test_stock_chart(mock_ticker) -> None:
    _get_ticker.cache_clear()
    history = pd.DataFrame(
        {
            "Open": [100, 101, 102],
            "High": [101, 102, 103],
            "Low": [99, 100, 101],
            "Close": [100.5, 101.5, 102.5],
            "Volume": [1000, 1100, 1200],
        },
        index=pd.date_range("2024-01-01", periods=3, freq="h"),
    )
    mock_ticker.return_value.history.return_value = history

    response = client.get("/stock/AAPL/chart")

    assert response.status_code == 200
    payload = response.json()["chart"]
    assert len(payload["records"]) == 3
    assert "sma_20" in payload["sma"]
    assert "ema_12" in payload["ema"]
    assert len(payload["rsi"]) == 3


@patch("app.main.yf.Ticker")
def test_stock_options(mock_ticker) -> None:
    _get_ticker.cache_clear()
    calls = pd.DataFrame(
        {
            "contractSymbol": ["AAPL240621C00100000"],
            "strike": [100.0],
            "lastPrice": [5.0],
            "bid": [4.9],
            "ask": [5.1],
            "change": [0.1],
            "percentChange": [2.0],
            "volume": [200],
            "openInterest": [500],
            "impliedVolatility": [0.25],
            "inTheMoney": [True],
        }
    )
    puts = pd.DataFrame(
        {
            "contractSymbol": ["AAPL240621P00100000"],
            "strike": [100.0],
            "lastPrice": [3.0],
            "bid": [2.9],
            "ask": [3.1],
            "change": [-0.1],
            "percentChange": [-3.0],
            "volume": [150],
            "openInterest": [400],
            "impliedVolatility": [0.22],
            "inTheMoney": [False],
        }
    )

    mock_ticker.return_value.options = ["2024-06-21"]
    mock_ticker.return_value.option_chain.return_value = SimpleNamespace(calls=calls, puts=puts)

    response = client.get("/stock/AAPL/options")

    assert response.status_code == 200
    data = response.json()
    assert data["expiration"] == "2024-06-21"
    assert data["highlights"]["most_active_call"]["volume"] == 200


@patch("app.main.yf.Ticker")
def test_stock_analyst_price_targets(mock_ticker) -> None:
    _get_ticker.cache_clear()
    mock_ticker.return_value.get_analyst_price_target.return_value = {
        "targetHigh": 200.0,
        "targetLow": 150.0,
        "targetMean": 180.0,
        "targetMedian": 175.0,
    }

    response = client.get("/stock/AAPL/analyst-price-targets")

    assert response.status_code == 200
    payload = response.json()["analyst_price_targets"]
    assert payload["targetHigh"] == 200.0


@patch("app.main.yf.Ticker")
def test_stock_trading_ideas(mock_ticker) -> None:
    _get_ticker.cache_clear()
    history = pd.DataFrame(
        {
            "Close": [100, 101, 102, 103, 104, 105],
        },
        index=pd.date_range("2024-01-01", periods=6, freq="D"),
    )
    mock_ticker.return_value.history.return_value = history

    response = client.get("/stock/AAPL/ideas")

    assert response.status_code == 200
    payload = response.json()
    assert payload["latest_close"] == 105.0
    assert payload["trend"] in {"bullish", "bearish"}
