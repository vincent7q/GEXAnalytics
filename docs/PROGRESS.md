# Implementation Progress — GEXAnalytics

_Last updated: 2026-06-18_

## Status: Core daemon implemented & verified live (SPY). Not committed yet.

### Done
- **Docs** (PRD.md, SPEC.md) expanded earlier: persistence, multi-symbol, prediction roadmap (phased), daemon execution model. SPEC §4 = daemon loop spec.
- **Project scaffold:** `pyproject.toml`, `requirements.txt`, `.gitignore`, sample `stocklist.txt`. Python 3.12+.
- **Package `gexanalytics/`:**
  - `config.py` — `Config` dataclass, `GEX_*` env overrides. Default run time **22:00 UTC** (always after US close across DST).
  - `watchlist.py` — parse `stocklist.txt` (comments, blanks, dedupe, upper-case). Reads `utf-8-sig` to strip BOM.
  - `math_engine.py` — BSM gamma (no scipy; standard-normal PDF inline) + signed dollar GEX (call +, put −).
  - `models.py` — `OptionContract`, `StructuralLevels`.
  - `levels.py` — call wall / put wall / zero-gamma detection. Zero-gamma scans a band around spot, collects genuine sign-changes, returns crossing **nearest spot**.
  - `storage.py` — SQLite schema (symbols, chain_snapshots, option_contracts, computed_levels, price_bars) + idempotent upserts per `(symbol, capture_date)`.
  - `datasource.py` — yfinance wrapper (spot, option chain, intraday bars). `_clean_number` sanitizes NaN/None/inf at the boundary.
  - `capture.py` — per-symbol EOD pipeline: fetch → gamma/GEX → MACRO + per-expiration MICRO levels → intraday bars → persist. Per-symbol failure isolation.
  - `daemon.py` — `next_run_datetime`, `capture_date_for` (US/Eastern), `is_trading_day` (pandas-market-calendars NYSE), `run_once`, `run_daemon` (sleep loop).
  - `__main__.py` — CLI: `daemon` (default) / `once [--date YYYY-MM-DD] [--force] [--log-file]`. UTC logs to stdout.
- **Tests:** 36 passing — `tests/test_{watchlist,math_engine,levels,daemon_schedule,capture_storage,datasource}.py`.
- **Live verified:** `python -m gexanalytics once --force` against real SPY →
  spot 750.33, 11,263 contracts / 33 expirations, 26 intraday bars,
  call_wall=647, put_wall=345, **zero_gamma=518.39**. Writes correctly to SQLite.

### Bugs found & fixed during verification
1. **BOM** in Windows-saved `stocklist.txt` → first symbol corrupted. Fixed via `utf-8-sig`.
2. **Log encoding crash** — em-dash in log msg vs cp1252 console. Replaced with ASCII; stdout reconfigured to utf-8.
3. **NaN openInterest** from yfinance poisoned all Net-GEX sums (NaN is truthy, so `x or 0` failed) → zero_gamma always None. Fixed with `_clean_number`. This was the key bug.
4. **Spurious zero-gamma** at scan boundary (degenerate all-zero tail). Fixed: only count genuine sign changes, pick crossing nearest spot.

## TODO (resume here tomorrow)
- [x] **Finish verification:** weekend/holiday guard verified — `once --date 2026-06-20` (Saturday) logs `2026-06-20 is not a trading day (NYSE). Use --force to capture anyway.`, exits 0, creates no DB. Daemon boot verified — logs `Daemon started. Run time ... UTC` and `Next run at <ISO> UTC (sleeping <n> s).`. 36 unit tests still pass.
- [ ] Decide whether to run a broader live check across the full default `stocklist.txt` (5 symbols).
- [ ] **Commit** the implementation (user commits/pushes manually).
- [ ] (Future / Phase 2) heuristic signal layer (PRD §8.1) — not started.
- [ ] Consider README usage section (how to run the daemon on the server).

## How to run
```
pip install -r requirements.txt
python -m gexanalytics once --force      # one capture now (ignores trading-day check)
python -m gexanalytics daemon            # self-scheduling loop (default 22:00 UTC)
```
Env overrides: `GEX_RUN_TIME_UTC`, `GEX_STOCKLIST_PATH`, `GEX_DB_PATH`, `GEX_INTRADAY_INTERVAL`, `GEX_MARKET_CALENDAR`, `GEX_RISK_FREE_RATE`.

## Notes / open items
- `pandas-market-calendars` was pip-installed in the dev env; it's in `requirements.txt`.
- scipy intentionally NOT used (gamma needs only the normal PDF). SPEC §1 still lists `scipy.stats` as planned — harmless, can drop later.
- yfinance intraday history only covers recent days → no deep backfill; record builds forward.
