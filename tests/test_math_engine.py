import math

import pytest

from gexanalytics.math_engine import bsm_gamma, gex_dollar, norm_pdf


def test_norm_pdf_at_zero():
    assert norm_pdf(0.0) == pytest.approx(1.0 / math.sqrt(2 * math.pi))


def test_gamma_positive_for_valid_inputs():
    g = bsm_gamma(spot=100, strike=100, t_years=0.25, rate=0.04, sigma=0.2)
    assert g > 0


def test_gamma_peaks_near_atm():
    atm = bsm_gamma(100, 100, 0.25, 0.04, 0.2)
    otm = bsm_gamma(100, 130, 0.25, 0.04, 0.2)
    assert atm > otm


@pytest.mark.parametrize("bad", [
    dict(spot=0, strike=100, t_years=0.25, rate=0.04, sigma=0.2),
    dict(spot=100, strike=100, t_years=0.0, rate=0.04, sigma=0.2),
    dict(spot=100, strike=100, t_years=0.25, rate=0.04, sigma=0.0),
])
def test_gamma_zero_for_degenerate_inputs(bad):
    assert bsm_gamma(**bad) == 0.0


def test_gex_sign_convention():
    # Call positive, put negative (dealers structurally short both).
    assert gex_dollar(0.05, 1000, 100, "C") > 0
    assert gex_dollar(0.05, 1000, 100, "P") < 0
    assert gex_dollar(0.05, 1000, 100, "call") == -gex_dollar(0.05, 1000, 100, "put")


def test_gex_invalid_type_raises():
    with pytest.raises(ValueError):
        gex_dollar(0.05, 1000, 100, "X")
