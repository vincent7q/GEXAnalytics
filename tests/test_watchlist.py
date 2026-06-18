from gexanalytics.watchlist import parse_watchlist


def test_parses_basic_symbols():
    assert parse_watchlist("SPY\nQQQ\nAAPL") == ["SPY", "QQQ", "AAPL"]


def test_skips_comments_and_blanks():
    text = "# header\n\nSPY\n   \n# another\nQQQ\n"
    assert parse_watchlist(text) == ["SPY", "QQQ"]


def test_uppercases_and_dedupes_preserving_order():
    assert parse_watchlist("spy\nQQQ\nspy\nQqq") == ["SPY", "QQQ"]


def test_strips_inline_comments():
    assert parse_watchlist("AAPL  # Apple Inc\nNVDA#chip") == ["AAPL", "NVDA"]
