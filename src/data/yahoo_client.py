"""Utilities for retrieving market data from Yahoo Finance."""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional

import pandas as pd
import yfinance as yf

__all__ = ["YahooFinanceClient", "YahooFinanceError", "EquityQuote"]

logger = logging.getLogger(__name__)


class YahooFinanceError(RuntimeError):
    """Raised when the Yahoo Finance client fails after exhausting retries."""


@dataclass(slots=True)
class EquityQuote:
    """Represents the essential quote data for an equity."""

    symbol: str
    price: float
    change_percent: Optional[float] = None
    previous_close: Optional[float] = None
    market_cap: Optional[float] = None
    currency: Optional[str] = None

    @classmethod
    def from_fast_info(cls, symbol: str, fast_info: Dict[str, Any]) -> "EquityQuote":
        def _first_non_none(*keys: str) -> Any:
            for key in keys:
                value = fast_info.get(key)
                if value is not None:
                    return value
            return None

        price_value = _first_non_none("last_price", "lastPrice")
        if price_value is None:
            raise YahooFinanceError("No price information available in fast_info")

        change_percent = _first_non_none(
            "regular_market_change_percent",
            "regularMarketChangePercent",
        )
        previous_close = _first_non_none("previous_close", "regularMarketPreviousClose")
        market_cap = _first_non_none("market_cap", "marketCap")
        currency = _first_non_none("currency", "currency")

        return cls(
            symbol=symbol.upper(),
            price=float(price_value),
            change_percent=change_percent,
            previous_close=previous_close,
            market_cap=market_cap,
            currency=currency,
        )


class YahooFinanceClient:
    """Thin wrapper around :mod:`yfinance` with retry and throttling support."""

    def __init__(
        self,
        *,
        max_retries: int = 3,
        backoff_factor: float = 0.5,
        throttle_interval: float = 0.25,
    ) -> None:
        if max_retries < 1:
            raise ValueError("max_retries must be at least 1")
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor
        self.throttle_interval = throttle_interval
        self._last_call_time = 0.0

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def fetch_equity_quote(self, symbol: str) -> EquityQuote:
        """Return a real-time quote for ``symbol``.

        Parameters
        ----------
        symbol:
            Ticker symbol recognised by Yahoo Finance.
        """

        def _operation() -> EquityQuote:
            ticker = yf.Ticker(symbol)
            fast_info = dict(getattr(ticker, "fast_info", {}) or {})
            if not fast_info:
                raise YahooFinanceError(f"No fast_info available for {symbol}")
            return EquityQuote.from_fast_info(symbol, fast_info)

        return self._execute_with_retry(_operation)

    def fetch_historical_data(
        self,
        symbol: str,
        *,
        period: str = "1mo",
        interval: str = "1d",
        auto_adjust: bool = True,
    ) -> pd.DataFrame:
        """Return historical OHLCV data for ``symbol``.

        The returned frame always includes a ``symbol`` column for downstream
        joins.
        """

        def _operation() -> pd.DataFrame:
            ticker = yf.Ticker(symbol)
            history = ticker.history(period=period, interval=interval, auto_adjust=auto_adjust)
            if history.empty:
                raise YahooFinanceError(f"No historical data returned for {symbol}")
            history = history.copy()
            history["symbol"] = symbol.upper()
            history.index.name = "date"
            return history

        return self._execute_with_retry(_operation)

    def fetch_options_chain(
        self,
        symbol: str,
        expiration: Optional[str] = None,
    ) -> Dict[str, pd.DataFrame]:
        """Return the options chain for ``symbol``.

        If ``expiration`` is provided the specific chain is returned, otherwise
        the closest expiration available is used.
        """

        def _operation() -> Dict[str, pd.DataFrame]:
            ticker = yf.Ticker(symbol)
            target_expiration = expiration
            if target_expiration is None:
                expirations = getattr(ticker, "options", [])
                if not expirations:
                    raise YahooFinanceError(f"No options expirations for {symbol}")
                target_expiration = expirations[0]
            chain = ticker.option_chain(target_expiration)
            return {
                "expiration": target_expiration,
                "calls": chain.calls.copy(),
                "puts": chain.puts.copy(),
            }

        return self._execute_with_retry(_operation)

    def fetch_key_statistics(self, symbol: str) -> Dict[str, Any]:
        """Return a subset of key statistics for ``symbol``."""

        desired_keys = {
            "shortName",
            "sector",
            "industry",
            "beta",
            "trailingPE",
            "forwardPE",
            "priceToBook",
            "dividendYield",
        }

        def _operation() -> Dict[str, Any]:
            ticker = yf.Ticker(symbol)
            info = dict(ticker.get_info())
            return {key: info.get(key) for key in desired_keys}

        return self._execute_with_retry(_operation)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _execute_with_retry(self, operation):
        last_exception: Optional[Exception] = None
        for attempt in range(1, self.max_retries + 1):
            try:
                self._throttle()
                result = operation()
                logger.debug("YahooFinanceClient operation succeeded on attempt %s", attempt)
                return result
            except Exception as exc:  # pylint: disable=broad-except
                logger.warning("YahooFinanceClient operation failed on attempt %s: %s", attempt, exc)
                last_exception = exc
                if attempt == self.max_retries:
                    raise YahooFinanceError("Yahoo Finance request failed") from exc
                sleep_time = self.backoff_factor * (2 ** (attempt - 1))
                time.sleep(sleep_time)
        raise YahooFinanceError("Yahoo Finance request failed") from last_exception

    def _throttle(self) -> None:
        """Ensure at least ``throttle_interval`` seconds between requests."""

        elapsed = time.monotonic() - self._last_call_time
        if elapsed < self.throttle_interval:
            time.sleep(self.throttle_interval - elapsed)
        self._last_call_time = time.monotonic()
