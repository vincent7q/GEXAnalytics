# Technical Specification (SPEC): Architecture & Computational Pipeline for GEX Monitor

## 1. Tech Stack & Execution Constraints
* **Language:** Python 3.10+
* **Data Core Library:** `yfinance` (for non-proprietary data fetching)
* **Math & Manipulation:** `numpy`, `pandas`, `scipy.stats`
* **Execution Environment:** Scalable CLI framework, ready to be wrapped in an active scheduler (cron or stream loops).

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