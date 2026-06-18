import datetime as dt

from gexanalytics.daemon import capture_date_for, is_trading_day, next_run_datetime

UTC = dt.timezone.utc


def test_next_run_today_when_time_is_ahead():
    now = dt.datetime(2026, 6, 17, 10, 0, tzinfo=UTC)  # before 22:00
    nxt = next_run_datetime(now, 22, 0)
    assert nxt == dt.datetime(2026, 6, 17, 22, 0, tzinfo=UTC)


def test_next_run_tomorrow_when_time_passed():
    now = dt.datetime(2026, 6, 17, 22, 30, tzinfo=UTC)  # after 22:00
    nxt = next_run_datetime(now, 22, 0)
    assert nxt == dt.datetime(2026, 6, 18, 22, 0, tzinfo=UTC)


def test_next_run_tomorrow_when_exactly_equal():
    now = dt.datetime(2026, 6, 17, 22, 0, tzinfo=UTC)
    nxt = next_run_datetime(now, 22, 0)
    assert nxt.day == 18


def test_capture_date_uses_eastern():
    # 22:00 UTC on 2026-06-17 is 18:00 EDT same day.
    run = dt.datetime(2026, 6, 17, 22, 0, tzinfo=UTC)
    assert capture_date_for(run) == dt.date(2026, 6, 17)


def test_capture_date_rolls_back_after_midnight_utc():
    # 02:00 UTC on 2026-06-18 is 22:00 EDT on 2026-06-17.
    run = dt.datetime(2026, 6, 18, 2, 0, tzinfo=UTC)
    assert capture_date_for(run) == dt.date(2026, 6, 17)


def test_trading_day_true_for_weekday():
    # 2026-06-17 is a Wednesday.
    assert is_trading_day(dt.date(2026, 6, 17)) is True


def test_trading_day_false_for_weekend():
    # 2026-06-20 is a Saturday.
    assert is_trading_day(dt.date(2026, 6, 20)) is False


def test_trading_day_false_for_july_4_observed():
    # July 4, 2026 is a Saturday; market closed.
    assert is_trading_day(dt.date(2026, 7, 4)) is False
