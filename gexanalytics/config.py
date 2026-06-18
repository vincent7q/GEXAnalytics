"""Runtime configuration.

Defaults match SPEC §4.1. Every value can be overridden via an environment
variable (prefix ``GEX_``) so the daemon can be tuned on the server without code
changes. All scheduling is reasoned about in UTC (SPEC §1, §4).
"""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    # Daily capture run time, expressed in UTC as "HH:MM".
    # Default 22:00 UTC == 17:00 EST / 18:00 EDT — always after the 16:00 ET
    # cash close regardless of US daylight saving (SPEC §4.1).
    run_time_utc: str = "22:00"

    # Watchlist file (PRD §6) — single source of truth for tracked symbols.
    stocklist_path: str = "stocklist.txt"

    # Single SQLite database file (PRD §5.2).
    db_path: str = "gex.db"

    # Intraday OHLCV bar interval for the price time series (PRD §5.1).
    intraday_interval: str = "15m"

    # Trading-calendar name for the trading-day gate (pandas-market-calendars).
    market_calendar: str = "NYSE"

    # Annualised risk-free rate used in the BSM gamma calculation (SPEC §2.1).
    risk_free_rate: float = 0.04

    @property
    def run_hour(self) -> int:
        return int(self.run_time_utc.split(":")[0])

    @property
    def run_minute(self) -> int:
        return int(self.run_time_utc.split(":")[1])

    @classmethod
    def from_env(cls) -> "Config":
        """Build a Config, overriding defaults from GEX_* environment variables."""
        d = cls()
        return cls(
            run_time_utc=os.environ.get("GEX_RUN_TIME_UTC", d.run_time_utc),
            stocklist_path=os.environ.get("GEX_STOCKLIST_PATH", d.stocklist_path),
            db_path=os.environ.get("GEX_DB_PATH", d.db_path),
            intraday_interval=os.environ.get("GEX_INTRADAY_INTERVAL", d.intraday_interval),
            market_calendar=os.environ.get("GEX_MARKET_CALENDAR", d.market_calendar),
            risk_free_rate=float(os.environ.get("GEX_RISK_FREE_RATE", d.risk_free_rate)),
        )
