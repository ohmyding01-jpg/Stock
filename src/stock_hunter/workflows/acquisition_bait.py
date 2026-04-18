"""Workflow 3 – Acquisition Bait Screener.

Identifies small and mid-cap stocks (and crypto projects) whose profiles
are consistent with a strategic takeover target.
"""

from __future__ import annotations

from typing import Any

from stock_hunter.data_sources import DataSources
from stock_hunter.models import AcquisitionBaitCandidate


# Scoring weights for "takeover attractiveness"
_WEIGHTS = {
    "low_ev_ebitda": 25,       # cheap vs. peers
    "strong_fcf": 20,          # cash generative
    "clean_balance_sheet": 20, # low net debt
    "mid_cap": 15,             # sweet-spot size
    "high_insider_own": 20,    # alignment
}

# Static metadata that supplements fundamentals (would come from live source)
_EQUITY_METADATA: dict[str, dict[str, Any]] = {
    "ACME": {
        "insider_own_pct": 14.2,
        "why_target": [
            "Trades at 7.2× EV/EBITDA vs. sector median of 12×; clear value gap.",
            "Strong free-cash-flow yield (8.1%) funds potential LBO debt service.",
            "Clean balance sheet (0.8× net debt/EBITDA) leaves room for acquisition premium.",
            "Specialty-coatings IP is difficult to replicate organically.",
            "No dominant controlling shareholder; board amenable to value-maximising deals.",
        ],
        "likely_acquirers": [
            "IndustrialCo (PPG-like): geographic expansion into ACME's niche markets.",
            "Private equity (KKR/Carlyle): FCF profile suits LBO; add-on bolt-ons available.",
            "Asian conglomerate (e.g. Nitto Denko): technology IP acquisition thesis.",
        ],
        "prior_rumors": "WSJ rumour piece Apr-2024 citing 'deal exploration'.",
    },
    "EVTC": {
        "insider_own_pct": 8.7,
        "why_target": [
            "Dominant market share in Caribbean/LatAm payments – hard to replicate.",
            "FCF yield 10.4% with consistent revenue streams from long-term contracts.",
            "EV/EBITDA of 8.3× is a discount to US peer Shift4 (14×).",
            "Elliott Management increasing stake signals price pressure on management.",
            "Would give a larger processor instant scale in under-penetrated markets.",
        ],
        "likely_acquirers": [
            "Global Payments / Worldpay: LatAm coverage gap.",
            "Visa / Mastercard (non-bank): network infrastructure consolidation.",
            "Fiserv: cross-sell opportunity with existing US banking clients.",
        ],
        "prior_rumors": "Elliott 13F filing Apr-2024; no formal deal announcement.",
    },
    "CDLX": {
        "insider_own_pct": 18.5,
        "why_target": [
            "Card-linked-offer tech with direct bank data-sharing agreements – moat.",
            "FCF yield ~9.8% at current valuation.",
            "Net debt near zero; balance sheet pristine.",
            "Strategic for any large bank or ad-tech platform seeking purchase-based targeting.",
            "ValueAct 11% stake implies constructive pressure toward sale or optimisation.",
        ],
        "likely_acquirers": [
            "JPMorgan Chase: wants to monetise Chase Offers natively.",
            "Mastercard: complements Priceless Cities / Data & Services arm.",
            "The Trade Desk: enters deterministic purchase-data segment.",
        ],
        "prior_rumors": "ValueAct disclosed 11.2% stake; no formal process announced.",
    },
    "FWRD": {
        "insider_own_pct": 6.1,
        "why_target": [
            "Regional LTL network is expensive to build organically – strategic premium likely.",
            "11.2% FCF yield with EV/EBITDA of 5.9× vs. ODFL at 18×.",
            "Starboard activist already demanding a strategic review.",
            "Fragmented LTL sector undergoing consolidation (XPO, ArcBest).",
            "Real-estate portfolio (terminals) provides hard-asset value floor.",
        ],
        "likely_acquirers": [
            "XPO Logistics: fill eastern US density gaps.",
            "FedEx Freight: expand regional footprint.",
            "Infrastructure-focused PE (Brookfield): monetise terminal real estate.",
        ],
        "prior_rumors": "Starboard SC 13D filing Apr-2024 demanding strategic alternatives.",
    },
}

_CRYPTO_CANDIDATES: list[dict[str, Any]] = [
    {
        "ticker": "RNDR",
        "why_target": [
            "Decentralised GPU-rendering marketplace with growing AI/ML usage – strategic for AWS/GCP.",
            "Revenue (fees) growing >200% YoY; FDV still only ~$3B vs. centralised peers.",
            "Strong developer community and IP difficult to replicate in-house.",
        ],
        "likely_acquirers": [
            "NVIDIA: complementary to Omniverse; eliminate competitive threat.",
            "Amazon Web Services: GPU capacity aggregation play.",
            "Animoca Brands: Web3 gaming + rendering synergies.",
        ],
        "prior_rumors": "NVIDIA strategic partnership rumour (unconfirmed) – Q1 2024.",
    },
    {
        "ticker": "PENDLE",
        "why_target": [
            "Yield-trading protocol with rapidly growing TVL (>$4B) but low FDV (~$700M).",
            "DeFi yield-curve infrastructure – rare and composable IP.",
            "Potential integration target for any large DeFi protocol seeking fixed-income primitives.",
        ],
        "likely_acquirers": [
            "Aave / Compound: add fixed-rate lending to variable-rate protocols.",
            "Binance Labs: strategic investment or full acquisition for exchange yield products.",
            "BlackRock / Franklin Templeton: tokenised Treasury yield distribution.",
        ],
        "prior_rumors": "No formal rumours; listed here on structural acquisition-bait thesis.",
    },
]


class AcquisitionBaitWorkflow:
    """Run the Acquisition Bait Screener."""

    def __init__(self, data_sources: DataSources) -> None:
        self._ds = data_sources

    def _score_equity(self, ticker: str, meta: dict[str, Any]) -> float:
        """Compute a rough attractiveness score (0–100)."""
        fund = self._ds.stocks.get_fundamentals(ticker)
        score = 0.0
        ev = fund.get("ev_ebitda") or 99
        if ev < 8:
            score += _WEIGHTS["low_ev_ebitda"]
        elif ev < 12:
            score += _WEIGHTS["low_ev_ebitda"] * 0.5

        fcf = fund.get("fcf_yield_pct") or 0
        if fcf > 8:
            score += _WEIGHTS["strong_fcf"]
        elif fcf > 5:
            score += _WEIGHTS["strong_fcf"] * 0.5

        nd_ebitda = fund.get("net_debt_ebitda") or 99
        if nd_ebitda < 1:
            score += _WEIGHTS["clean_balance_sheet"]
        elif nd_ebitda < 2:
            score += _WEIGHTS["clean_balance_sheet"] * 0.5

        mc = fund.get("market_cap_m") or 0
        if 300 <= mc <= 5_000:
            score += _WEIGHTS["mid_cap"]

        insider = meta.get("insider_own_pct") or 0
        if insider > 10:
            score += _WEIGHTS["high_insider_own"]
        elif insider > 5:
            score += _WEIGHTS["high_insider_own"] * 0.5

        return score

    def run(self) -> list[AcquisitionBaitCandidate]:
        candidates: list[AcquisitionBaitCandidate] = []

        # --- Equities ---
        for ticker, meta in _EQUITY_METADATA.items():
            fund = self._ds.stocks.get_fundamentals(ticker)
            score = self._score_equity(ticker, meta)
            if score < 40:
                continue  # not attractive enough
            candidate = AcquisitionBaitCandidate(
                ticker=ticker,
                asset_class="Stock",
                market_cap_m=fund.get("market_cap_m", 0),
                ev_ebitda=fund.get("ev_ebitda"),
                fcf_yield_pct=fund.get("fcf_yield_pct", 0),
                net_debt_ebitda=fund.get("net_debt_ebitda"),
                why_target=meta["why_target"],
                likely_acquirers=meta["likely_acquirers"],
                prior_rumors=meta.get("prior_rumors", ""),
            )
            candidates.append(candidate)

        # --- Crypto ---
        for c in _CRYPTO_CANDIDATES:
            price = self._ds.crypto.get_price(c["ticker"])
            candidate = AcquisitionBaitCandidate(
                ticker=c["ticker"],
                asset_class="Crypto",
                market_cap_m=round(price * 1e6 / 1_000, 0),  # rough FDV proxy
                ev_ebitda=None,
                fcf_yield_pct=0.0,
                net_debt_ebitda=None,
                why_target=c["why_target"],
                likely_acquirers=c["likely_acquirers"],
                prior_rumors=c.get("prior_rumors", ""),
            )
            candidates.append(candidate)

        return candidates
