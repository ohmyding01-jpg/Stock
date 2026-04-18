"""Abstract interfaces for all external data sources.

Each interface declares the contract (method signatures + return types).
Concrete adapters – real API wrappers or the built-in ``MockDataSources`` –
implement these classes.  All workflows depend only on the ABC, so swapping
a live data provider requires no changes to workflow code.
"""

from __future__ import annotations

import abc
import random
from typing import Any


# ---------------------------------------------------------------------------
# Base interface
# ---------------------------------------------------------------------------


class DataSourceBase(abc.ABC):
    """Mixin that every concrete data-source must inherit."""


# ---------------------------------------------------------------------------
# Individual source contracts
# ---------------------------------------------------------------------------


class StockDataSource(DataSourceBase):
    """Equity price and fundamental data."""

    @abc.abstractmethod
    def get_price(self, symbol: str) -> float:
        """Return the current price for *symbol*."""

    @abc.abstractmethod
    def get_fundamentals(self, symbol: str) -> dict[str, Any]:
        """Return a dict with keys: market_cap_m, ev_ebitda, fcf_yield_pct,
        net_debt_ebitda, sector, description."""

    @abc.abstractmethod
    def screen(self, **criteria: Any) -> list[str]:
        """Return a list of tickers that satisfy *criteria*."""


class OptionsDataSource(DataSourceBase):
    """Options chain and flow data."""

    @abc.abstractmethod
    def get_unusual_activity(
        self,
        vol_threshold: float = 3.0,
    ) -> list[dict[str, Any]]:
        """Return contracts where volume/OI ≥ *vol_threshold* × 30-day avg."""


class NewsDataSource(DataSourceBase):
    """Full-text news search."""

    @abc.abstractmethod
    def search(self, query: str, timeframe: str = "1d") -> list[dict[str, Any]]:
        """Return a list of articles matching *query* within *timeframe*."""


class FilingsDataSource(DataSourceBase):
    """SEC / regulatory filing search."""

    @abc.abstractmethod
    def search(self, ticker_or_fund: str, form_type: str) -> list[dict[str, Any]]:
        """Return filings of *form_type* for *ticker_or_fund*."""


class CryptoDataSource(DataSourceBase):
    """Cryptocurrency price and on-chain data."""

    @abc.abstractmethod
    def get_price(self, symbol: str, exchange: str = "binance") -> float:
        """Return current price of *symbol* on *exchange*."""

    @abc.abstractmethod
    def screen(self, **criteria: Any) -> list[str]:
        """Return symbols matching *criteria*."""


class PredictionMarketSource(DataSourceBase):
    """Prediction market data (e.g. Polymarket)."""

    @abc.abstractmethod
    def search(self, query: str, timeframe: str = "1d") -> list[dict[str, Any]]:
        """Return relevant prediction-market contracts."""


class FlowDataSource(DataSourceBase):
    """Large block trades, dark-pool prints, and options-flow data."""

    @abc.abstractmethod
    def get_flow(self, query: str = "") -> list[dict[str, Any]]:
        """Return recent notable flow records."""


# ---------------------------------------------------------------------------
# Bundled container
# ---------------------------------------------------------------------------


class DataSources:
    """Holds one instance of each source – injected into every workflow."""

    def __init__(
        self,
        stocks: StockDataSource,
        options: OptionsDataSource,
        news: NewsDataSource,
        filings: FilingsDataSource,
        crypto: CryptoDataSource,
        prediction_markets: PredictionMarketSource,
        flow: FlowDataSource,
    ) -> None:
        self.stocks = stocks
        self.options = options
        self.news = news
        self.filings = filings
        self.crypto = crypto
        self.prediction_markets = prediction_markets
        self.flow = flow


# ---------------------------------------------------------------------------
# Mock implementations (for demo / testing when no live keys are available)
# ---------------------------------------------------------------------------


class MockStockData(StockDataSource):
    """Deterministic-ish mock that returns plausible-looking numbers."""

    _PRICES: dict[str, float] = {
        "ACME": 41.50,
        "BFLY": 18.20,
        "CDLX": 7.80,
        "DSGN": 22.10,
        "EVTC": 33.40,
        "FWRD": 84.60,
        "GSKY": 11.05,
        "HIMS": 14.20,
    }
    _FUNDAMENTALS: dict[str, dict[str, Any]] = {
        "ACME": {
            "market_cap_m": 2_100,
            "ev_ebitda": 7.2,
            "fcf_yield_pct": 8.1,
            "net_debt_ebitda": 0.8,
            "sector": "Industrials",
            "description": "Specialty chemicals & coatings",
        },
        "BFLY": {
            "market_cap_m": 850,
            "ev_ebitda": 12.4,
            "fcf_yield_pct": 5.3,
            "net_debt_ebitda": -0.5,
            "sector": "MedTech",
            "description": "Portable ultrasound devices",
        },
        "CDLX": {
            "market_cap_m": 410,
            "ev_ebitda": 6.1,
            "fcf_yield_pct": 9.8,
            "net_debt_ebitda": 0.3,
            "sector": "Fintech",
            "description": "Card-linked offer platform",
        },
        "DSGN": {
            "market_cap_m": 680,
            "ev_ebitda": 9.5,
            "fcf_yield_pct": 7.2,
            "net_debt_ebitda": 0.1,
            "sector": "Software",
            "description": "Collaborative design SaaS",
        },
        "EVTC": {
            "market_cap_m": 1_700,
            "ev_ebitda": 8.3,
            "fcf_yield_pct": 10.4,
            "net_debt_ebitda": 1.2,
            "sector": "Payments",
            "description": "Latin-America payment processing",
        },
        "FWRD": {
            "market_cap_m": 3_200,
            "ev_ebitda": 5.9,
            "fcf_yield_pct": 11.2,
            "net_debt_ebitda": 0.5,
            "sector": "Transportation",
            "description": "Regional LTL freight carrier",
        },
        "GSKY": {
            "market_cap_m": 290,
            "ev_ebitda": 4.8,
            "fcf_yield_pct": 6.5,
            "net_debt_ebitda": 0.9,
            "sector": "Fintech",
            "description": "Point-of-sale lending platform",
        },
        "HIMS": {
            "market_cap_m": 1_350,
            "ev_ebitda": 14.7,
            "fcf_yield_pct": 4.1,
            "net_debt_ebitda": -0.8,
            "sector": "DTC Healthcare",
            "description": "Direct-to-consumer telehealth & Rx",
        },
    }

    def get_price(self, symbol: str) -> float:
        return self._PRICES.get(symbol, round(random.uniform(10, 200), 2))

    def get_fundamentals(self, symbol: str) -> dict[str, Any]:
        return self._FUNDAMENTALS.get(
            symbol,
            {
                "market_cap_m": round(random.uniform(200, 5000), 0),
                "ev_ebitda": round(random.uniform(4, 20), 1),
                "fcf_yield_pct": round(random.uniform(2, 12), 1),
                "net_debt_ebitda": round(random.uniform(-1, 3), 1),
                "sector": "Unknown",
                "description": "No description available",
            },
        )

    def screen(self, **criteria: Any) -> list[str]:  # noqa: ARG002
        return list(self._PRICES.keys())


class MockOptionsData(OptionsDataSource):
    """Returns a small set of hard-coded unusual-activity records."""

    _ACTIVITY: list[dict[str, Any]] = [
        {
            "ticker": "ACME",
            "stock_price": 41.50,
            "direction": "bullish",
            "strikes": ["$45C", "$50C"],
            "expiry": "2024-06-21",
            "volume_vs_avg": 8.4,
            "iv_change_pct": +12.3,
            "trade_type": "OTM call sweep",
            "catalyst": "Rumoured acquisition by industrial conglomerate",
        },
        {
            "ticker": "BFLY",
            "stock_price": 18.20,
            "direction": "bearish",
            "strikes": ["$15P", "$12.5P"],
            "expiry": "2024-05-17",
            "volume_vs_avg": 4.7,
            "iv_change_pct": +8.9,
            "trade_type": "Downside put block",
            "catalyst": "Upcoming FDA panel review",
        },
        {
            "ticker": "HIMS",
            "stock_price": 14.20,
            "direction": "bullish",
            "strikes": ["$16C", "$18C", "$20C"],
            "expiry": "2024-07-19",
            "volume_vs_avg": 6.1,
            "iv_change_pct": +15.5,
            "trade_type": "OTM call sweep",
            "catalyst": "Earnings beat expectations; rumours of strategic partnership",
        },
    ]

    def get_unusual_activity(self, vol_threshold: float = 3.0) -> list[dict[str, Any]]:
        return [r for r in self._ACTIVITY if r["volume_vs_avg"] >= vol_threshold]


class MockNewsData(NewsDataSource):
    """Returns canned news headlines."""

    _HEADLINES: list[dict[str, Any]] = [
        {
            "headline": "IndustrialCo considers acquisition of ACME for $47/share",
            "source": "WSJ",
            "date": "2024-04-17",
            "url": "https://example.com/acme-deal",
        },
        {
            "headline": "BFLY FDA panel raises questions about portable ultrasound data",
            "source": "Reuters",
            "date": "2024-04-17",
            "url": "https://example.com/bfly-fda",
        },
        {
            "headline": "HIMS beats Q1 estimates; GLP-1 partnership in talks",
            "source": "Bloomberg",
            "date": "2024-04-17",
            "url": "https://example.com/hims-q1",
        },
        {
            "headline": "Activist fund Starboard builds 9% stake in FWRD",
            "source": "FT",
            "date": "2024-04-16",
            "url": "https://example.com/fwrd-activist",
        },
    ]

    def search(self, query: str, timeframe: str = "1d") -> list[dict[str, Any]]:  # noqa: ARG002
        q = query.lower()
        return [h for h in self._HEADLINES if any(w in h["headline"].lower() for w in q.split())]


class MockFilingsData(FilingsDataSource):
    """Returns canned 13F / SC 13D filing stubs."""

    _FILINGS: list[dict[str, Any]] = [
        {
            "filer": "Starboard Value",
            "ticker": "FWRD",
            "form": "SC 13D",
            "date": "2024-04-15",
            "position_m": 187,
            "pct_of_company": 9.1,
            "summary": "Acquired 9.1% stake; letter demands board refreshment and "
            "strategic alternatives review including sale process.",
        },
        {
            "filer": "Elliott Management",
            "ticker": "EVTC",
            "form": "13F",
            "date": "2024-04-12",
            "position_m": 310,
            "pct_of_company": 6.8,
            "summary": "Increased position; Elliott historically pushes for M&A "
            "or operational improvements in payment-sector targets.",
        },
        {
            "filer": "ValueAct Capital",
            "ticker": "CDLX",
            "form": "13F",
            "date": "2024-04-10",
            "position_m": 95,
            "pct_of_company": 11.2,
            "summary": "Disclosed new position; ValueAct known for constructive "
            "engagement focused on operational excellence.",
        },
    ]

    def search(self, ticker_or_fund: str, form_type: str) -> list[dict[str, Any]]:  # noqa: ARG002
        key = ticker_or_fund.lower()
        return [
            f
            for f in self._FILINGS
            if key in f["ticker"].lower() or key in f["filer"].lower()
        ]


class MockCryptoData(CryptoDataSource):
    """Returns a small set of crypto tokens."""

    _PRICES: dict[str, float] = {
        "RNDR": 8.42,
        "AR": 27.15,
        "SAFE": 1.83,
        "PENDLE": 4.61,
        "DYDX": 2.07,
    }

    def get_price(self, symbol: str, exchange: str = "binance") -> float:  # noqa: ARG002
        return self._PRICES.get(symbol, round(random.uniform(0.5, 50), 4))

    def screen(self, **criteria: Any) -> list[str]:  # noqa: ARG002
        return list(self._PRICES.keys())


class MockPredictionMarkets(PredictionMarketSource):
    """Returns canned Polymarket-style contract data."""

    _CONTRACTS: list[dict[str, Any]] = [
        {
            "market": "Will ACME acquisition close by Q3 2024?",
            "yes_price": 0.71,
            "no_price": 0.29,
            "volume_24h": 85_000,
            "ticker_ref": "ACME",
        },
        {
            "market": "Will the Fed cut rates in June 2024?",
            "yes_price": 0.38,
            "no_price": 0.62,
            "volume_24h": 320_000,
            "ticker_ref": None,
        },
        {
            "market": "Will BFLY receive FDA clearance for new device by end-2024?",
            "yes_price": 0.44,
            "no_price": 0.56,
            "volume_24h": 42_000,
            "ticker_ref": "BFLY",
        },
    ]

    def search(self, query: str, timeframe: str = "1d") -> list[dict[str, Any]]:  # noqa: ARG002
        q = query.lower()
        return [c for c in self._CONTRACTS if any(w in c["market"].lower() for w in q.split())]


class MockFlowData(FlowDataSource):
    """Returns canned block-trade / dark-pool prints."""

    _FLOW: list[dict[str, Any]] = [
        {
            "ticker": "ACME",
            "type": "dark pool",
            "size_m": 24.5,
            "price": 41.20,
            "side": "buy",
            "note": "Large dark-pool print at 41.20 – slightly above prevailing market",
        },
        {
            "ticker": "FWRD",
            "type": "block trade",
            "size_m": 31.0,
            "price": 84.50,
            "side": "buy",
            "note": "Block buy tied to Starboard activist position build",
        },
        {
            "ticker": "HIMS",
            "type": "options flow",
            "size_m": 4.8,
            "price": 0.85,
            "side": "buy",
            "note": "Sweep of $16 calls, July expiry; bullish intent",
        },
    ]

    def get_flow(self, query: str = "") -> list[dict[str, Any]]:
        if not query:
            return self._FLOW
        q = query.lower()
        return [f for f in self._FLOW if q in f["ticker"].lower() or q in f["note"].lower()]


def build_mock_data_sources() -> DataSources:
    """Return a ``DataSources`` bundle populated with all mock adapters."""
    return DataSources(
        stocks=MockStockData(),
        options=MockOptionsData(),
        news=MockNewsData(),
        filings=MockFilingsData(),
        crypto=MockCryptoData(),
        prediction_markets=MockPredictionMarkets(),
        flow=MockFlowData(),
    )
