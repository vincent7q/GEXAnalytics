# Product Requirement Document (PRD): Options GEX Monitoring & Regime Switch Detection System

## 1. Objective & Domain Theory
The objective of this system is to monitor the structural liquidity of equity derivatives markets by modeling Market Maker (Dealer) positioning. By scraping raw option chains, the system will identify three critical institutional order-flow boundaries: **Call Wall**, **Put Wall**, and the **Zero Gamma Level (Gamma Flip Line)**.

Instead of traditional price psychology (technical analysis support/resistance), this product maps out mechanical, non-discretionary institutional dynamic hedging flows. It aims to flag structural volatility regime switches and predict late-day trading cascades (the final 30 minutes before market close).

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