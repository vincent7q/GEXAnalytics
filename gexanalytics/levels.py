"""Detect the three structural lines from an option chain (PRD §2, §9).

* Call Wall  — strike with the highest aggregate (positive) call GEX.
* Put Wall   — strike with the most negative aggregate put GEX.
* Zero Gamma — spot price where aggregate Net GEX crosses zero.

All functions take a list of :class:`OptionContract` and operate purely on
their parameters, so the same code serves both the Macro (all expirations) and
Micro (single expiration) dimensions — the caller decides which contracts to
pass in (PRD §3).
"""

from __future__ import annotations

from collections import defaultdict
from typing import Iterable

from .math_engine import bsm_gamma
from .models import OptionContract, StructuralLevels


def net_gex_at(contracts: Iterable[OptionContract], spot: float, rate: float) -> float:
    """Aggregate signed dollar Net GEX evaluated at candidate *spot* (SPEC §2.2)."""
    total = 0.0
    for c in contracts:
        gamma = bsm_gamma(spot, c.strike, c.t_years, rate, c.implied_vol)
        magnitude = gamma * c.open_interest * 100.0 * spot
        total += magnitude if c.option_type.upper().startswith("C") else -magnitude
    return total


def call_wall(contracts: Iterable[OptionContract], spot: float, rate: float) -> float | None:
    """Strike with the largest aggregate positive call GEX at *spot*."""
    by_strike: dict[float, float] = defaultdict(float)
    for c in contracts:
        if not c.option_type.upper().startswith("C"):
            continue
        gamma = bsm_gamma(spot, c.strike, c.t_years, rate, c.implied_vol)
        by_strike[c.strike] += gamma * c.open_interest * 100.0 * spot
    if not by_strike:
        return None
    return max(by_strike, key=by_strike.__getitem__)


def put_wall(contracts: Iterable[OptionContract], spot: float, rate: float) -> float | None:
    """Strike with the most negative aggregate put GEX at *spot*."""
    by_strike: dict[float, float] = defaultdict(float)
    for c in contracts:
        if not c.option_type.upper().startswith("P"):
            continue
        gamma = bsm_gamma(spot, c.strike, c.t_years, rate, c.implied_vol)
        # Put GEX is negative; the wall is the most negative (largest short gamma).
        by_strike[c.strike] += -(gamma * c.open_interest * 100.0 * spot)
    if not by_strike:
        return None
    return min(by_strike, key=by_strike.__getitem__)


def zero_gamma_level(
    contracts: list[OptionContract],
    rate: float,
    lo: float,
    hi: float,
    steps: int = 200,
    reference: float | None = None,
) -> float | None:
    """Scan ``[lo, hi]`` for the spot where Net GEX crosses zero (the gamma flip).

    Collects every genuine sign change (interpolated) and returns the crossing
    closest to *reference* (typically the current spot). Returns ``None`` if Net
    GEX never changes sign across the range.

    Only transitions between two non-zero Net-GEX values count as a crossing, so
    the degenerate tails of the band — where every gamma underflows to 0 because
    spot is nowhere near any strike — do not produce spurious flips.
    """
    if not contracts or lo >= hi or steps < 1:
        return None
    step = (hi - lo) / steps
    crossings: list[float] = []
    prev_s = lo
    prev_v = net_gex_at(contracts, lo, rate)
    for i in range(1, steps + 1):
        s = lo + step * i
        v = net_gex_at(contracts, s, rate)
        if prev_v != 0 and v != 0 and (prev_v < 0) != (v < 0):
            crossings.append(prev_s + (0.0 - prev_v) * (s - prev_s) / (v - prev_v))
        prev_s, prev_v = s, v
    if not crossings:
        return None
    if reference is None:
        return crossings[0]
    return min(crossings, key=lambda x: abs(x - reference))


def compute_levels(
    contracts: list[OptionContract],
    spot: float,
    rate: float,
    scan_lo_frac: float = 0.5,
    scan_hi_frac: float = 1.5,
    steps: int = 200,
) -> StructuralLevels:
    """Compute all three structural lines for the given contract set.

    The zero-gamma scan brackets the search around *spot*
    (``scan_lo_frac`` .. ``scan_hi_frac`` × spot).
    """
    return StructuralLevels(
        call_wall=call_wall(contracts, spot, rate),
        put_wall=put_wall(contracts, spot, rate),
        zero_gamma=zero_gamma_level(
            contracts, rate, spot * scan_lo_frac, spot * scan_hi_frac, steps, reference=spot
        ),
    )
