"""SQLite persistence layer (PRD §5.2, §9; SPEC §3.2).

Append-only history. All writes are idempotent per ``(symbol, capture_date)`` so
re-running a day is safe.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable

from .models import OptionContract, StructuralLevels

# Sentinel used in computed_levels.expiration for the MACRO (all-expirations)
# dimension, so the primary key stays well-defined (SQLite treats NULLs as
# distinct in UNIQUE constraints).
MACRO_EXPIRATION = ""

_SCHEMA = """
CREATE TABLE IF NOT EXISTS symbols (
    symbol TEXT PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS chain_snapshots (
    snapshot_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol       TEXT NOT NULL REFERENCES symbols(symbol),
    capture_date TEXT NOT NULL,
    spot_price   REAL NOT NULL,
    UNIQUE(symbol, capture_date)
);

CREATE TABLE IF NOT EXISTS option_contracts (
    snapshot_id   INTEGER NOT NULL REFERENCES chain_snapshots(snapshot_id) ON DELETE CASCADE,
    expiration    TEXT NOT NULL,
    strike        REAL NOT NULL,
    option_type   TEXT NOT NULL,
    open_interest REAL,
    implied_vol   REAL,
    gamma         REAL,
    gex           REAL,
    PRIMARY KEY (snapshot_id, expiration, strike, option_type)
);

CREATE TABLE IF NOT EXISTS computed_levels (
    snapshot_id INTEGER NOT NULL REFERENCES chain_snapshots(snapshot_id) ON DELETE CASCADE,
    dimension   TEXT NOT NULL,
    expiration  TEXT NOT NULL,
    call_wall   REAL,
    put_wall    REAL,
    zero_gamma  REAL,
    PRIMARY KEY (snapshot_id, dimension, expiration)
);

CREATE TABLE IF NOT EXISTS price_bars (
    symbol TEXT NOT NULL REFERENCES symbols(symbol),
    bar_ts TEXT NOT NULL,
    open   REAL,
    high   REAL,
    low    REAL,
    close  REAL,
    volume REAL,
    PRIMARY KEY (symbol, bar_ts)
);

CREATE INDEX IF NOT EXISTS idx_snapshots_symbol_date ON chain_snapshots(symbol, capture_date);
CREATE INDEX IF NOT EXISTS idx_contracts_snap_exp ON option_contracts(snapshot_id, expiration);
CREATE INDEX IF NOT EXISTS idx_price_symbol_ts ON price_bars(symbol, bar_ts);
"""


def connect(db_path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(_SCHEMA)
    conn.commit()


def upsert_symbol(conn: sqlite3.Connection, symbol: str) -> None:
    conn.execute("INSERT OR IGNORE INTO symbols(symbol) VALUES (?)", (symbol,))


def upsert_snapshot(conn: sqlite3.Connection, symbol: str, capture_date: str, spot: float) -> int:
    """Insert (or replace) the snapshot for (symbol, capture_date); return its id.

    Replacing cascades to dependent rows, so a re-run cleanly overwrites the day.
    """
    upsert_symbol(conn, symbol)
    conn.execute(
        """
        INSERT INTO chain_snapshots(symbol, capture_date, spot_price)
        VALUES (?, ?, ?)
        ON CONFLICT(symbol, capture_date)
        DO UPDATE SET spot_price = excluded.spot_price
        """,
        (symbol, capture_date, spot),
    )
    row = conn.execute(
        "SELECT snapshot_id FROM chain_snapshots WHERE symbol = ? AND capture_date = ?",
        (symbol, capture_date),
    ).fetchone()
    return int(row[0])


def replace_option_contracts(
    conn: sqlite3.Connection, snapshot_id: int, contracts: Iterable[OptionContract]
) -> None:
    conn.execute("DELETE FROM option_contracts WHERE snapshot_id = ?", (snapshot_id,))
    conn.executemany(
        """
        INSERT INTO option_contracts
            (snapshot_id, expiration, strike, option_type, open_interest, implied_vol, gamma, gex)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                snapshot_id,
                c.expiration,
                c.strike,
                c.option_type,
                c.open_interest,
                c.implied_vol,
                c.gamma,
                c.gex,
            )
            for c in contracts
        ],
    )


def upsert_levels(
    conn: sqlite3.Connection,
    snapshot_id: int,
    dimension: str,
    expiration: str,
    levels: StructuralLevels,
) -> None:
    conn.execute(
        """
        INSERT INTO computed_levels
            (snapshot_id, dimension, expiration, call_wall, put_wall, zero_gamma)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(snapshot_id, dimension, expiration)
        DO UPDATE SET call_wall = excluded.call_wall,
                      put_wall = excluded.put_wall,
                      zero_gamma = excluded.zero_gamma
        """,
        (snapshot_id, dimension, expiration, levels.call_wall, levels.put_wall, levels.zero_gamma),
    )


def upsert_price_bars(conn: sqlite3.Connection, symbol: str, bars: Iterable[tuple]) -> None:
    """Upsert intraday OHLCV bars.

    Each bar is ``(bar_ts, open, high, low, close, volume)``.
    """
    upsert_symbol(conn, symbol)
    conn.executemany(
        """
        INSERT INTO price_bars(symbol, bar_ts, open, high, low, close, volume)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(symbol, bar_ts)
        DO UPDATE SET open = excluded.open, high = excluded.high, low = excluded.low,
                      close = excluded.close, volume = excluded.volume
        """,
        [(symbol, *bar) for bar in bars],
    )
