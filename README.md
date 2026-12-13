# Quantlab Engine

Independent Python package for daily, single-instrument, long-only backtests. It owns input validation, strategy rules, RSI, sizing, costs, execution, and accounting. The backend consumes this package and persists its results.

## Development

```sh
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/pip install -e '.[dev]'
.venv/bin/python -m pytest
```

GitHub Actions runs the engine suite on pull requests and pushes to main.
The Engine tests check is required before merging into main.

## Public API

```python
from quantlab_engine import Settings, load_bars, simulate
from pathlib import Path

bars = load_bars(Path('sample_prices.csv'))
result = simulate(bars, Settings(cash=1000, multiplier=2))
```

`quantlab_engine.research.create_run(data, settings, source_name)` accepts CSV bytes and returns a manifest and results. The manifest records the input hash, engine package version, and engine checkout revision when available. Installed wheels have a package version and an unavailable Git revision. HTTP, provider credentials, and disk persistence belong to quantlab-backend.

The settings use fractions for drop, target, and maximum exposure, basis points for costs, and units for order quantities. Signals observe each completed close and market orders execute at the next open. The target triggers an exit order and does not guarantee its realized return. Fills include configured adverse slippage and fees. Remaining positions are marked at the final close. An RSI upper bound below 100 filters entries and adds after warm-up.

The bundled prices are synthetic. Intraday replay, short selling, multiple instruments, corporate actions, live data, and paper trading remain future work. `quantlab-legacy` retains the original target-fill simulator for historical comparisons.

## Ownership

Use the Quant Dev skill. Changes to public settings or result schemas need coordinated backend tests and a Web Dev integration handoff. This repository was extracted from the original workspace at commit 543b93b.
