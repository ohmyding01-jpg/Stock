"""CLI entry point for Stock Hunter.

Usage
-----
# Run the full daily scan (demo mode with mock data):
    stock-hunter daily-scan

# Deep-dive into a single ticker:
    stock-hunter deep-dive ACME

# Build and display the diversified baskets:
    stock-hunter build-basket

All commands use mock data by default (no API keys required).
Set environment variables (see README) to connect live data adapters.
"""

from __future__ import annotations

import argparse
import sys

from stock_hunter.data_sources import build_mock_data_sources
from stock_hunter.output import render_daily_scan
from stock_hunter.scanner import Scanner


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="stock-hunter",
        description="Automated Event Hunter & Trading Research Assistant",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("daily-scan", help="Run a full pass of all five workflows")

    deep = sub.add_parser("deep-dive", help="Focus all workflows on a single ticker")
    deep.add_argument("ticker", type=str, help="Ticker symbol, e.g. ACME")

    sub.add_parser(
        "build-basket",
        help="Assemble the best current ideas into diversified model baskets",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    data_sources = build_mock_data_sources()
    scanner = Scanner(data_sources)

    if args.command == "daily-scan":
        result = scanner.daily_scan()
        render_daily_scan(result)

    elif args.command == "deep-dive":
        result = scanner.deep_dive(args.ticker.upper())
        render_daily_scan(result)

    elif args.command == "build-basket":
        result = scanner.build_basket()
        # Render only the basket sections + header
        from stock_hunter.output import (
            _render_baskets,
            _render_header,
            _render_risks,
            console,
        )
        from datetime import datetime, timezone

        scan_date = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        _render_header(scan_date)
        _render_baskets(result)
        _render_risks()

    return 0


if __name__ == "__main__":
    sys.exit(main())
