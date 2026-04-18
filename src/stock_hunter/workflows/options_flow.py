"""Workflow 2 – Unusual Options Volume & Flow.

Scans for contracts with volume/OI ≥ 3× the 30-day average, cross-checks
news for catalysts, and generates 1-2 speculative trade structures per alert.
"""

from __future__ import annotations

from stock_hunter.data_sources import DataSources
from stock_hunter.models import OptionDirection, OptionsFlowAlert, RiskLabel


def _map_direction(raw: str) -> OptionDirection:
    d = raw.lower()
    if d == "bullish":
        return OptionDirection.BULLISH
    if d == "bearish":
        return OptionDirection.BEARISH
    return OptionDirection.NEUTRAL


def _build_thesis(record: dict, news_snippets: list[dict]) -> tuple[str, str, RiskLabel]:
    """Return (thesis, invalidation, risk_label) from flow record + news."""
    direction = record["direction"].lower()
    ticker = record["ticker"]
    catalyst = record.get("catalyst", "")

    # Pull first news headline as confirmation
    headline = news_snippets[0]["headline"] if news_snippets else catalyst or "No headline found"

    if direction == "bullish":
        thesis = (
            f"Large call sweeps in {ticker} suggest market participants are positioning for "
            f"a near-term move higher. Catalyst: {headline}."
        )
        invalidation = (
            f"Trade invalidated if {ticker} breaks below recent support or catalyst news "
            f"is walked back / denied."
        )
        risk_label = RiskLabel.ASYMMETRIC
    elif direction == "bearish":
        thesis = (
            f"Concentrated downside puts in {ticker} indicate hedging or directional bear "
            f"positioning. Catalyst: {headline}."
        )
        invalidation = (
            f"Trade invalidated if {ticker} rallies above the key put-cluster strike "
            f"or catalyst resolves positively."
        )
        risk_label = RiskLabel.LOTTERY_TICKET
    else:
        thesis = (
            f"Complex spread activity (straddle/spread) detected in {ticker}. "
            f"Positioning for elevated volatility around: {headline}."
        )
        invalidation = f"Trade invalidated if implied volatility collapses before {record.get('expiry', 'expiry')}."
        risk_label = RiskLabel.ASYMMETRIC

    return thesis, invalidation, risk_label


class OptionsFlowWorkflow:
    """Run the Unusual Options Volume & Flow scan."""

    def __init__(self, data_sources: DataSources, vol_threshold: float = 3.0) -> None:
        self._ds = data_sources
        self._vol_threshold = vol_threshold

    def run(self) -> list[OptionsFlowAlert]:
        raw_activity = self._ds.options.get_unusual_activity(self._vol_threshold)
        alerts: list[OptionsFlowAlert] = []

        for record in raw_activity:
            ticker = record["ticker"]
            # Cross-check news for a catalyst
            news_snippets = self._ds.news.search(ticker, timeframe="3d")

            thesis, invalidation, risk_label = _build_thesis(record, news_snippets)

            alert = OptionsFlowAlert(
                ticker=ticker,
                stock_price=record["stock_price"],
                direction=_map_direction(record["direction"]),
                key_strikes=record["strikes"],
                expiry=record["expiry"],
                volume_vs_avg=record["volume_vs_avg"],
                iv_change_pct=record["iv_change_pct"],
                trade_type=record["trade_type"],
                catalyst=record.get("catalyst", ""),
                thesis=thesis,
                invalidation=invalidation,
                risk_label=risk_label,
            )
            alerts.append(alert)

        # Sort: highest volume-vs-avg first
        alerts.sort(key=lambda a: a.volume_vs_avg, reverse=True)
        return alerts
