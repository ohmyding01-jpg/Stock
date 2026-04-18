"""Workflow 1 – Merger Arbitrage Screen.

Scans for announced cash mergers, LBOs, go-privates, and takeovers.
Classifies each as "Pure arb", "Speculative arb", or "Pass".
"""

from __future__ import annotations

from typing import Any

from stock_hunter.data_sources import DataSources
from stock_hunter.models import ArbType, MergerArbCandidate


# Hard-coded universe of recently announced deals (would come from live API)
_DEAL_UNIVERSE: list[dict[str, Any]] = [
    {
        "ticker": "ACME",
        "pre_price": 33.10,
        "offer_price": 47.00,
        "deal_type": "Cash",
        "expected_close": "2024-Q3",
        "conditions": ["Shareholder vote", "HSR antitrust clearance"],
        "risks": [
            "Regulatory: moderate concentration in specialty coatings",
            "Financing: buyer is investment-grade rated – low risk",
            "Competing bid: unlikely given size",
        ],
        "prediction_market_note": (
            "Polymarket 'Will ACME acquisition close by Q3 2024?' trading at 71 ¢ YES – "
            "implies ~29 % deal-break risk, which is wider than the stock spread suggests."
        ),
    },
    {
        "ticker": "GSKY",
        "pre_price": 6.50,
        "offer_price": 11.50,
        "deal_type": "Cash (LBO)",
        "expected_close": "2024-Q4",
        "conditions": ["Shareholder vote", "CFPB review", "Financing close"],
        "risks": [
            "Financing: LBO dependent on high-yield market conditions",
            "Regulatory: CFPB could demand divestitures",
            "Deal break: sponsor walked away from a prior deal in 2022",
        ],
        "prediction_market_note": (
            "No direct Polymarket contract found. Closest proxy: "
            "'US LBO market reopens in H2 2024' at 55 ¢."
        ),
    },
    {
        "ticker": "CDLX",
        "pre_price": 5.90,
        "offer_price": 8.00,
        "deal_type": "Cash",
        "expected_close": "2024-Q2",
        "conditions": ["Shareholder vote", "FTC review"],
        "risks": [
            "Regulatory: FTC fintech scrutiny elevated",
            "Timing: close date is tight – risk of extension",
        ],
        "prediction_market_note": "No directly relevant prediction-market contract available.",
    },
]


def _classify(candidate: MergerArbCandidate) -> ArbType:
    """Apply simple rule-based classification."""
    spread = candidate.spread_pct
    high_reg_risk = any("regulatory" in r.lower() for r in candidate.risks)
    financing_risk = any("financing" in r.lower() for r in candidate.risks)

    if spread < 2.0:
        return ArbType.PURE
    if spread > 15.0 or financing_risk:
        return ArbType.SPECULATIVE
    if high_reg_risk and spread > 8.0:
        return ArbType.SPECULATIVE
    return ArbType.PURE


class MergerArbWorkflow:
    """Run the Merger Arbitrage Screen."""

    def __init__(self, data_sources: DataSources) -> None:
        self._ds = data_sources

    def run(self) -> list[MergerArbCandidate]:
        candidates: list[MergerArbCandidate] = []
        for deal in _DEAL_UNIVERSE:
            current_price = self._ds.stocks.get_price(deal["ticker"])
            candidate = MergerArbCandidate(
                ticker=deal["ticker"],
                pre_announcement_price=deal["pre_price"],
                current_price=current_price,
                offer_price=deal["offer_price"],
                deal_type=deal["deal_type"],
                expected_close_date=deal["expected_close"],
                key_conditions=deal["conditions"],
                risks=deal["risks"],
                prediction_market_note=deal["prediction_market_note"],
            )
            candidate.arb_type = _classify(candidate)
            candidates.append(candidate)

        # Sort: Pure arb first (smaller spread, lower risk), then Speculative, then Pass
        order = {ArbType.PURE: 0, ArbType.SPECULATIVE: 1, ArbType.PASS: 2}
        candidates.sort(key=lambda c: (order[c.arb_type], -c.spread_pct))
        return candidates
