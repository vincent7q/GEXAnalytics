from gexanalytics.levels import call_wall, compute_levels, put_wall, zero_gamma_level
from gexanalytics.models import OptionContract


def _c(strike, opt, oi, iv=0.2, t=0.25, exp="2026-07-17"):
    return OptionContract(exp, strike, opt, oi, iv, t)


def test_call_wall_is_strike_with_max_call_gex():
    contracts = [
        _c(100, "C", 1000),
        _c(110, "C", 5000),   # dominant call OI
        _c(120, "C", 200),
    ]
    assert call_wall(contracts, spot=105, rate=0.04) == 110


def test_put_wall_is_strike_with_max_short_put_gex():
    contracts = [
        _c(90, "P", 800),
        _c(95, "P", 6000),    # dominant put OI
        _c(100, "P", 300),
    ]
    assert put_wall(contracts, spot=98, rate=0.04) == 95


def test_zero_gamma_between_dominant_put_and_call():
    # Heavy puts below, heavy calls above -> net GEX flips sign in between.
    contracts = [
        _c(90, "P", 8000),
        _c(110, "C", 8000),
    ]
    zg = zero_gamma_level(contracts, rate=0.04, lo=50, hi=150, steps=400)
    assert zg is not None
    assert 90 < zg < 110


def test_zero_gamma_none_when_no_sign_change():
    # All calls -> net GEX positive everywhere, no crossing.
    contracts = [_c(100, "C", 1000), _c(110, "C", 1000)]
    assert zero_gamma_level(contracts, rate=0.04, lo=50, hi=150) is None


def test_compute_levels_returns_all_three():
    contracts = [_c(90, "P", 8000), _c(110, "C", 8000), _c(100, "C", 100)]
    lv = compute_levels(contracts, spot=100, rate=0.04)
    assert lv.call_wall == 110
    assert lv.put_wall == 90
    assert lv.zero_gamma is not None


def test_empty_contracts_give_none():
    lv = compute_levels([], spot=100, rate=0.04)
    assert lv.call_wall is None and lv.put_wall is None and lv.zero_gamma is None


def test_no_false_flip_in_degenerate_tail():
    # Short-dated options clustered near 750; scanning down to 375 (0.5x) hits a
    # region where all gammas underflow to 0. That must NOT be reported as a flip.
    contracts = [
        _c(740, "P", 8000, iv=0.15, t=0.01, exp="2026-06-18"),
        _c(760, "C", 8000, iv=0.15, t=0.01, exp="2026-06-18"),
    ]
    zg = zero_gamma_level(contracts, rate=0.04, lo=375, hi=1125, steps=300, reference=750)
    # Either no crossing, or a crossing near the cluster (~750) — never the 375 tail.
    assert zg is None or 700 < zg < 800


def test_zero_gamma_picks_crossing_nearest_spot():
    # Two flip regions; the one nearest the reference spot should win.
    contracts = [
        _c(80, "P", 9000, t=0.5),
        _c(120, "C", 9000, t=0.5),
        _c(300, "P", 9000, t=0.5),
        _c(340, "C", 9000, t=0.5),
    ]
    zg = zero_gamma_level(contracts, rate=0.04, lo=50, hi=400, steps=700, reference=100)
    assert zg is not None and 80 < zg < 120  # near 100, not the 300-340 region
