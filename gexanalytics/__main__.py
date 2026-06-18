"""Command-line entry point.

Usage (run manually on the server to watch the log):

    python -m gexanalytics              # run the daemon (default)
    python -m gexanalytics daemon       # same as above
    python -m gexanalytics once         # one capture for today, then exit
    python -m gexanalytics once --date 2026-06-17
    python -m gexanalytics once --force # capture even on a non-trading day

All log timestamps are UTC (PRD §10).
"""

from __future__ import annotations

import argparse
import datetime as dt
import logging
import sys
import time

from .config import Config
from .daemon import is_trading_day, run_daemon, run_once


def _configure_logging(log_file: str | None) -> None:
    fmt = logging.Formatter("%(asctime)s UTC | %(levelname)-7s | %(name)s | %(message)s")
    fmt.converter = time.gmtime  # force UTC timestamps
    # Avoid the Windows console (cp1252) choking on any non-ASCII log content.
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    handlers: list[logging.Handler] = [logging.StreamHandler(sys.stdout)]
    if log_file:
        handlers.append(logging.FileHandler(log_file, encoding="utf-8"))
    for h in handlers:
        h.setFormatter(fmt)
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.handlers.clear()
    for h in handlers:
        root.addHandler(h)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="gexanalytics", description=__doc__)
    parser.add_argument(
        "command", nargs="?", default="daemon", choices=["daemon", "once"],
        help="daemon: run the self-scheduling loop; once: single capture then exit",
    )
    parser.add_argument("--date", help="capture date YYYY-MM-DD (once mode; default today ET)")
    parser.add_argument("--force", action="store_true", help="ignore the trading-day check (once mode)")
    parser.add_argument("--log-file", help="also write logs to this file")
    args = parser.parse_args(argv)

    _configure_logging(args.log_file)
    config = Config.from_env()
    log = logging.getLogger("gexanalytics")

    if args.command == "daemon":
        run_daemon(config)
        return 0

    # once
    capture_date = dt.date.fromisoformat(args.date) if args.date else None
    check_date = capture_date or dt.datetime.now(dt.timezone.utc).date()
    if not args.force and not is_trading_day(check_date, config.market_calendar):
        log.warning("%s is not a trading day (%s). Use --force to capture anyway.",
                    check_date, config.market_calendar)
        return 0
    results = run_once(config, capture_date=capture_date)
    ok = sum(1 for v in results.values() if v == "ok")
    log.info("Done: %d/%d symbols ok.", ok, len(results))
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
