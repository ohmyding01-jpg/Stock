"""Tests for domain models."""

import pytest

from stock_hunter.models import (
    ArbType,
    Basket,
    MergerArbCandidate,
    OptionDirection,
    OptionsFlowAlert,
    RiskLabel,
    TradeIdea,
)


class TestMergerArbCandidate:
    def _make(self, current: float, offer: float, pre: float = 30.0) -> MergerArbCandidate:
        return MergerArbCandidate(
            ticker="TST",
            pre_announcement_price=pre,
            current_price=current,
            offer_price=offer,
            deal_type="Cash",
            expected_close_date="2024-Q3",
        )

    def test_spread_pct_positive(self) -> None:
        c = self._make(current=45.0, offer=47.0)
        assert abs(c.spread_pct - 4.44) < 0.1

    def test_spread_pct_zero_price(self) -> None:
        c = self._make(current=0.0, offer=10.0)
        assert c.spread_pct == 0.0

    def test_upside_pct(self) -> None:
        c = self._make(current=45.0, offer=47.0, pre=30.0)
        expected = (47.0 - 30.0) / 30.0 * 100
        assert abs(c.upside_pct - expected) < 0.1

    def test_upside_pct_zero_pre_price(self) -> None:
        c = self._make(current=45.0, offer=47.0, pre=0.0)
        assert c.upside_pct == 0.0

    def test_default_arb_type(self) -> None:
        c = self._make(current=45.0, offer=47.0)
        assert c.arb_type == ArbType.SPECULATIVE


class TestOptionsFlowAlert:
    def test_construction(self) -> None:
        alert = OptionsFlowAlert(
            ticker="ACME",
            stock_price=41.50,
            direction=OptionDirection.BULLISH,
            key_strikes=["$45C"],
            expiry="2024-06-21",
            volume_vs_avg=8.4,
            iv_change_pct=12.3,
            trade_type="OTM call sweep",
        )
        assert alert.ticker == "ACME"
        assert alert.direction == OptionDirection.BULLISH
        assert alert.risk_label == RiskLabel.LOTTERY_TICKET  # default


class TestBasket:
    def _make_idea(self, weight: float) -> TradeIdea:
        return TradeIdea(
            name="Test idea",
            asset_class="Stock",
            thesis="thesis",
            entry_level="$10",
            invalidation="break $8",
            time_horizon="1y",
            weight_pct=weight,
        )

    def test_total_weight(self) -> None:
        basket = Basket(
            name="Test",
            ideas=[self._make_idea(30.0), self._make_idea(20.0), self._make_idea(50.0)],
        )
        assert basket.total_weight == 100.0

    def test_empty_basket(self) -> None:
        basket = Basket(name="Empty")
        assert basket.total_weight == 0.0
