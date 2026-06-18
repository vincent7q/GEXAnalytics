"""Black-Scholes-Merton gamma and dollar Gamma Exposure (GEX).

Implements SPEC §2. Only the standard-normal PDF is needed for gamma, so this
module has no scipy dependency.

Sign convention (SPEC §2.2): dealers are assumed structurally short both calls
and puts to the public, so call GEX is positive and put GEX is negative.
"""

from __future__ import annotations

import math

_INV_SQRT_2PI = 1.0 / math.sqrt(2.0 * math.pi)


def norm_pdf(x: float) -> float:
    """Standard-normal probability density function N'(x)."""
    return _INV_SQRT_2PI * math.exp(-0.5 * x * x)


def bsm_gamma(spot: float, strike: float, t_years: float, rate: float, sigma: float) -> float:
    """BSM option gamma (SPEC §2.1).

    Returns 0.0 for degenerate inputs (expired, zero vol, non-positive prices),
    which keeps aggregation robust for e.g. already-expired 0DTE rows at EOD.
    """
    if spot <= 0 or strike <= 0 or t_years <= 0 or sigma <= 0:
        return 0.0
    sqrt_t = math.sqrt(t_years)
    d1 = (math.log(spot / strike) + (rate + 0.5 * sigma * sigma) * t_years) / (sigma * sqrt_t)
    return norm_pdf(d1) / (spot * sigma * sqrt_t)


def gex_dollar(gamma: float, open_interest: float, spot: float, option_type: str) -> float:
    """Signed dollar GEX for one contract (SPEC §2.2).

    Call:  +gamma * OI * 100 * spot
    Put:   -gamma * OI * 100 * spot
    """
    magnitude = gamma * open_interest * 100.0 * spot
    ot = option_type.upper()
    if ot.startswith("C"):
        return magnitude
    if ot.startswith("P"):
        return -magnitude
    raise ValueError(f"option_type must be call/put, got {option_type!r}")
