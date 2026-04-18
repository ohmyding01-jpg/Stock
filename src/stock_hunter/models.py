"""Domain data-models used across all workflows."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------


class ArbType(str, Enum):
    """Classification for a merger-arb candidate."""

    PURE = "Pure arb"
    SPECULATIVE = "Speculative arb"
    PASS = "Pass"


class OptionDirection(str, Enum):
    BULLISH = "Bullish"
    BEARISH = "Bearish"
    NEUTRAL = "Neutral / Complex"


class RiskLabel(str, Enum):
    LOTTERY_TICKET = "🎰 Lottery ticket"
    ASYMMETRIC = "⚡ Asymmetric but uncertain"
    MODERATE = "📊 Moderate risk/reward"
    LOW = "✅ Low risk (late-stage arb)"


# ---------------------------------------------------------------------------
# Merger Arbitrage
# ---------------------------------------------------------------------------


@dataclass
class MergerArbCandidate:
    """A single merger-arb opportunity."""

    ticker: str
    pre_announcement_price: float
    current_price: float
    offer_price: float
    deal_type: str  # e.g. "Cash", "Stock", "Cash+Stock", "LBO"
    expected_close_date: str  # ISO date string or "TBD"
    key_conditions: list[str] = field(default_factory=list)
    risks: list[str] = field(default_factory=list)
    arb_type: ArbType = ArbType.SPECULATIVE
    prediction_market_note: str = ""

    @property
    def spread_pct(self) -> float:
        """(Offer – Current) / Current as a percentage."""
        if self.current_price <= 0:
            return 0.0
        return round((self.offer_price - self.current_price) / self.current_price * 100, 2)

    @property
    def upside_pct(self) -> float:
        """(Offer – Pre-announcement) / Pre-announcement as a percentage."""
        if self.pre_announcement_price <= 0:
            return 0.0
        return round(
            (self.offer_price - self.pre_announcement_price)
            / self.pre_announcement_price
            * 100,
            2,
        )


# ---------------------------------------------------------------------------
# Options / Flow
# ---------------------------------------------------------------------------


@dataclass
class OptionsFlowAlert:
    """Unusual options activity on a single symbol."""

    ticker: str
    stock_price: float
    direction: OptionDirection
    key_strikes: list[str]  # e.g. ["$200C", "$210C"]
    expiry: str  # e.g. "2024-06-21"
    volume_vs_avg: float  # e.g. 5.3 means 5.3× average
    iv_change_pct: float  # change in implied volatility
    trade_type: str  # "OTM call sweep", "Downside puts", "Straddle", …
    catalyst: str = ""
    thesis: str = ""
    invalidation: str = ""
    risk_label: RiskLabel = RiskLabel.LOTTERY_TICKET


# ---------------------------------------------------------------------------
# Acquisition Bait
# ---------------------------------------------------------------------------


@dataclass
class AcquisitionBaitCandidate:
    """A stock or crypto project that looks like a takeover target."""

    ticker: str
    asset_class: str  # "Stock" or "Crypto"
    market_cap_m: float  # in $M
    ev_ebitda: Optional[float]  # enterprise value / EBITDA (None if N/A)
    fcf_yield_pct: float
    net_debt_ebitda: Optional[float]
    why_target: list[str] = field(default_factory=list)
    likely_acquirers: list[str] = field(default_factory=list)
    prior_rumors: str = ""


# ---------------------------------------------------------------------------
# Activist / Whale Tracker
# ---------------------------------------------------------------------------


@dataclass
class ActivistPosition:
    """A notable new or increased activist / whale position."""

    fund_or_whale: str
    ticker: str
    asset_class: str  # "Stock" or "Crypto"
    position_size_m: float  # $M
    pct_of_company: Optional[float]  # for stocks; None for crypto
    playbook_summary: str
    public_letter_or_campaign: str = ""
    overlaps: list[str] = field(default_factory=list)  # e.g. ["Merger arb", "Unusual options"]


# ---------------------------------------------------------------------------
# Portfolio / Basket
# ---------------------------------------------------------------------------


@dataclass
class TradeIdea:
    """A single actionable trade idea."""

    name: str
    asset_class: str  # "Stock", "Options", "Crypto", "Prediction"
    thesis: str
    entry_level: str
    invalidation: str
    time_horizon: str
    weight_pct: float  # suggested allocation within basket
    risk_label: RiskLabel = RiskLabel.MODERATE
    key_risks: list[str] = field(default_factory=list)


@dataclass
class Basket:
    """A diversified collection of trade ideas."""

    name: str  # e.g. "Conservative basket"
    ideas: list[TradeIdea] = field(default_factory=list)
    shared_risks: list[str] = field(default_factory=list)
    correlation_notes: list[str] = field(default_factory=list)

    @property
    def total_weight(self) -> float:
        return round(sum(i.weight_pct for i in self.ideas), 2)


# ---------------------------------------------------------------------------
# Scan Result (aggregates outputs of all 5 workflows)
# ---------------------------------------------------------------------------


@dataclass
class DailyScanResult:
    """Aggregated output from one full pass of all workflows."""

    merger_arb_candidates: list[MergerArbCandidate] = field(default_factory=list)
    options_alerts: list[OptionsFlowAlert] = field(default_factory=list)
    acquisition_bait: list[AcquisitionBaitCandidate] = field(default_factory=list)
    activist_positions: list[ActivistPosition] = field(default_factory=list)
    conservative_basket: Optional[Basket] = None
    aggressive_basket: Optional[Basket] = None
