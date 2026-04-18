"""Central scanner – orchestrates all five workflows into a DailyScanResult."""

from __future__ import annotations

from stock_hunter.data_sources import DataSources
from stock_hunter.models import DailyScanResult
from stock_hunter.workflows import (
    ActivistTrackerWorkflow,
    AcquisitionBaitWorkflow,
    MergerArbWorkflow,
    OptionsFlowWorkflow,
    PortfolioWorkflow,
)


class Scanner:
    """Runs all five core workflows and returns an aggregated DailyScanResult.

    Parameters
    ----------
    data_sources:
        A ``DataSources`` bundle.  Pass ``build_mock_data_sources()`` for
        demo/testing or inject real API adapters for live use.
    options_vol_threshold:
        Minimum volume-vs-avg multiplier for flagging unusual options activity
        (default 3.0 = 3× the 30-day average).
    """

    def __init__(
        self,
        data_sources: DataSources,
        options_vol_threshold: float = 3.0,
    ) -> None:
        self._ds = data_sources
        self._merger_arb = MergerArbWorkflow(data_sources)
        self._options_flow = OptionsFlowWorkflow(data_sources, options_vol_threshold)
        self._acq_bait = AcquisitionBaitWorkflow(data_sources)
        self._activist = ActivistTrackerWorkflow(data_sources)
        self._portfolio = PortfolioWorkflow()

    def daily_scan(self) -> DailyScanResult:
        """Execute a full pass of all five workflows."""
        merger_candidates = self._merger_arb.run()
        options_alerts = self._options_flow.run()
        acquisition_bait = self._acq_bait.run()
        activist_positions = self._activist.run()

        conservative, aggressive = self._portfolio.run(
            merger_candidates=merger_candidates,
            options_alerts=options_alerts,
            acquisition_bait=acquisition_bait,
            activist_positions=activist_positions,
        )

        return DailyScanResult(
            merger_arb_candidates=merger_candidates,
            options_alerts=options_alerts,
            acquisition_bait=acquisition_bait,
            activist_positions=activist_positions,
            conservative_basket=conservative,
            aggressive_basket=aggressive,
        )

    def deep_dive(self, ticker: str) -> DailyScanResult:
        """Return a DailyScanResult filtered to a single ticker."""
        result = self.daily_scan()
        return DailyScanResult(
            merger_arb_candidates=[
                c for c in result.merger_arb_candidates if c.ticker.upper() == ticker.upper()
            ],
            options_alerts=[
                a for a in result.options_alerts if a.ticker.upper() == ticker.upper()
            ],
            acquisition_bait=[
                c for c in result.acquisition_bait if c.ticker.upper() == ticker.upper()
            ],
            activist_positions=[
                p for p in result.activist_positions if p.ticker.upper() == ticker.upper()
            ],
            conservative_basket=None,
            aggressive_basket=None,
        )

    def build_basket(self) -> DailyScanResult:
        """Run a full scan and return a result emphasising the basket section."""
        return self.daily_scan()
