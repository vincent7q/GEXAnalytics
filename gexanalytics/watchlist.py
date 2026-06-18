"""Parse ``stocklist.txt`` into a list of ticker symbols (PRD §6, SPEC §3.1).

Contract:
* one ticker per line
* lines beginning with ``#`` are comments
* blank / whitespace-only lines are ignored
* symbols are upper-cased and de-duplicated, preserving first-seen order
"""

from __future__ import annotations

from pathlib import Path


def parse_watchlist(text: str) -> list[str]:
    """Parse watchlist file *contents* into an ordered, de-duplicated symbol list."""
    seen: set[str] = set()
    symbols: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        # Allow a trailing inline comment, e.g. "AAPL  # Apple".
        symbol = line.split("#", 1)[0].strip().upper()
        if not symbol or symbol in seen:
            continue
        seen.add(symbol)
        symbols.append(symbol)
    return symbols


def load_watchlist(path: str | Path) -> list[str]:
    """Read and parse the watchlist file at *path*.

    Uses ``utf-8-sig`` so a UTF-8 BOM (common when the file is saved from a
    Windows editor) is stripped rather than attached to the first symbol.
    """
    return parse_watchlist(Path(path).read_text(encoding="utf-8-sig"))
