"""Self-scheduling daemon loop (PRD §10, SPEC §4).

No external scheduler: the process computes its own next run time and sleeps
until then. All timing is in UTC; the trading-day decision uses the symbol's US
market calendar date.
"""

from __future__ import annotations

import datetime as dt
import logging
import time
from zoneinfo import ZoneInfo

import pandas_market_calendars as mcal

from .capture import run_capture
from .config import Config
from .datasource import YFinanceSource
from .storage import connect
from .watchlist import load_watchlist

log = logging.getLogger(__name__)

_EASTERN = ZoneInfo("America/New_York")


def next_run_datetime(now_utc: dt.datetime, run_hour: int, run_minute: int) -> dt.datetime:
    """Next UTC datetime at ``run_hour:run_minute``; today if still ahead, else tomorrow."""
    candidate = now_utc.replace(hour=run_hour, minute=run_minute, second=0, microsecond=0)
    if candidate <= now_utc:
        candidate += dt.timedelta(days=1)
    return candidate


def capture_date_for(run_utc: dt.datetime) -> dt.date:
    """The US/Eastern calendar date of a run (the trading session being captured)."""
    return run_utc.astimezone(_EASTERN).date()


def is_trading_day(day: dt.date, calendar: str = "NYSE") -> bool:
    """True if *day* is a session on the given market calendar (weekend/holiday aware)."""
    cal = mcal.get_calendar(calendar)
    schedule = cal.schedule(start_date=day.isoformat(), end_date=day.isoformat())
    return not schedule.empty


def run_once(config: Config, capture_date: dt.date | None = None) -> dict[str, str]:
    """Execute a single capture run for all watchlist symbols. Returns per-symbol status."""
    if capture_date is None:
        capture_date = capture_date_for(dt.datetime.now(dt.timezone.utc))
    symbols = load_watchlist(config.stocklist_path)
    log.info("Capture run for %s (%d symbols): %s", capture_date, len(symbols), ", ".join(symbols))
    conn = connect(config.db_path)
    try:
        return run_capture(conn, symbols, config, capture_date, YFinanceSource())
    finally:
        conn.close()


def run_daemon(config: Config) -> None:  # pragma: no cover - infinite loop
    """Run forever: sleep until the next run time, then capture if it's a trading day."""
    log.info(
        "Daemon started. Run time %s UTC, calendar=%s, db=%s, stocklist=%s",
        config.run_time_utc, config.market_calendar, config.db_path, config.stocklist_path,
    )
    while True:
        now = dt.datetime.now(dt.timezone.utc)
        next_run = next_run_datetime(now, config.run_hour, config.run_minute)
        sleep_seconds = (next_run - now).total_seconds()
        log.info("Next run at %s UTC (sleeping %.0f s).", next_run.isoformat(), sleep_seconds)
        time.sleep(max(0.0, sleep_seconds))

        run_utc = dt.datetime.now(dt.timezone.utc)
        day = capture_date_for(run_utc)
        try:
            if is_trading_day(day, config.market_calendar):
                results = run_once(config, capture_date=day)
                ok = sum(1 for v in results.values() if v == "ok")
                log.info("Run complete: %d/%d symbols ok.", ok, len(results))
            else:
                log.info("%s is not a trading day (%s) - skipped.", day, config.market_calendar)
        except Exception:  # noqa: BLE001 - daemon must survive any run failure
            log.exception("Capture run failed; daemon continues to next day.")
