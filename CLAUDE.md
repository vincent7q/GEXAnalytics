# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 0. Project Management 
See docs/PROJECT_WORKFLOW.md for change management workflow.


## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.




## Project Status

**Specification stage — no source code exists yet.** The repository currently contains only documentation (`docs/`) and a README. The actual GEX engine, CLI, persistence layer, and capture job described in `docs/SPEC.md` have not been implemented. Treat `docs/PRD.md` and `docs/SPEC.md` as the authoritative blueprint when scaffolding new code, and align implementations with the math and behavioral logic defined there.

Note: `docs/SPEC.md` §3 is an architecture stub (SQLite schema sketch + EOD capture job) — the full per-step computational walkthrough is not yet written. Confirm finer pipeline details with the user before implementing.


## Planned Tech Stack (from `docs/SPEC.md`)

- **Python 3.12+**
- Data fetching: `yfinance` (non-proprietary option chain / spot data)
- Math & data: `numpy`, `pandas`, `scipy.stats`
- Trading calendar: `pandas-market-calendars` (US trading-day / holiday detection)
- Execution: a **self-contained daemon** that self-schedules via an internal `time.sleep` loop (no cron). Runs once per US trading day at a configurable UTC time (default **22:00 UTC**, ≈17:00 ET, always after the cash close across US DST). See PRD §10 + SPEC §4.

No `pyproject.toml`, `requirements.txt`, build, lint, or test tooling exists yet. When introducing code, also introduce the corresponding dependency manifest and test setup rather than assuming one is present.

## Domain Architecture

This system models **market-maker (dealer) dynamic hedging flows** to find mechanical liquidity boundaries — not technical-analysis support/resistance. The entire product is built around three computed structural lines and a dealer-positioning sign convention.

### Core sign convention (critical — everything depends on it)
Dealers are assumed **structurally short both calls and puts** to the public (apply this when directional volume data is absent). This drives the GEX sign:
- `GEX_call,i(S) = γ_i × OI_i × 100 × S`  (positive)
- `GEX_put,i(S)  = −γ_i × OI_i × 100 × S` (negative)
- `Net GEX(S) = Σ GEX_i(S)`

Gamma γ comes from the Black-Scholes-Merton second derivative (see `docs/SPEC.md` §2.1 for the `d1` / `N'(d1)` formulas).

### The three structural lines (the product's output)
1. **Call Wall** — strike with the highest concentration of net positive call GEX/OI. Dealers buy stock as spot approaches (Gamma Squeeze).
2. **Put Wall** — strike with the highest concentration of net short put GEX/OI. Dealers short stock as spot declines toward it.
3. **Zero Gamma Level (Gamma Flip Line)** — the spot price where `Σ GEX = 0`. Above it = positive-gamma regime (vol-suppressing, mean-reverting); below it = negative-gamma regime (vol-amplifying, trend-accelerating).

### Two segregated time dimensions (must be kept distinct)
- **Macro:** aggregate GEX/walls across *all* expirations simultaneously — structural cycle boundaries.
- **Micro:** isolate a *single* expiration (0DTE / near-term) — pin risk and settlement stress.

Any analysis feature should explicitly state which dimension it operates in; mixing them is a domain error. Store GEX at **per-expiration granularity** so both dimensions are derivable from the same data (PRD §9).

### Behavioral logic that must be modeled
The final-30-minutes-before-close expiry logic (dealer hedge unwind/cover cascades) in `docs/PRD.md` §2.1–2.3 is core product behavior, not an edge case. Spot-vs-wall position flips the predicted flow direction (e.g. spot < Call Wall → end-of-day hedge dumping; spot > Put Wall → V-shaped short-covering rally).

### Persistence & study model (PRD §5–§9)
The product is also a longitudinal **research tool**: it persists history to a single **SQLite file** and studies price movement against the structural lines, with **prediction** as the end goal.
- **Capture cadence:** option chain + GEX once per day (EOD); stock price as **intraday OHLCV bars** (default 15-min) fetched daily — so intraday wall-crossings stay studyable despite EOD chain capture.
- **Watchlist:** `stocklist.txt` (one ticker/line, `#` comments) is the single source of truth; capture/analysis runs per symbol.
- **Prediction is phased:** Phase 1 = deterministic heuristic signals (regime + wall proximity + time-of-day); Phase 2 = ML/statistical model trained on accumulated history (future, out of current scope).
- Storage is append-only; see `docs/SPEC.md` §3 for the schema sketch and EOD capture job.

## Key Documents

- `docs/PRD.md` — product requirements, dealer behavioral logic, MM preferences matrix, data/persistence/prediction requirements (§5–§9).
- `docs/SPEC.md` — tech stack, BSM gamma math, GEX dollar formulation, and the SQLite/capture-job architecture stub (§3).
- `docs/options_microstructure_educational_guide.md` — conceptual explanation of the three lines in Traditional Chinese (background/intuition, no code).
