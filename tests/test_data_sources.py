"""Tests for data source mock implementations."""

import pytest

from stock_hunter.data_sources import (
    MockCryptoData,
    MockFilingsData,
    MockFlowData,
    MockNewsData,
    MockOptionsData,
    MockPredictionMarkets,
    MockStockData,
    build_mock_data_sources,
    DataSources,
)


class TestMockStockData:
    def setup_method(self) -> None:
        self.src = MockStockData()

    def test_known_price(self) -> None:
        assert self.src.get_price("ACME") == 41.50

    def test_unknown_price_positive(self) -> None:
        price = self.src.get_price("XXXXXX")
        assert price > 0

    def test_fundamentals_known(self) -> None:
        fund = self.src.get_fundamentals("ACME")
        assert "market_cap_m" in fund
        assert fund["sector"] == "Industrials"

    def test_fundamentals_unknown_has_defaults(self) -> None:
        fund = self.src.get_fundamentals("ZZZZ")
        assert "market_cap_m" in fund
        assert "ev_ebitda" in fund

    def test_screen_returns_list(self) -> None:
        tickers = self.src.screen()
        assert isinstance(tickers, list)
        assert len(tickers) > 0


class TestMockOptionsData:
    def setup_method(self) -> None:
        self.src = MockOptionsData()

    def test_returns_activity_above_threshold(self) -> None:
        activity = self.src.get_unusual_activity(vol_threshold=3.0)
        assert len(activity) > 0
        for record in activity:
            assert record["volume_vs_avg"] >= 3.0

    def test_high_threshold_reduces_results(self) -> None:
        low = self.src.get_unusual_activity(vol_threshold=1.0)
        high = self.src.get_unusual_activity(vol_threshold=10.0)
        assert len(high) <= len(low)


class TestMockNewsData:
    def setup_method(self) -> None:
        self.src = MockNewsData()

    def test_search_acme(self) -> None:
        results = self.src.search("ACME")
        assert any("ACME" in r["headline"] for r in results)

    def test_search_no_match(self) -> None:
        results = self.src.search("xyzzy_no_match")
        assert results == []


class TestMockFilingsData:
    def setup_method(self) -> None:
        self.src = MockFilingsData()

    def test_search_by_fund(self) -> None:
        results = self.src.search("Starboard Value", form_type="SC 13D")
        assert len(results) > 0
        assert results[0]["filer"] == "Starboard Value"

    def test_search_by_ticker(self) -> None:
        results = self.src.search("FWRD", form_type="SC 13D")
        assert len(results) > 0
        assert any(r["ticker"] == "FWRD" for r in results)


class TestMockCryptoData:
    def setup_method(self) -> None:
        self.src = MockCryptoData()

    def test_known_price(self) -> None:
        assert self.src.get_price("RNDR") == 8.42

    def test_screen(self) -> None:
        symbols = self.src.screen()
        assert "RNDR" in symbols


class TestMockPredictionMarkets:
    def setup_method(self) -> None:
        self.src = MockPredictionMarkets()

    def test_search_acme(self) -> None:
        results = self.src.search("ACME")
        assert any("ACME" in r["market"] for r in results)


class TestMockFlowData:
    def setup_method(self) -> None:
        self.src = MockFlowData()

    def test_get_all_flow(self) -> None:
        flow = self.src.get_flow()
        assert len(flow) > 0

    def test_get_filtered_flow(self) -> None:
        flow = self.src.get_flow("ACME")
        assert all("ACME" in f["ticker"] or "ACME" in f["note"] for f in flow)


class TestBuildMockDataSources:
    def test_returns_data_sources(self) -> None:
        ds = build_mock_data_sources()
        assert isinstance(ds, DataSources)
        assert isinstance(ds.stocks, MockStockData)
        assert isinstance(ds.options, MockOptionsData)
