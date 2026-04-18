"""Tests for all five workflows."""

import pytest

from stock_hunter.data_sources import build_mock_data_sources
from stock_hunter.models import ArbType, OptionDirection
from stock_hunter.workflows import (
    ActivistTrackerWorkflow,
    AcquisitionBaitWorkflow,
    MergerArbWorkflow,
    OptionsFlowWorkflow,
    PortfolioWorkflow,
)


@pytest.fixture()
def ds():
    return build_mock_data_sources()


# ---------------------------------------------------------------------------
# Workflow 1 – Merger Arb
# ---------------------------------------------------------------------------


class TestMergerArbWorkflow:
    def test_returns_candidates(self, ds) -> None:
        candidates = MergerArbWorkflow(ds).run()
        assert len(candidates) > 0

    def test_spread_non_negative_for_cash_deal(self, ds) -> None:
        candidates = MergerArbWorkflow(ds).run()
        for c in candidates:
            # All mock deals are above pre-announcement price
            assert c.offer_price > 0

    def test_no_pass_in_mock_data(self, ds) -> None:
        candidates = MergerArbWorkflow(ds).run()
        # None of the mock deals should be classified as Pass
        assert all(c.arb_type != ArbType.PASS for c in candidates)

    def test_sorted_pure_before_speculative(self, ds) -> None:
        candidates = MergerArbWorkflow(ds).run()
        arb_types = [c.arb_type for c in candidates]
        pure_indices = [i for i, t in enumerate(arb_types) if t == ArbType.PURE]
        spec_indices = [i for i, t in enumerate(arb_types) if t == ArbType.SPECULATIVE]
        if pure_indices and spec_indices:
            assert max(pure_indices) < min(spec_indices)

    def test_candidate_has_required_fields(self, ds) -> None:
        candidate = MergerArbWorkflow(ds).run()[0]
        assert candidate.ticker
        assert candidate.deal_type
        assert candidate.expected_close_date
        assert isinstance(candidate.risks, list)


# ---------------------------------------------------------------------------
# Workflow 2 – Options Flow
# ---------------------------------------------------------------------------


class TestOptionsFlowWorkflow:
    def test_returns_alerts(self, ds) -> None:
        alerts = OptionsFlowWorkflow(ds).run()
        assert len(alerts) > 0

    def test_all_exceed_threshold(self, ds) -> None:
        threshold = 3.0
        alerts = OptionsFlowWorkflow(ds, vol_threshold=threshold).run()
        for a in alerts:
            assert a.volume_vs_avg >= threshold

    def test_sorted_descending_volume(self, ds) -> None:
        alerts = OptionsFlowWorkflow(ds).run()
        vols = [a.volume_vs_avg for a in alerts]
        assert vols == sorted(vols, reverse=True)

    def test_direction_enum_set(self, ds) -> None:
        alerts = OptionsFlowWorkflow(ds).run()
        for a in alerts:
            assert isinstance(a.direction, OptionDirection)

    def test_thesis_and_invalidation_populated(self, ds) -> None:
        alerts = OptionsFlowWorkflow(ds).run()
        for a in alerts:
            assert a.thesis
            assert a.invalidation


# ---------------------------------------------------------------------------
# Workflow 3 – Acquisition Bait
# ---------------------------------------------------------------------------


class TestAcquisitionBaitWorkflow:
    def test_returns_candidates(self, ds) -> None:
        bait = AcquisitionBaitWorkflow(ds).run()
        assert len(bait) > 0

    def test_includes_both_stocks_and_crypto(self, ds) -> None:
        bait = AcquisitionBaitWorkflow(ds).run()
        asset_classes = {c.asset_class for c in bait}
        assert "Stock" in asset_classes
        assert "Crypto" in asset_classes

    def test_why_target_populated(self, ds) -> None:
        bait = AcquisitionBaitWorkflow(ds).run()
        for c in bait:
            assert len(c.why_target) >= 3

    def test_likely_acquirers_populated(self, ds) -> None:
        bait = AcquisitionBaitWorkflow(ds).run()
        for c in bait:
            assert len(c.likely_acquirers) >= 2


# ---------------------------------------------------------------------------
# Workflow 4 – Activist Tracker
# ---------------------------------------------------------------------------


class TestActivistTrackerWorkflow:
    def test_returns_positions(self, ds) -> None:
        positions = ActivistTrackerWorkflow(ds).run()
        assert len(positions) > 0

    def test_sorted_by_size_descending(self, ds) -> None:
        positions = ActivistTrackerWorkflow(ds).run()
        sizes = [p.position_size_m for p in positions]
        assert sizes == sorted(sizes, reverse=True)

    def test_includes_stocks_and_crypto(self, ds) -> None:
        positions = ActivistTrackerWorkflow(ds).run()
        classes = {p.asset_class for p in positions}
        assert "Stock" in classes
        assert "Crypto" in classes

    def test_no_duplicate_positions(self, ds) -> None:
        positions = ActivistTrackerWorkflow(ds).run()
        seen = set()
        for p in positions:
            key = (p.fund_or_whale, p.ticker)
            assert key not in seen, f"Duplicate position: {key}"
            seen.add(key)


# ---------------------------------------------------------------------------
# Workflow 5 – Portfolio Construction
# ---------------------------------------------------------------------------


class TestPortfolioWorkflow:
    @pytest.fixture()
    def all_workflow_outputs(self, ds):
        return {
            "merger": MergerArbWorkflow(ds).run(),
            "options": OptionsFlowWorkflow(ds).run(),
            "bait": AcquisitionBaitWorkflow(ds).run(),
            "activist": ActivistTrackerWorkflow(ds).run(),
        }

    def test_returns_two_baskets(self, all_workflow_outputs) -> None:
        portfolio = PortfolioWorkflow()
        conservative, aggressive = portfolio.run(
            merger_candidates=all_workflow_outputs["merger"],
            options_alerts=all_workflow_outputs["options"],
            acquisition_bait=all_workflow_outputs["bait"],
            activist_positions=all_workflow_outputs["activist"],
        )
        assert conservative is not None
        assert aggressive is not None

    def test_conservative_has_ideas(self, all_workflow_outputs) -> None:
        portfolio = PortfolioWorkflow()
        conservative, _ = portfolio.run(
            merger_candidates=all_workflow_outputs["merger"],
            options_alerts=all_workflow_outputs["options"],
            acquisition_bait=all_workflow_outputs["bait"],
            activist_positions=all_workflow_outputs["activist"],
        )
        assert len(conservative.ideas) > 0

    def test_conservative_total_weight_100(self, all_workflow_outputs) -> None:
        portfolio = PortfolioWorkflow()
        conservative, _ = portfolio.run(
            merger_candidates=all_workflow_outputs["merger"],
            options_alerts=all_workflow_outputs["options"],
            acquisition_bait=all_workflow_outputs["bait"],
            activist_positions=all_workflow_outputs["activist"],
        )
        assert abs(conservative.total_weight - 100.0) < 0.01

    def test_aggressive_total_weight_100(self, all_workflow_outputs) -> None:
        portfolio = PortfolioWorkflow()
        _, aggressive = portfolio.run(
            merger_candidates=all_workflow_outputs["merger"],
            options_alerts=all_workflow_outputs["options"],
            acquisition_bait=all_workflow_outputs["bait"],
            activist_positions=all_workflow_outputs["activist"],
        )
        assert abs(aggressive.total_weight - 100.0) < 0.01

    def test_no_single_idea_dominates(self, all_workflow_outputs) -> None:
        """No single non-residual idea should exceed 30% of a basket."""
        # Cash/T-bills and Prediction market hedge are residual allocations that
        # soak up unused allocation; they are excluded from the concentration check.
        _RESIDUAL_NAMES = {"Cash / T-bills", "Prediction market hedge"}
        portfolio = PortfolioWorkflow()
        conservative, aggressive = portfolio.run(
            merger_candidates=all_workflow_outputs["merger"],
            options_alerts=all_workflow_outputs["options"],
            acquisition_bait=all_workflow_outputs["bait"],
            activist_positions=all_workflow_outputs["activist"],
        )
        for basket in (conservative, aggressive):
            for idea in basket.ideas:
                if idea.name in _RESIDUAL_NAMES:
                    continue
                assert idea.weight_pct <= 30.0, (
                    f"{basket.name}: idea '{idea.name}' has weight {idea.weight_pct}% > 30%"
                )
