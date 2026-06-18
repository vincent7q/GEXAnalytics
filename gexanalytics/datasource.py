"""Market-data access via yfinance (SPEC §1, §3.3).

Network I/O is isolated here behind a small interface so the capture
orchestration can be unit-tested with a fake source.
"""

from __future__ import annotations

import datetime as dt
import logging
import math
from typing import Protocol

from .models import OptionContract

log = logging.getLogger(__name__)

_DAYS_PER_YEAR = 365.0


def _clean_number(value, default: float = 0.0) -> float:
    """Coerce a yfinance cell to a finite float.

    yfinance returns NaN (and occasionally None) for openInterest /
    impliedVolatility on illiquid strikes. NaN is truthy in Python, so a plain
    ``value or 0`` does NOT filter it — left unchecked it poisons every Net-GEX
    sum into NaN. Convert NaN/None/non-finite to *default*.
    """
    if value is None:
        return default
    try:
        f = float(value)
    except (TypeError, ValueError):
        return default
    return f if math.isfinite(f) else default


class DataSource(Protocol):
    def fetch_spot(self, symbol: str) -> float: ...
    def fetch_option_chain(self, symbol: str, capture_date: dt.date) -> list[OptionContract]: ...
    def fetch_intraday_bars(self, symbol: str, interval: str) -> list[tuple]: ...


def _years_to_expiry(expiration: str, capture_date: dt.date) -> float:
    exp = dt.date.fromisoformat(expiration)
    return max((exp - capture_date).days, 0) / _DAYS_PER_YEAR


class YFinanceSource:
    """Concrete DataSource backed by yfinance."""

    def __init__(self) -> None:
        import yfinance as yf  # imported lazily so tests need not install it

        self._yf = yf

    def fetch_spot(self, symbol: str) -> float:
        ticker = self._yf.Ticker(symbol)
        try:
            price = float(ticker.fast_info["lastPrice"])
            if price > 0:
                return price
        except Exception:  # noqa: BLE001 - fall back to history below
            pass
        hist = ticker.history(period="1d")
        if hist.empty:
            raise ValueError(f"No spot price available for {symbol}")
        return float(hist["Close"].iloc[-1])

    def fetch_option_chain(self, symbol: str, capture_date: dt.date) -> list[OptionContract]:
        ticker = self._yf.Ticker(symbol)
        contracts: list[OptionContract] = []
        for expiration in ticker.options:
            t_years = _years_to_expiry(expiration, capture_date)
            chain = ticker.option_chain(expiration)
            for df, opt_type in ((chain.calls, "C"), (chain.puts, "P")):
                for row in df.itertuples(index=False):
                    contracts.append(
                        OptionContract(
                            expiration=expiration,
                            strike=float(row.strike),
                            option_type=opt_type,
                            open_interest=_clean_number(getattr(row, "openInterest", 0.0)),
                            implied_vol=_clean_number(getattr(row, "impliedVolatility", 0.0)),
                            t_years=t_years,
                        )
                    )
        return contracts

    def fetch_intraday_bars(self, symbol: str, interval: str) -> list[tuple]:
        ticker = self._yf.Ticker(symbol)
        hist = ticker.history(period="1d", interval=interval)
        bars: list[tuple] = []
        for ts, row in hist.iterrows():
            bars.append(
                (
                    ts.isoformat(),
                    float(row["Open"]),
                    float(row["High"]),
                    float(row["Low"]),
                    float(row["Close"]),
                    float(row["Volume"]),
                )
            )
        return bars
