# Technical Specification (SPEC): Architecture & Computational Pipeline for GEX Monitor

## 1. Tech Stack & Execution Constraints
* **Language:** Python 3.12+
* **Data Core Library:** `yfinance` (for non-proprietary data fetching)
* **Math & Manipulation:** `numpy`, `pandas`, `scipy.stats`
* **Trading Calendar:** `pandas-market-calendars` (US trading-day / holiday detection)
* **Scheduling:** standard-library only — `time.sleep` loop plus `datetime`/`zoneinfo` (UTC). No external scheduler (cron) required.
* **Execution Environment:** A **self-contained, long-running daemon** that runs once per trading day via an internal sleep loop (see §4). Deployable on any always-on host; the reference deployment server runs in Hong Kong, so all scheduling is reasoned about in **UTC**.

---

## 2. Core Quantitative Math Engine

To construct the option profiles, the engine must ingest variables and process the standard Black-Scholes-Merton (BSM) second-order derivative equations.

### 2.1 Theoretical Option Gamma ($\gamma$) Calculation
For a simulated spot price $S$, strike $K$, time-to-maturity $T$ (in years), risk-free rate $r$, and implied volatility $\sigma$:

$$d_1 = \frac{\ln(S / K) + (r + 0.5\sigma^2)T}{\sigma\sqrt{T}}$$

$$\gamma = \frac{N'(d_1)}{S \cdot \sigma\sqrt{T}} = \frac{\frac{1}{\sqrt{2\pi}} e^{-\frac{d_1^2}{2}}}{S \cdot \sigma\sqrt{T}}$$

### 2.2 Net Gamma Exposure (Net GEX) Dollar Value Formulation
To establish Dealer Exposure in dollar terms per strike ($GEX_i$):

$$\text{GEX}_{\text{Call}, i}(S) = \gamma_i \times \text{Open Interest}_i \times 100 \times S$$

$$\text{GEX}_{\text{Put}, i}(S) = -\gamma_i \times \text{Open Interest}_i \times 100 \times S$$

$$\text{Net GEX}(S) = \sum_{i=1}^{n} \text{GEX}_i(S)$$

*Assumption Directive:* Market makers are assumed to be structurally short both calls and puts to the public. If alternative direction volume metrics are absent, apply this standard option architecture convention.

---

## 3. Data Processing Pipeline (Step-by-Step)

> **Note:** This section is an architecture stub aligned with PRD §5–§9. It defines the persistence layer and capture job; the full per-step computational walkthrough will follow in a later spec pass.

### 3.1 Watchlist Contract (`stocklist.txt`)
* Plain text, UTF-8, one ticker symbol per line.
* Lines starting with `#` are comments; blank/whitespace-only lines are ignored.
* Parsing yields a de-duplicated, upper-cased list of symbols driving every downstream step.

### 3.2 SQLite Schema Sketch
A single database file (default `gex.db`, configurable). Table names mirror the PRD §9 entity model.

```sql
-- Tracked tickers (mirrors stocklist.txt)
symbols(
  symbol        TEXT PRIMARY KEY
)

-- One end-of-day capture per symbol per trading day
chain_snapshots(
  snapshot_id   INTEGER PRIMARY KEY,
  symbol        TEXT NOT NULL REFERENCES symbols(symbol),
  capture_date  TEXT NOT NULL,          -- ISO date (YYYY-MM-DD)
  spot_price    REAL NOT NULL,          -- spot at capture
  UNIQUE(symbol, capture_date)
)

-- Per strike, per expiration within a snapshot
option_contracts(
  snapshot_id   INTEGER NOT NULL REFERENCES chain_snapshots(snapshot_id),
  expiration    TEXT NOT NULL,          -- ISO date
  strike        REAL NOT NULL,
  option_type   TEXT NOT NULL,          -- 'C' | 'P'
  open_interest INTEGER,
  implied_vol   REAL,
  gamma         REAL,                   -- BSM gamma (SPEC §2.1)
  gex           REAL,                   -- signed dollar GEX (SPEC §2.2)
  PRIMARY KEY(snapshot_id, expiration, strike, option_type)
)

-- Derived structural levels, separately for Macro and Micro dimensions (PRD §3)
computed_levels(
  snapshot_id   INTEGER NOT NULL REFERENCES chain_snapshots(snapshot_id),
  dimension     TEXT NOT NULL,          -- 'MACRO' | 'MICRO'
  expiration    TEXT,                   -- NULL for MACRO; target expiry for MICRO
  call_wall     REAL,
  put_wall      REAL,
  zero_gamma    REAL,
  PRIMARY KEY(snapshot_id, dimension, expiration)
)

-- Intraday OHLCV price time series (PRD §5.1)
price_bars(
  symbol        TEXT NOT NULL REFERENCES symbols(symbol),
  bar_ts        TEXT NOT NULL,          -- ISO timestamp of bar start
  open          REAL, high REAL, low REAL, close REAL, volume INTEGER,
  PRIMARY KEY(symbol, bar_ts)
)
```

Indices: `chain_snapshots(symbol, capture_date)`, `option_contracts(snapshot_id, expiration)`, and `price_bars(symbol, bar_ts)` to support both Macro/Micro queries and price-vs-level replay.

### 3.3 End-of-Day Capture Job
Run once per trading day (invoked by the daemon loop in §4, or manually for a one-off capture):

1. **Read** `stocklist.txt` → symbol list (§3.1).
2. **For each symbol:**
   a. Fetch the current option chain (all expirations) and spot price via `yfinance`.
   b. Compute BSM gamma and signed GEX per contract (SPEC §2).
   c. Detect the three structural levels for the **Macro** dimension (all expirations) and for each relevant **Micro** dimension (single expiration).
   d. Fetch the session's **intraday OHLCV bars** (default 15-min interval).
   e. **Upsert** `chain_snapshots`, `option_contracts`, `computed_levels`, and `price_bars` into SQLite (append-only history; idempotent per `(symbol, capture_date)`).
   f. **Isolate failures per symbol:** an error on one ticker is logged and skipped; it must not abort the whole run.
3. **Analysis / signals** (PRD §8.1) read back from SQLite — decoupled from capture.

---

## 4. Daemon Runtime & Scheduling Loop

The program runs as a **self-contained daemon** (PRD §10). It does not rely on cron or any external scheduler; it manages its own once-per-day cadence with a `time.sleep` loop. All timing is computed in **UTC**.

### 4.1 Configuration
* `RUN_TIME_UTC` — daily target run time, default **`22:00` UTC**.
  * Rationale: the US cash close is 16:00 US/Eastern, which is 20:00 UTC under EDT (summer) and 21:00 UTC under EST (winter). A fixed **22:00 UTC** is always ≥1h after the close year-round (= 17:00 EST / 18:00 EDT), so a single UTC value stays correct across US daylight-saving transitions without DST logic. This matches the "≈17:00 Eastern" intent while keeping operators reasoning purely in UTC.
* `STOCKLIST_PATH` — default `stocklist.txt`.
* `DB_PATH` — default `gex.db`.
* `INTRADAY_INTERVAL` — default `15m`.

### 4.2 Loop Algorithm
```
loop forever:
    now_utc      = current UTC time
    next_run_utc = today's RUN_TIME_UTC if still in the future, else tomorrow's
    sleep until next_run_utc          # single long time.sleep (recompute, don't busy-wait)

    today = next_run_utc's US/Eastern calendar date
    if US market was OPEN on `today` (pandas-market-calendars):
        re-read stocklist.txt          # picks up edits without restart
        run the EOD capture job (§3.3) for all symbols
    else:
        log "non-trading day — skipped"
    # loop back; next iteration schedules the following day
```

### 4.3 Operational Requirements
* **Trading-day gate:** capture only runs when `pandas-market-calendars` reports the US market (e.g. NYSE) was open that date; weekends and holidays are skipped, not stored.
* **Watchlist hot-reload:** `stocklist.txt` is re-read at the start of every run, so symbols can be added/removed without restarting the daemon.
* **Resilience:** the capture job is wrapped so an exception in one run is logged and the daemon continues to the next day rather than exiting.
* **Idempotency / catch-up:** because writes are idempotent per `(symbol, capture_date)`, a missed or re-run day is safe to repeat. (Automatic backfill of missed days is out of scope; intraday history is only available from `yfinance` for recent days, so deep backfill is not possible — the record builds forward from first run.)
* **Logging:** each cycle logs (in UTC) the computed next-run time, the trading-day decision, and per-symbol success/failure.
* **Single instance:** assumes one daemon process per database file; concurrent writers are not supported.