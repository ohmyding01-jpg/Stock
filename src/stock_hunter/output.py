"""Rich-based terminal output formatter for DailyScanResult."""

from __future__ import annotations

from datetime import datetime, timezone

from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table
from rich import box
from rich.text import Text

from stock_hunter.models import (
    ArbType,
    Basket,
    DailyScanResult,
    OptionDirection,
    TradeIdea,
)

console = Console()


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------


def _arb_type_style(arb_type: ArbType) -> str:
    return {
        ArbType.PURE: "green",
        ArbType.SPECULATIVE: "yellow",
        ArbType.PASS: "red",
    }.get(arb_type, "white")


def _direction_style(direction: OptionDirection) -> str:
    return {
        OptionDirection.BULLISH: "green",
        OptionDirection.BEARISH: "red",
        OptionDirection.NEUTRAL: "yellow",
    }.get(direction, "white")


def _safe_ev(ev) -> str:
    return f"{ev:.1f}×" if ev is not None else "N/A"


# ---------------------------------------------------------------------------
# Section renderers
# ---------------------------------------------------------------------------


def _render_header(scan_date: str) -> None:
    console.print(
        Panel(
            Text(
                "🔭  AUTOMATED EVENT HUNTER & TRADING RESEARCH ASSISTANT\n"
                f"Daily Scan  ·  {scan_date}",
                justify="center",
            ),
            style="bold cyan",
            box=box.DOUBLE_EDGE,
        )
    )


def _render_tldr(result: DailyScanResult) -> None:
    console.print(Rule("[bold]TL;DR – Today's Best Opportunities[/bold]", style="cyan"))
    bullets = []
    if result.merger_arb_candidates:
        top = result.merger_arb_candidates[0]
        bullets.append(
            f"📈 Merger arb: [bold]{top.ticker}[/bold] – "
            f"{top.spread_pct:+.1f}% spread to offer ${top.offer_price:.2f} "
            f"({top.arb_type.value})"
        )
    if result.options_alerts:
        top_opt = result.options_alerts[0]
        bullets.append(
            f"⚡ Options flow: [bold]{top_opt.ticker}[/bold] – "
            f"{top_opt.volume_vs_avg:.1f}× avg volume; {top_opt.trade_type}"
        )
    if result.acquisition_bait:
        names = ", ".join(c.ticker for c in result.acquisition_bait[:3])
        bullets.append(f"🎯 Acquisition bait candidates: [bold]{names}[/bold]")
    if result.activist_positions:
        top_act = result.activist_positions[0]
        bullets.append(
            f"🐋 Activist/whale: [bold]{top_act.fund_or_whale}[/bold] in "
            f"[bold]{top_act.ticker}[/bold] (${top_act.position_size_m:.0f}M)"
        )
    bullets.append(
        "⚠️  All ideas are for [italic]research purposes only[/italic] – "
        "NOT investment advice."
    )
    for b in bullets:
        console.print(f"  • {b}")
    console.print()


def _render_merger_arb(result: DailyScanResult) -> None:
    console.print(Rule("[bold]1 · MERGER ARB OPPORTUNITIES[/bold]", style="cyan"))
    table = Table(box=box.SIMPLE_HEAD, show_lines=True, expand=True)
    table.add_column("Ticker", style="bold")
    table.add_column("Current $", justify="right")
    table.add_column("Offer $", justify="right")
    table.add_column("Spread %", justify="right")
    table.add_column("Deal Type")
    table.add_column("Close Est.")
    table.add_column("Type", justify="center")
    table.add_column("Key Risks", overflow="fold")

    for c in result.merger_arb_candidates:
        style = _arb_type_style(c.arb_type)
        spread_str = f"{c.spread_pct:+.2f}%"
        table.add_row(
            c.ticker,
            f"${c.current_price:.2f}",
            f"${c.offer_price:.2f}",
            Text(spread_str, style=style),
            c.deal_type,
            c.expected_close_date,
            Text(c.arb_type.value, style=style),
            " | ".join(c.risks[:2]),
        )
    console.print(table)

    # Narrative for most attractive spread
    best = [c for c in result.merger_arb_candidates if c.arb_type != ArbType.PASS]
    if best:
        top = best[0]
        console.print(
            f"[dim]Most attractive:[/dim] [bold]{top.ticker}[/bold] offers {top.spread_pct:+.1f}% "
            f"to close. {top.prediction_market_note}"
        )
    console.print()


def _render_options(result: DailyScanResult) -> None:
    console.print(Rule("[bold]2 · UNUSUAL OPTIONS & FLOW[/bold]", style="cyan"))
    table = Table(box=box.SIMPLE_HEAD, show_lines=True, expand=True)
    table.add_column("Ticker", style="bold")
    table.add_column("Direction", justify="center")
    table.add_column("Key Strikes")
    table.add_column("Expiry")
    table.add_column("Vol/Avg", justify="right")
    table.add_column("IV Δ", justify="right")
    table.add_column("Trade Type")

    for a in result.options_alerts:
        dir_style = _direction_style(a.direction)
        table.add_row(
            a.ticker,
            Text(a.direction.value, style=dir_style),
            " / ".join(a.key_strikes),
            a.expiry,
            f"{a.volume_vs_avg:.1f}×",
            f"{a.iv_change_pct:+.1f}%",
            a.trade_type,
        )
    console.print(table)

    console.print("[bold]Speculative ideas:[/bold]")
    for i, a in enumerate(result.options_alerts[:3], 1):
        console.print(
            f"  {i}. [bold]{a.ticker}[/bold] [{a.risk_label.value}] – {a.thesis}\n"
            f"     [dim]Invalidation:[/dim] {a.invalidation}"
        )
    console.print()


def _render_acquisition_bait(result: DailyScanResult) -> None:
    console.print(Rule("[bold]3 · ACQUISITION BAIT CANDIDATES[/bold]", style="cyan"))
    for c in result.acquisition_bait:
        header = (
            f"[bold]{c.ticker}[/bold]  [{c.asset_class}]  "
            f"Mkt Cap ${c.market_cap_m:.0f}M  "
            f"EV/EBITDA {_safe_ev(c.ev_ebitda)}  "
            f"FCF yield {c.fcf_yield_pct:.1f}%"
        )
        console.print(f"  {header}")
        for bullet in c.why_target[:3]:
            console.print(f"    • {bullet}")
        console.print(
            f"    [dim]Likely acquirers:[/dim] "
            f"{', '.join(c.likely_acquirers[:3])}"
        )
        if c.prior_rumors:
            console.print(f"    [dim]Prior rumors:[/dim] {c.prior_rumors}")
        console.print()


def _render_activists(result: DailyScanResult) -> None:
    console.print(Rule("[bold]4 · ACTIVIST / WHALE MOVES[/bold]", style="cyan"))
    for p in result.activist_positions:
        pct_str = (
            f"{p.pct_of_company:.1f}% of co."
            if p.pct_of_company is not None
            else "undisclosed %"
        )
        console.print(
            f"  • [bold]{p.fund_or_whale}[/bold] → "
            f"[bold]{p.ticker}[/bold]  "
            f"${p.position_size_m:.0f}M  {pct_str}  [{p.asset_class}]"
        )
        console.print(f"    [dim]Playbook:[/dim] {p.playbook_summary[:150]}…")
        if p.overlaps:
            console.print(
                f"    [dim]Overlaps:[/dim] "
                + ", ".join(f"[yellow]{o}[/yellow]" for o in p.overlaps)
            )
    console.print()


def _render_basket(basket: Basket) -> None:
    console.print(f"  [bold underline]{basket.name}[/bold underline]  "
                  f"(total allocation: {basket.total_weight:.0f}%)")
    table = Table(box=box.MINIMAL, show_lines=False, padding=(0, 1))
    table.add_column("Idea", style="bold")
    table.add_column("Asset Class")
    table.add_column("Weight", justify="right")
    table.add_column("Time Horizon")
    table.add_column("Risk", justify="center")
    table.add_column("Thesis (truncated)", overflow="fold")

    for idea in basket.ideas:
        table.add_row(
            idea.name,
            idea.asset_class,
            f"{idea.weight_pct:.0f}%",
            idea.time_horizon,
            idea.risk_label.value,
            idea.thesis[:90] + "…" if len(idea.thesis) > 90 else idea.thesis,
        )
    console.print(table)

    if basket.correlation_notes:
        for note in basket.correlation_notes:
            console.print(f"    [dim]Correlation:[/dim] {note}")
    if basket.shared_risks:
        for risk in basket.shared_risks:
            console.print(f"    [dim]Shared risk:[/dim] {risk}")
    console.print()


def _render_baskets(result: DailyScanResult) -> None:
    console.print(Rule("[bold]5 · DIVERSIFIED IDEA BASKETS[/bold]", style="cyan"))
    if result.conservative_basket:
        _render_basket(result.conservative_basket)
    if result.aggressive_basket:
        _render_basket(result.aggressive_basket)


def _render_risks() -> None:
    console.print(Rule("[bold]6 · RISK & CAVEATS[/bold]", style="red"))
    caveats = [
        "🚨  This is NOT investment advice. All ideas are for research and informational purposes only.",
        "💸  Event risk: deals can break, FDA panels can fail, courts can rule against you.",
        "🎲  Options positions carry the risk of total loss of premium paid.",
        "🔀  Data used here is from mock sources – in production, verify with live market data.",
        "📉  Slippage and liquidity: small-cap names and OTM options may have wide bid/ask spreads.",
        "🌐  Geopolitical and macro shocks can invalidate otherwise sound theses instantly.",
        "⚖️   Regulatory environment is in flux; merger conditions can change post-announcement.",
        "🔗  Prediction-market contracts are not regulated financial instruments in most jurisdictions.",
    ]
    for c in caveats:
        console.print(f"  {c}")
    console.print()


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------


def render_daily_scan(result: DailyScanResult, scan_date: str | None = None) -> None:
    """Print a full daily-scan report to the terminal."""
    if scan_date is None:
        scan_date = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    _render_header(scan_date)
    _render_tldr(result)
    _render_merger_arb(result)
    _render_options(result)
    _render_acquisition_bait(result)
    _render_activists(result)
    _render_baskets(result)
    _render_risks()
