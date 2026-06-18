import datetime as dt

from gexanalytics.capture import run_capture
from gexanalytics.config import Config
from gexanalytics.models import OptionContract
from gexanalytics.storage import connect, init_schema


class FakeSource:
    """In-memory DataSource for testing the capture pipeline without network."""

    def __init__(self, spot=100.0, fail_symbols=()):
        self.spot = spot
        self.fail_symbols = set(fail_symbols)

    def fetch_spot(self, symbol):
        if symbol in self.fail_symbols:
            raise RuntimeError(f"boom {symbol}")
        return self.spot

    def fetch_option_chain(self, symbol, capture_date):
        return [
            OptionContract("2026-07-17", 90, "P", 8000, 0.25, 0.08),
            OptionContract("2026-07-17", 110, "C", 8000, 0.25, 0.08),
            OptionContract("2026-08-21", 100, "C", 1000, 0.30, 0.18),
        ]

    def fetch_intraday_bars(self, symbol, interval):
        return [
            ("2026-06-17T09:30:00-04:00", 99.0, 101.0, 98.5, 100.5, 1_000_000),
            ("2026-06-17T09:45:00-04:00", 100.5, 102.0, 100.0, 101.0, 800_000),
        ]


def _config():
    return Config(db_path=":memory:")


def test_capture_persists_snapshot_contracts_levels_bars():
    conn = connect(":memory:")
    init_schema(conn)
    cfg = _config()
    results = run_capture(conn, ["SPY"], cfg, dt.date(2026, 6, 17), FakeSource())

    assert results == {"SPY": "ok"}

    snap = conn.execute("SELECT snapshot_id, spot_price FROM chain_snapshots").fetchone()
    assert snap is not None and snap[1] == 100.0
    snapshot_id = snap[0]

    n_contracts = conn.execute("SELECT COUNT(*) FROM option_contracts").fetchone()[0]
    assert n_contracts == 3

    # One MACRO row + one MICRO row per distinct expiration (2).
    dims = conn.execute(
        "SELECT dimension, COUNT(*) FROM computed_levels GROUP BY dimension"
    ).fetchall()
    dim_map = dict(dims)
    assert dim_map["MACRO"] == 1
    assert dim_map["MICRO"] == 2

    n_bars = conn.execute("SELECT COUNT(*) FROM price_bars").fetchone()[0]
    assert n_bars == 2


def test_rerun_is_idempotent():
    conn = connect(":memory:")
    init_schema(conn)
    cfg = _config()
    run_capture(conn, ["SPY"], cfg, dt.date(2026, 6, 17), FakeSource())
    run_capture(conn, ["SPY"], cfg, dt.date(2026, 6, 17), FakeSource())

    assert conn.execute("SELECT COUNT(*) FROM chain_snapshots").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM option_contracts").fetchone()[0] == 3
    assert conn.execute("SELECT COUNT(*) FROM price_bars").fetchone()[0] == 2


def test_per_symbol_failure_isolation():
    conn = connect(":memory:")
    init_schema(conn)
    cfg = _config()
    results = run_capture(
        conn, ["GOOD", "BAD"], cfg, dt.date(2026, 6, 17), FakeSource(fail_symbols=["BAD"])
    )
    assert results == {"GOOD": "ok", "BAD": "error"}
    # GOOD persisted despite BAD failing.
    symbols = [r[0] for r in conn.execute("SELECT symbol FROM chain_snapshots").fetchall()]
    assert symbols == ["GOOD"]
