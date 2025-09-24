from __future__ import annotations

from typing import Dict

import pandas as pd
import pytest

from src.data.yahoo_client import EquityQuote, YahooFinanceClient, YahooFinanceError


class DummyChain:
    def __init__(self, calls: pd.DataFrame, puts: pd.DataFrame):
        self.calls = calls
        self.puts = puts


class DummyTicker:
    def __init__(self, *, fast_info: Dict[str, float] | None = None, history_df=None, options=None, option_chain=None, info=None):
        self.fast_info = fast_info or {}
        self._history_df = history_df
        self.options = options or []
        self._option_chain = option_chain
        self._info = info or {}

    def history(self, **_kwargs):
        return self._history_df

    def option_chain(self, expiration):
        return self._option_chain(expiration)

    def get_info(self):
        return self._info


@pytest.fixture
def snake_case_fast_info() -> Dict[str, float | str]:
    return {
        "last_price": 123.45,
        "regular_market_change_percent": 1.23,
        "previous_close": 120.00,
        "market_cap": 1_000_000,
        "currency": "USD",
    }


@pytest.fixture
def camel_case_fast_info() -> Dict[str, float | str]:
    return {
        "lastPrice": 123.45,
        "regularMarketChangePercent": 1.23,
        "regularMarketPreviousClose": 120.00,
        "marketCap": 1_000_000,
        "currency": "USD",
    }


@pytest.fixture(autouse=True)
def fast_sleep(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda *_args, **_kwargs: None)


@pytest.mark.parametrize(
    "fast_info_fixture",
    ["snake_case_fast_info", "camel_case_fast_info"],
)
def test_fetch_equity_quote_success(monkeypatch, request, fast_info_fixture):
    fast_info = request.getfixturevalue(fast_info_fixture)

    def ticker_factory(symbol):  # pylint: disable=unused-argument
        return DummyTicker(fast_info=fast_info)

    monkeypatch.setattr("yfinance.Ticker", ticker_factory)

    client = YahooFinanceClient()
    quote = client.fetch_equity_quote("AAPL")

    assert isinstance(quote, EquityQuote)
    assert quote.symbol == "AAPL"
    assert quote.price == pytest.approx(123.45)
    assert quote.change_percent == pytest.approx(1.23)
    assert quote.previous_close == pytest.approx(120.0)
    assert quote.market_cap == pytest.approx(1_000_000)
    assert quote.currency == "USD"


def test_fetch_historical_data_adds_symbol(monkeypatch):
    history = pd.DataFrame(
        {
            "Close": [100, 101, 102],
            "Volume": [1, 2, 3],
        },
        index=pd.date_range("2024-01-01", periods=3),
    )

    def ticker_factory(symbol):  # pylint: disable=unused-argument
        return DummyTicker(history_df=history)

    monkeypatch.setattr("yfinance.Ticker", ticker_factory)

    client = YahooFinanceClient()
    df = client.fetch_historical_data("MSFT", period="5d", interval="1d")

    assert "symbol" in df.columns
    assert set(df.index.names) == {"date"}
    assert df["symbol"].iloc[0] == "MSFT"


def test_fetch_options_chain_selects_first_expiration(monkeypatch):
    calls_df = pd.DataFrame({"strike": [100], "volume": [50]})
    puts_df = pd.DataFrame({"strike": [95], "volume": [40]})

    def option_chain(expiration):
        assert expiration == "2024-06-21"
        return DummyChain(calls_df, puts_df)

    def ticker_factory(symbol):  # pylint: disable=unused-argument
        return DummyTicker(
            options=["2024-06-21", "2024-07-19"],
            option_chain=lambda expiration: option_chain(expiration),
        )

    monkeypatch.setattr("yfinance.Ticker", ticker_factory)

    client = YahooFinanceClient()
    chain = client.fetch_options_chain("TSLA")

    assert chain["expiration"] == "2024-06-21"
    pd.testing.assert_frame_equal(chain["calls"], calls_df)
    pd.testing.assert_frame_equal(chain["puts"], puts_df)


def test_retry_and_failure(monkeypatch):
    attempts = {"count": 0}

    def ticker_factory(symbol):  # pylint: disable=unused-argument
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise RuntimeError("temporary error")
        fast_info = {"last_price": 100.0}
        return DummyTicker(fast_info=fast_info)

    monkeypatch.setattr("yfinance.Ticker", ticker_factory)

    client = YahooFinanceClient(max_retries=3)
    quote = client.fetch_equity_quote("NFLX")
    assert quote.price == 100.0

    attempts_fail = {"count": 0}

    def failing_factory(symbol):  # pylint: disable=unused-argument
        attempts_fail["count"] += 1
        raise RuntimeError("fatal error")

    monkeypatch.setattr("yfinance.Ticker", failing_factory)

    client = YahooFinanceClient(max_retries=2)
    with pytest.raises(YahooFinanceError):
        client.fetch_equity_quote("GOOG")
    assert attempts_fail["count"] == 2


def test_fetch_key_statistics(monkeypatch):
    info = {
        "shortName": "Mega Corp",
        "sector": "Technology",
        "industry": "Software",
        "beta": 1.1,
        "trailingPE": 25.0,
        "forwardPE": 20.0,
        "priceToBook": 5.0,
        "dividendYield": 0.01,
        "irrelevant": 42,
    }

    def ticker_factory(symbol):  # pylint: disable=unused-argument
        return DummyTicker(info=info)

    monkeypatch.setattr("yfinance.Ticker", ticker_factory)

    client = YahooFinanceClient()
    stats = client.fetch_key_statistics("AMD")

    assert stats["shortName"] == "Mega Corp"
    assert "irrelevant" not in stats
