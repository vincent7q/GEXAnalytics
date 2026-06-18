"""End-of-day capture orchestration (SPEC §3.3).

For each symbol: fetch chain + spot, compute gamma/GEX per contract, detect the
Macro and per-expiration Micro structural levels, fetch intraday price bars, and
persist everything. Failures are isolated per symbol so one bad ticker never
aborts the whole run (SPEC §3.3 step 2f).
"""

from __future__ import annotations

import datetime as dt
import logging
import sqlite3

from .config import Config
from .datasource import DataSource
from .levels import compute_levels
from .math_engine import bsm_gamma, gex_dollar
from .models import OptionContract
from .storage import (
    MACRO_EXPIRATION,
    init_schema,
    replace_option_contracts,
    upsert_levels,
    upsert_price_bars,
    upsert_snapshot,
)

log = logging.getLogger(__name__)


def _enrich_with_gex(contracts: list[OptionContract], spot: float, rate: float) -> None:
    """Populate each contract's gamma and signed GEX at the capture spot (in place)."""
    for c in contracts:
        c.gamma = bsm_gamma(spot, c.strike, c.t_years, rate, c.implied_vol)
        c.gex = gex_dollar(c.gamma, c.open_interest, spot, c.option_type)


def capture_symbol(
    conn: sqlite3.Connection,
    symbol: str,
    config: Config,
    capture_date: dt.date,
    source: DataSource,
) -> None:
    """Run the full capture pipeline for one symbol and commit it atomically."""
    spot = source.fetch_spot(symbol)
    contracts = source.fetch_option_chain(symbol, capture_date)
    _enrich_with_gex(contracts, spot, config.risk_free_rate)

    date_str = capture_date.isoformat()
    snapshot_id = upsert_snapshot(conn, symbol, date_str, spot)
    replace_option_contracts(conn, snapshot_id, contracts)

    # Macro: all expirations aggregated (PRD §3.1).
    macro = compute_levels(contracts, spot, config.risk_free_rate)
    upsert_levels(conn, snapshot_id, "MACRO", MACRO_EXPIRATION, macro)

    # Micro: one set of levels per expiration (PRD §3.2).
    expirations = sorted({c.expiration for c in contracts})
    for expiration in expirations:
        subset = [c for c in contracts if c.expiration == expiration]
        micro = compute_levels(subset, spot, config.risk_free_rate)
        upsert_levels(conn, snapshot_id, "MICRO", expiration, micro)

    # Intraday price path (PRD §5.1).
    bars = source.fetch_intraday_bars(symbol, config.intraday_interval)
    upsert_price_bars(conn, symbol, bars)

    conn.commit()
    log.info(
        "%s: spot=%.2f, contracts=%d, expirations=%d, bars=%d, call_wall=%s, put_wall=%s, zero_gamma=%s",
        symbol, spot, len(contracts), len(expirations), len(bars),
        macro.call_wall, macro.put_wall,
        f"{macro.zero_gamma:.2f}" if macro.zero_gamma is not None else "None",
    )


def run_capture(
    conn: sqlite3.Connection,
    symbols: list[str],
    config: Config,
    capture_date: dt.date,
    source: DataSource,
) -> dict[str, str]:
    """Capture all symbols; return {symbol: "ok"|"error"}. Per-symbol isolation."""
    init_schema(conn)
    results: dict[str, str] = {}
    for symbol in symbols:
        try:
            capture_symbol(conn, symbol, config, capture_date, source)
            results[symbol] = "ok"
        except Exception:  # noqa: BLE001 - isolate failures per symbol
            conn.rollback()
            log.exception("Capture failed for %s - skipping.", symbol)
            results[symbol] = "error"
    return results
