"""Tests for the Scanner and CLI."""

import pytest

from stock_hunter.data_sources import build_mock_data_sources
from stock_hunter.models import DailyScanResult
from stock_hunter.scanner import Scanner


@pytest.fixture()
def scanner():
    return Scanner(build_mock_data_sources())


class TestScanner:
    def test_daily_scan_returns_result(self, scanner) -> None:
        result = scanner.daily_scan()
        assert isinstance(result, DailyScanResult)

    def test_daily_scan_all_sections_populated(self, scanner) -> None:
        result = scanner.daily_scan()
        assert result.merger_arb_candidates
        assert result.options_alerts
        assert result.acquisition_bait
        assert result.activist_positions
        assert result.conservative_basket is not None
        assert result.aggressive_basket is not None

    def test_deep_dive_filters_ticker(self, scanner) -> None:
        result = scanner.deep_dive("ACME")
        # All returned items must reference ACME
        for c in result.merger_arb_candidates:
            assert c.ticker == "ACME"
        for a in result.options_alerts:
            assert a.ticker == "ACME"
        for c in result.acquisition_bait:
            assert c.ticker == "ACME"
        for p in result.activist_positions:
            assert p.ticker == "ACME"

    def test_deep_dive_unknown_ticker_empty(self, scanner) -> None:
        result = scanner.deep_dive("ZZZZ")
        assert result.merger_arb_candidates == []
        assert result.options_alerts == []
        assert result.acquisition_bait == []
        assert result.activist_positions == []

    def test_deep_dive_no_baskets(self, scanner) -> None:
        result = scanner.deep_dive("ACME")
        assert result.conservative_basket is None
        assert result.aggressive_basket is None

    def test_build_basket_returns_result_with_baskets(self, scanner) -> None:
        result = scanner.build_basket()
        assert result.conservative_basket is not None
        assert result.aggressive_basket is not None


class TestCLI:
    """Smoke-tests for the CLI entry point."""

    def test_daily_scan_runs_without_error(self, capsys) -> None:
        from stock_hunter.main import main

        exit_code = main(["daily-scan"])
        assert exit_code == 0

    def test_deep_dive_runs_without_error(self, capsys) -> None:
        from stock_hunter.main import main

        exit_code = main(["deep-dive", "ACME"])
        assert exit_code == 0

    def test_build_basket_runs_without_error(self, capsys) -> None:
        from stock_hunter.main import main

        exit_code = main(["build-basket"])
        assert exit_code == 0

    def test_unknown_command_exits_nonzero(self) -> None:
        from stock_hunter.main import main

        with pytest.raises(SystemExit) as exc_info:
            main(["unknown-command"])
        assert exc_info.value.code != 0
