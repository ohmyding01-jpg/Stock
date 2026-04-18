"""Workflow 4 – Activist 13F & Large-Holder Tracker.

Monitors 13F and SC 13D filings from well-known activists, smart hedge funds,
and crypto whales.  Highlights overlaps with other workflows.
"""

from __future__ import annotations

from stock_hunter.data_sources import DataSources
from stock_hunter.models import ActivistPosition

# Known activists to scan (would be a configurable list in production)
_ACTIVISTS = [
    "Starboard Value",
    "Elliott Management",
    "ValueAct Capital",
    "Carl Icahn",
    "Third Point",
]

# On-chain crypto whale addresses / funds (mocked by name)
_CRYPTO_WHALES = [
    "a16z",
    "Paradigm",
    "Multicoin Capital",
]

# Mapping from ticker to which other workflow categories it also appears in
_OVERLAP_MAP: dict[str, list[str]] = {
    "ACME": ["Merger arb (announced deal)", "Unusual call sweep"],
    "EVTC": ["Acquisition bait (payments sector)"],
    "CDLX": ["Acquisition bait (fintech)"],
    "FWRD": ["Acquisition bait (LTL transport)"],
}


def _determine_overlaps(ticker: str) -> list[str]:
    return _OVERLAP_MAP.get(ticker, [])


class ActivistTrackerWorkflow:
    """Run the Activist 13F & Large-Holder Tracker."""

    def __init__(self, data_sources: DataSources) -> None:
        self._ds = data_sources

    def run(self) -> list[ActivistPosition]:
        positions: list[ActivistPosition] = []

        # --- Equity activists ---
        for activist in _ACTIVISTS:
            filings = self._ds.filings.search(activist, form_type="13F,SC13D")
            for filing in filings:
                position = ActivistPosition(
                    fund_or_whale=filing["filer"],
                    ticker=filing["ticker"],
                    asset_class="Stock",
                    position_size_m=filing["position_m"],
                    pct_of_company=filing.get("pct_of_company"),
                    playbook_summary=filing["summary"],
                    public_letter_or_campaign=filing.get("letter", ""),
                    overlaps=_determine_overlaps(filing["ticker"]),
                )
                # Avoid duplicates
                if not any(
                    p.fund_or_whale == position.fund_or_whale and p.ticker == position.ticker
                    for p in positions
                ):
                    positions.append(position)

        # --- Crypto whales (mocked) ---
        crypto_positions: list[ActivistPosition] = [
            ActivistPosition(
                fund_or_whale="a16z",
                ticker="RNDR",
                asset_class="Crypto",
                position_size_m=45.0,
                pct_of_company=None,
                playbook_summary=(
                    "a16z increased RNDR allocation; typical playbook is long-term "
                    "infrastructure conviction with governance involvement."
                ),
                overlaps=["Acquisition bait (AI/GPU infra)"],
            ),
            ActivistPosition(
                fund_or_whale="Multicoin Capital",
                ticker="PENDLE",
                asset_class="Crypto",
                position_size_m=18.0,
                pct_of_company=None,
                playbook_summary=(
                    "Multicoin initiated a PENDLE position; they typically catalyse "
                    "narrative by publishing research and engaging protocol teams."
                ),
                overlaps=["Acquisition bait (DeFi yield infra)"],
            ),
        ]
        positions.extend(crypto_positions)

        # Sort by position size descending
        positions.sort(key=lambda p: p.position_size_m, reverse=True)
        return positions
