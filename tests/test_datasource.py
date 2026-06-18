import math

from gexanalytics.datasource import _clean_number


def test_clean_number_passes_finite():
    assert _clean_number(1234.0) == 1234.0
    assert _clean_number(0) == 0.0


def test_clean_number_filters_nan():
    # The bug: NaN is truthy, so `x or 0` would NOT catch it.
    assert _clean_number(float("nan")) == 0.0


def test_clean_number_filters_none_and_inf():
    assert _clean_number(None) == 0.0
    assert _clean_number(float("inf")) == 0.0


def test_clean_number_custom_default():
    assert _clean_number(float("nan"), default=-1.0) == -1.0


def test_nan_is_truthy_regression():
    # Documents why the plain `or` guard failed.
    assert bool(float("nan")) is True
