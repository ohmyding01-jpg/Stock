# Stock Hunter 🔭

**Automated Event Hunter & Trading Research Assistant**

Continuously scans stocks, options, crypto, and prediction markets to surface
asymmetric trading opportunities.  **Never places trades.**  Generates
structured research output that you review and execute manually.

---

## Features

| Workflow | What it does |
|---|---|
| **1 · Merger Arb** | Scans announced cash mergers, LBOs, go-privates; classifies as *Pure arb*, *Speculative arb*, or *Pass* |
| **2 · Unusual Options & Flow** | Flags volume/OI ≥ 3× the 30-day average; cross-checks news for catalysts |
| **3 · Acquisition Bait** | Screens small/mid-cap stocks and crypto projects for takeover-target profiles |
| **4 · Activist / Whale Tracker** | Monitors 13F, SC 13D filings and on-chain whale accumulation |
| **5 · Diversified Baskets** | Assembles a Conservative and an Aggressive idea basket with allocation weights |

---

## Quick Start

```bash
pip install -e .
```

### Daily scan (all five workflows)
```bash
stock-hunter daily-scan
```

### Deep-dive into a single ticker
```bash
stock-hunter deep-dive ACME
```

### Build diversified idea baskets
```bash
stock-hunter build-basket
```

---

## Project Structure

```
src/stock_hunter/
├── models.py          # Domain dataclasses (MergerArbCandidate, OptionsFlowAlert, …)
├── data_sources.py    # Abstract interfaces + Mock implementations
├── scanner.py         # Orchestrates all five workflows
├── output.py          # Rich-based terminal formatter
├── main.py            # CLI entry point
└── workflows/
    ├── merger_arb.py        # Workflow 1
    ├── options_flow.py      # Workflow 2
    ├── acquisition_bait.py  # Workflow 3
    ├── activist_tracker.py  # Workflow 4
    └── portfolio.py         # Workflow 5
tests/
├── test_models.py
├── test_data_sources.py
├── test_workflows.py
└── test_scanner.py
```

---

## Plugging in Live Data

All workflows depend only on the abstract interfaces in `data_sources.py`.
To connect a real data provider, subclass the relevant ABC and pass it to `DataSources`:

```python
from stock_hunter.data_sources import StockDataSource, DataSources, build_mock_data_sources
from stock_hunter.scanner import Scanner

class MyLiveStockData(StockDataSource):
    def get_price(self, symbol): ...      # call your API here
    def get_fundamentals(self, symbol): ...
    def screen(self, **criteria): ...

ds = build_mock_data_sources()           # start from the mock bundle
ds.stocks = MyLiveStockData()            # swap only the stocks adapter
scanner = Scanner(ds)
result = scanner.daily_scan()
```

---

## Running Tests

```bash
pip install pytest
pytest
```

---

## Disclaimer

> ⚠️ **This tool is for research and informational purposes only. It is NOT
> investment advice. All ideas carry the risk of partial or total loss. Always
> do your own due diligence before making any investment decision.**
