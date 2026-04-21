#!/usr/bin/env python3
"""
Adam's AI Portfolio Intelligence Tracker
DCA strategy: 20,000 HUF every 14 days starting April 7, 2026.
Run: python portfolio.py
"""

from datetime import date, timedelta
from typing import Dict, Optional, Tuple

try:
    import yfinance as yf
    HAS_YFINANCE = True
except ImportError:
    HAS_YFINANCE = False

# ─── CONFIGURATION ────────────────────────────────────────────────────────────

DCA_BUDGET_HUF = 20_000
DCA_CYCLE_DAYS = 14
DCA_START_DATE = date(2026, 4, 7)

# Last known portfolio value in HUF (update after each DCA)
PORTFOLIO_VALUE_HUF = 91_479

# Approximate exchange rates (USD/GBP → HUF) — update manually as needed
USD_TO_HUF = 360.0
GBP_TO_HUF = 455.0

# Holdings: yfinance ticker → metadata
# weight_pct reflects last known allocation; update shares when known
HOLDINGS: Dict[str, dict] = {
    "NVDA":   {"weight_pct": 20.77, "theme": "AI Semiconductor", "currency": "USD"},
    "AVGO":   {"weight_pct": 18.28, "theme": "AI Semiconductor", "currency": "USD"},
    "META":   {"weight_pct": 18.04, "theme": "AI Platform",      "currency": "USD"},
    "VUAA.L": {"weight_pct": 16.15, "theme": "Broad ETF",        "currency": "GBP"},
    "TSM":    {"weight_pct": 14.31, "theme": "AI Semiconductor",  "currency": "USD"},
    "LLY":    {"weight_pct": 12.44, "theme": "Pharma/GLP-1",     "currency": "USD"},
}

# Signals and DCA weights (update after each intelligence briefing)
# Overweight BUY, maintain HOLD, reduce/skip SELL
SIGNALS: Dict[str, dict] = {
    "META":   {"signal": "BUY",  "dca_weight": 20.0, "catalyst": "Earnings Apr 29"},
    "AVGO":   {"signal": "BUY",  "dca_weight": 17.5, "catalyst": "Earnings Jun 3"},
    "TSM":    {"signal": "BUY",  "dca_weight": 17.5, "catalyst": "Post-earnings dip"},
    "LLY":    {"signal": "BUY",  "dca_weight": 17.5, "catalyst": "Earnings Apr 30"},
    "NVDA":   {"signal": "BUY",  "dca_weight": 15.0, "catalyst": "Earnings ~May 2026"},
    "VUAA.L": {"signal": "HOLD", "dca_weight": 12.5, "catalyst": "S&P 500 macro"},
}

# Diversification watchlist (not yet held)
WATCHLIST = [
    {"ticker": "CEG",  "name": "Constellation Energy",     "theme": "Energy Infra",   "priority": "HIGH"},
    {"ticker": "PLTR", "name": "Palantir Technologies",    "theme": "Defense AI",     "priority": "MEDIUM"},
    {"ticker": "EMXC", "name": "iShares EM ex-China ETF", "theme": "EM Diversif.",   "priority": "LOW"},
]

# ─── DCA SCHEDULER ────────────────────────────────────────────────────────────

def get_dca_status(today: Optional[date] = None) -> Tuple[bool, date, int]:
    """Returns (is_dca_day, next_dca_date, days_until_next)."""
    if today is None:
        today = date.today()
    days_elapsed = (today - DCA_START_DATE).days
    position = days_elapsed % DCA_CYCLE_DAYS
    is_dca_day = position == 0
    days_until = (DCA_CYCLE_DAYS - position) % DCA_CYCLE_DAYS
    next_dca = today + timedelta(days=days_until if not is_dca_day else DCA_CYCLE_DAYS)
    return is_dca_day, next_dca, days_until

def allocate_dca(budget: int = DCA_BUDGET_HUF) -> Dict[str, int]:
    """Distribute budget across signals using largest-remainder method."""
    total_weight = sum(v["dca_weight"] for v in SIGNALS.values())
    raw = {t: (d["dca_weight"] / total_weight) * budget for t, d in SIGNALS.items()}
    floored = {t: int(v) for t, v in raw.items()}
    remainder_order = sorted(raw, key=lambda t: -(raw[t] - floored[t]))
    shortfall = budget - sum(floored.values())
    for i in range(shortfall):
        floored[remainder_order[i]] += 1
    return floored

# ─── MARKET DATA ──────────────────────────────────────────────────────────────

def fetch_prices() -> Dict[str, Optional[float]]:
    if not HAS_YFINANCE:
        return {t: None for t in HOLDINGS}
    tickers = list(HOLDINGS.keys())
    prices: Dict[str, Optional[float]] = {t: None for t in tickers}
    try:
        data = yf.download(tickers, period="2d", progress=False, auto_adjust=True)
        close = data.get("Close", data)
        for ticker in tickers:
            try:
                series = close[ticker].dropna()
                if not series.empty:
                    prices[ticker] = float(series.iloc[-1])
            except Exception:
                pass
    except Exception:
        pass
    return prices

def to_huf(price: Optional[float], currency: str) -> Optional[float]:
    if price is None:
        return None
    if currency == "USD":
        return price * USD_TO_HUF
    if currency == "GBP":
        return price * GBP_TO_HUF
    return price

# ─── DISPLAY HELPERS ──────────────────────────────────────────────────────────

WIDTH = 60

def line(char="─"):
    print(char * WIDTH)

def header(title: str):
    print(f"\n{title}")
    line()

# ─── REPORT SECTIONS ──────────────────────────────────────────────────────────

def print_banner():
    print()
    line("═")
    print("  AI PORTFOLIO INTELLIGENCE TRACKER")
    print(f"  {date.today().strftime('%A, %B %d, %Y')}  |  Adam × ApexWeb")
    line("═")

def print_portfolio(prices: Dict[str, Optional[float]]):
    header("📊  HOLDINGS")
    print(f"  {'TICKER':<9} {'WEIGHT':>7}  {'PRICE':>11}  THEME")
    line()
    for ticker, meta in HOLDINGS.items():
        display = ticker.replace(".L", "")
        price = prices.get(ticker)
        ccy = meta["currency"]
        price_str = f"{ccy} {price:>8.2f}" if price else "         —"
        print(f"  {display:<9} {meta['weight_pct']:>6.2f}%  {price_str}  {meta['theme']}")

    # Theme concentration
    themes: Dict[str, float] = {}
    for meta in HOLDINGS.values():
        themes[meta["theme"]] = themes.get(meta["theme"], 0.0) + meta["weight_pct"]
    print()
    print(f"  {'THEME':22} {'WEIGHT':>7}  BAR")
    line()
    for theme, pct in sorted(themes.items(), key=lambda x: -x[1]):
        bar = "█" * max(1, round(pct / 4))
        print(f"  {theme:<22} {pct:>6.1f}%  {bar}")

def print_signals_section():
    header("📡  BUY / HOLD / SELL SIGNALS")
    print(f"  {'TICKER':<9} {'SIGNAL':<6}  {'CATALYST'}")
    line()
    for ticker, data in SIGNALS.items():
        display = ticker.replace(".L", "")
        tag = "▲ BUY " if data["signal"] == "BUY" else "→ HOLD"
        print(f"  {display:<9} {tag}  {data['catalyst']}")

def print_dca_section():
    header("💰  DCA SCHEDULE")
    today = date.today()
    is_dca_day, next_dca, days_until = get_dca_status(today)

    if is_dca_day:
        print(f"  ✅ TODAY IS A DCA DAY — deploy {DCA_BUDGET_HUF:,} HUF\n")
        allocation = allocate_dca()
        print(f"  {'TICKER':<9} {'SIGNAL':<6}  {'HUF':>6}  CATALYST")
        line()
        for ticker, amount in allocation.items():
            display = ticker.replace(".L", "")
            signal = SIGNALS[ticker]["signal"]
            catalyst = SIGNALS[ticker]["catalyst"]
            print(f"  {display:<9} {signal:<6}  {amount:>6,}  {catalyst}")
        line()
        print(f"  {'TOTAL':<16}  {DCA_BUDGET_HUF:>6,} HUF")
        print(f"\n  Next DCA: {next_dca.strftime('%B %d, %Y')}")
    else:
        print(f"  ⏳ Not a DCA day.")
        print(f"     Next: {next_dca.strftime('%B %d, %Y')}  ({days_until} day(s) away)")

def print_watchlist_section():
    header("🔍  DIVERSIFICATION WATCHLIST")
    print(f"  {'TICKER':<6}  {'NAME':<30}  {'PRIORITY'}")
    line()
    for item in WATCHLIST:
        print(f"  {item['ticker']:<6}  {item['name']:<30}  {item['priority']}")

def print_footer():
    print()
    line("═")
    print(f"  Portfolio: ~{PORTFOLIO_VALUE_HUF:,} HUF  |  DCA: {DCA_BUDGET_HUF:,} HUF / {DCA_CYCLE_DAYS}d")
    print(f"  FX rates used: 1 USD = {USD_TO_HUF} HUF  |  1 GBP = {GBP_TO_HUF} HUF")
    if not HAS_YFINANCE:
        print("  ⚠  yfinance not installed — prices unavailable (pip install yfinance)")
    line("═")
    print()

# ─── MAIN ─────────────────────────────────────────────────────────────────────

def main():
    print_banner()
    prices = fetch_prices()
    print_portfolio(prices)
    print_signals_section()
    print_dca_section()
    print_watchlist_section()
    print_footer()

if __name__ == "__main__":
    main()
