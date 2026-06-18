# Product Requirement Document (PRD): Options GEX Monitoring & Regime Switch Detection System

## 1. Objective & Domain Theory
The objective of this system is to monitor the structural liquidity of equity derivatives markets by modeling Market Maker (Dealer) positioning. By scraping raw option chains, the system will identify three critical institutional order-flow boundaries: **Call Wall**, **Put Wall**, and the **Zero Gamma Level (Gamma Flip Line)**.

Instead of traditional price psychology (technical analysis support/resistance), this product maps out mechanical, non-discretionary institutional dynamic hedging flows. It aims to flag structural volatility regime switches and predict late-day trading cascades (the final 30 minutes before market close).

Beyond momentary monitoring, the system also builds a **persistent historical record** of both option positioning and stock price, so that the empirical relationship between price movement and dealer positioning can be studied over time. The ultimate purpose of this record is **prediction**: anticipating market-maker-driven price reactions from the structural state of the option book.

---

## 2. Core Functional Requirements & Behavioral Logic

The system must ingest option open interest and market metrics to calculate and dynamically monitor three key structural lines:

### 2.1 The Call Wall (看漲牆)
* **Definition:** The strike price exhibiting the absolute highest concentration of Net positive Gamma Exposure (or Open Interest) among Call options.
* **Institutional Logic:** Market makers are net short these calls. As the spot price approaches the Call Wall, dealers must aggressively buy shares to maintain delta neutrality (Gamma Squeeze).
* **Expiry Window (Final 30-Min Logic):** * If **Spot Price > Call Wall**, the option's Delta saturates near 1.0. Dealers hold full stock hedges; no immediate selling pressure occurs, potentially triggering an extended end-of-day momentum run.
  * If **Spot Price < Call Wall**, the option is highly likely to expire worthless. In the final 30 minutes, dealers will aggressively unwind their unnecessary stock hedges by dumping shares onto the secondary market, creating an artificial end-of-day flash crash.

### 2.2 The Put Wall (看跌牆)
* **Definition:** The strike price exhibiting the absolute highest concentration of net short Gamma Exposure (or Open Interest) among Put options.
* **Institutional Logic:** Market makers are net short these puts. As the spot price declines towards the Put Wall, dealers must short-sell shares to stay delta neutral.
* **Expiry Window (Final 30-Min Logic):**
  * If **Spot Price > Put Wall**, the puts are collapsing to zero value. In the final 30 minutes, dealers must cover their short stock hedges, creating a violent, mechanical **V-shaped short-covering rally**.
  * If **Spot Price < Put Wall**, the defense fails. Put deltas saturate to -1.0, dealer short-covering fuel completely runs out, and the asset enters a structural liquidity vacuum, accelerating into a free-fall downward cascade.

### 2.3 The Zero Gamma Level / Gamma Flip Line (零 Gamma 線)
* **Definition:** The precise theoretical spot price where aggregate Net Gamma Exposure across all market maker books equals exactly zero ($\sum \text{GEX} = 0$).
* **Regime Switch Logic:**
  * **Positive Gamma Regime (Spot > Zero Gamma Line):** Market makers "Buy Low, Sell High" (Gamma Scalping). Dealers act as a natural market stabilizer. Volatility is suppressed, favoring mean-reversion.
  * **Negative Gamma Regime (Spot < Zero Gamma Line):** Market makers are forced into a "Buy High, Sell Low" loop. Hedging flows behave as pro-trend accelerators. Volatility explodes, favoring directional breakouts and rapid waterfalls.

---

## 3. Data Scoping & Dimensional Requirements

The product must support two analysis frameworks that completely segregate time dimensions:

### 3.1 Macro Dimension: All Expirations Selected
* **Requirement:** Aggregate GEX and locate walls across the entire available multi-month/multi-year options matrix simultaneously.
* **Purpose:** Defines the structural cycle boundaries and institutional "lines in the sand" for macro swing and trend-risk management.

### 3.2 Micro Dimension: Single Expiration Selected (0DTE/Near-Term Focus)
* **Requirement:** Isolate options chains expiring on a specific target calendar date.
* **Purpose:** Captures extreme, hyper-sensitive short-term pin risk and dealer settlement stress during major catalyst events (Earnings, OPEX weeks, FOMC).

---

## 4. Market Maker Preferences Matrix (Contextual Overlay)
The monitoring dashboard must explicitly reflect and flag the operational comfort zones of dealers:
1. **Deep Positive Gamma Zone:** Optimal/Safe. Consistently extracts range-bound scalping profits. Lower risk parameters.
2. **Approaching Zero Gamma Line from Above:** Alert Status. Dealers fight to defend the boundary to avoid slipping into a net short book.
3. **Breaching Below Zero Gamma Line:** Panic/High-Risk. Forced capital erosion due to momentum-chasing hedging requirements. High probability of liquidity vacuums.

---

## 5. Data Persistence & Historical Record

The system must retain every observation so that price behavior can be cross-referenced against the structural lines historically — not just in the moment.

### 5.1 Stock Price Recording
* **Requirement:** For every tracked symbol, after each trading session the system fetches that day's **intraday OHLCV bars** (configurable interval, default 15-minute) and stores them as a continuous time series.
* **Purpose:** The Call Wall, Put Wall, and Zero Gamma Level are captured once per day (end-of-day). The intraday price series allows the system to **replay how spot moved through those levels during the session** — including the critical final-30-minute window described in §2 — which a single closing price could never reveal.

### 5.2 SQLite Storage
* **Requirement:** All data is persisted to a **single SQLite database file**: raw option-chain snapshots, computed per-strike GEX, the three derived structural levels per snapshot, and the intraday price bars.
* **Retention:** Storage is **append-only history**. Nothing is overwritten between sessions, enabling longitudinal study (§7) and future model training (§8).

### 5.3 Capture Cadence
* **Option chain + GEX:** Captured once per trading day at **end-of-day**. Open Interest from the non-proprietary data source is only reliable as settled daily data, so finer option-chain polling adds noise, not signal.
* **Stock price:** A daily fetch retrieves the full intraday bar series for that session.

---

## 6. Multi-Symbol Monitoring

The system must support monitoring, retrieval, and analysis across many symbols, not a single hard-coded ticker.

* **Watchlist file:** A plain-text `stocklist.txt` is the single source of truth for which symbols are tracked.
  * One ticker per line.
  * Lines beginning with `#` are comments; blank lines are ignored.
* **Behavior:** The capture and analysis routine iterates over the watchlist — data retrieval, GEX computation, structural-level detection, and storage all run **per symbol** — so adding or removing a stock requires only editing `stocklist.txt`.

---

## 7. Study & Analysis Purpose

This project is fundamentally a **research tool** for studying the relationship between price movement and options positioning. The accumulated history (§5) is the substrate for that study.

Representative research questions the data must be able to answer:
* How often, and under what conditions, does spot **pin** to a Call/Put Wall into expiry?
* How does price behave **after crossing the Zero Gamma Level** (positive → negative regime and vice versa)?
* How frequently do the predicted **final-30-minute cascades** (§2.1–2.3) actually materialize, and with what magnitude?

These empirical findings form the analytical foundation that feeds the prediction roadmap below.

---

## 8. Prediction Roadmap (Phased)

Prediction is the end goal, approached in two phases because a data-driven model cannot be trained on history that has not yet been collected.

### 8.1 Phase 1 — Heuristic Signals (Current Scope)
Deterministic, fully explainable rule-based signals derived directly from the dealer logic in §2 and the preferences matrix in §4. Inputs combine:
* **Regime:** spot above vs. below the Zero Gamma Level.
* **Wall proximity:** distance from spot to the Call Wall and Put Wall.
* **Time-of-day:** proximity to the close (the final-30-minute window).

Example signal: *negative gamma regime + spot approaching the Put Wall + final 30 minutes → flag elevated downward-cascade risk.*

### 8.2 Phase 2 — Data-Driven Prediction (Future Goal)
A statistical / machine-learning model that predicts market-maker-driven price reactions, trained on the accumulated SQLite history. **Out of scope for the current build.** It requires a defined target variable (e.g. forward return or cascade occurrence), an engineered feature set, and sufficient historical depth — all of which Phases 1 and the data record exist to establish.

---

## 9. Conceptual Data Model

A high-level entity model (concrete schema lives in the SPEC):

* **`symbols`** — tracked tickers (sourced from `stocklist.txt`).
* **`chain_snapshots`** — one record per symbol per trading day, marking an end-of-day capture.
* **`option_contracts`** — per strike and per expiration within a snapshot, holding Open Interest and the computed gamma / GEX.
* **`computed_levels`** — the Call Wall, Put Wall, and Zero Gamma Level for a snapshot, stored separately for the **Macro** and **Micro** dimensions defined in §3.
* **`price_bars`** — the intraday OHLCV time series per symbol.

**Design directive:** GEX must be stored at **per-expiration granularity**. This guarantees that both the Macro (all-expirations aggregate) and Micro (single-expiration) analyses from §3 are derivable from the same stored data, with no need to recompute levels or re-fetch the chain.

---

## 10. Execution Model (Daemon)

The data extraction runs as a **self-contained, long-running daemon** — not a script triggered by an external scheduler.

* **Self-scheduling:** The program manages its own once-per-day cadence using an internal sleep loop (`time.sleep`), eliminating any dependency on cron or other OS schedulers. It starts once and stays running.
* **Daily run time:** Capture executes once per day shortly after the US market close. Because the deployment server is in Hong Kong, all scheduling is expressed in **UTC**; the default run time is **22:00 UTC** (≈17:00 US/Eastern, always after the cash close regardless of US daylight saving). The run time is configurable.
* **Watchlist-driven:** On each run the daemon reads `stocklist.txt` (§6) to determine which symbols to extract, so the watchlist can be edited without restarting the process.
* **Trading-day awareness:** The daemon only captures on actual US trading days; weekends and market holidays are detected and skipped (no empty/stale snapshots are written).
* **Resilience:** A failure on a single symbol, or in a single day's run, is logged and does not crash the daemon — it continues to the next symbol / next day. Day-level writes are idempotent, so a repeated run is safe.

(The concrete loop algorithm, configuration keys, and operational requirements are specified in SPEC §4.)