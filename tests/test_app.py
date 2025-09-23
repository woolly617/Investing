from pathlib import Path
from unittest.mock import patch
import sys

import pandas as pd
from fastapi.testclient import TestClient

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.main import app  # noqa: E402


client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@patch("app.main.yf.Ticker")
def test_stock_overview(mock_ticker) -> None:
    mock_ticker.return_value.fast_info = {"lastPrice": 100.0, "regularMarketTime": pd.Timestamp("2024-01-01")}

    response = client.get("/stock/AAPL")

    assert response.status_code == 200
    data = response.json()
    assert data["symbol"] == "AAPL"
    assert data["last_price"] == 100.0
    assert data["regular_market_time"].startswith("2024-01-01")


@patch("app.main.yf.Ticker")
def test_stock_history(mock_ticker) -> None:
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
