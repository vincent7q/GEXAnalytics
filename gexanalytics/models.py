"""Shared domain data structures."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class OptionContract:
    """A single option contract row within an end-of-day chain snapshot.

    ``t_years`` is time-to-expiry in years at capture time (SPEC §2.1); it is
    stored so zero-gamma scanning can recompute gamma at arbitrary spot prices.
    """

    expiration: str  # ISO date "YYYY-MM-DD"
    strike: float
    option_type: str  # "C" or "P"
    open_interest: float
    implied_vol: float
    t_years: float
    gamma: float = 0.0  # computed at capture spot
    gex: float = 0.0    # signed dollar GEX at capture spot


@dataclass
class StructuralLevels:
    """The three structural lines for one dimension (PRD §2, §9)."""

    call_wall: float | None
    put_wall: float | None
    zero_gamma: float | None
