"""Run a single-instrument, long-only backtest against daily OHLC bars."""

from quantlab_engine.data import Bar, load_bars

import argparse
import csv
import math
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import List, Optional, Sequence, Tuple


@dataclass(frozen=True)
class Config:
    cash: float = 100.0
    initial_units: int = 1
    drop: float = 0.02
    target: float = 0.10
    max_adds: int = 5
    fee_rate: float = 0.0


@dataclass(frozen=True)
class Trade:
    date: date
    side: str
    units: int
    price: float
    fee: float


@dataclass(frozen=True)
class Result:
    trades: List[Trade]
    equity: float
    cash: float
    open_units: int
    open_cost: float
    drawdown: float
    closed_baskets: int
    unaffordable_adds: int
    cap_blocked_adds: int


def run_backtest(bars: Sequence[Bar], config: Config, multiplier: int) -> Result:
    cash = equity = peak_equity = config.cash
    max_drawdown = 0.0
    units = adds = closed_baskets = unaffordable_adds = cap_blocked_adds = 0
    cost = last_buy = 0.0
    previous_close: Optional[float] = None
    trades: List[Trade] = []

    for bar in bars:
        buy_units = 0
        if not units:
            buy_units = config.initial_units
        elif previous_close is not None:
            add_price = last_buy * (1 - config.drop)
            if previous_close <= add_price and bar.open <= add_price:
                if adds < config.max_adds:
                    buy_units = config.initial_units * multiplier ** (adds + 1)
                else:
                    cap_blocked_adds += 1

        if buy_units:
            value = buy_units * bar.open
            fee = value * config.fee_rate
            if value + fee <= cash:
                adds += int(units > 0)
                cash -= value + fee
                cost += value + fee
                units += buy_units
                last_buy = bar.open
                trades.append(Trade(bar.date, "BUY", buy_units, bar.open, fee))
            elif units:
                unaffordable_adds += 1

        if units:
            target = cost * (1 + config.target) / (units * (1 - config.fee_rate))
            if bar.high >= target:
                price = max(bar.open, target)
                value = units * price
                fee = value * config.fee_rate
                cash += value - fee
                trades.append(Trade(bar.date, "SELL", units, price, fee))
                closed_baskets += 1
                units = adds = 0
                cost = last_buy = 0.0

        equity = cash + units * bar.close
        peak_equity = max(peak_equity, equity)
        max_drawdown = max(max_drawdown, 1 - equity / peak_equity)
        previous_close = bar.close

    return Result(
        trades, equity, cash, units, cost, max_drawdown, closed_baskets,
        unaffordable_adds, cap_blocked_adds,
    )


def print_result(name: str, result: Result, cash: float, show_trades: bool) -> None:
    print(f"\n{name}")
    print(f"  Ending equity         {result.equity:,.2f}")
    print(f"  Account return        {result.equity / cash - 1:+.2%}")
    print(f"  Max close drawdown    {result.drawdown:.2%}")
    print(f"  Cash remaining        {result.cash:,.2f}")
    print(f"  Closed baskets        {result.closed_baskets}")
    print(f"  Open units            {result.open_units}")
    print(f"  Open basket P&L       {result.equity - result.cash - result.open_cost:+,.2f}")
    print(f"  Adds blocked by cash  {result.unaffordable_adds}")
    print(f"  Adds blocked by cap   {result.cap_blocked_adds}")
    if show_trades:
        print("\n  Date        Side  Units       Price       Fee")
        for trade in result.trades:
            print(f"  {trade.date}  {trade.side:4}  {trade.units:5}  {trade.price:10.4f}  {trade.fee:8.4f}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=Path(__file__).with_name("sample_prices.csv"))
    parser.add_argument("--cash", type=float, default=100.0, help="starting cash")
    parser.add_argument("--initial-units", type=int, default=1, help="units in the first buy")
    parser.add_argument("--drop-pct", type=float, default=2.0, help="decline from the last fill")
    parser.add_argument("--target-pct", type=float, default=10.0, help="net basket profit target")
    parser.add_argument("--max-adds", type=int, default=5, help="maximum additions per basket")
    parser.add_argument("--fee-bps", type=float, default=0.0, help="fee in basis points per fill")
    parser.add_argument("--trades", action="store_true", help="print each fill")
    args = parser.parse_args()

    numeric_options: Tuple[float, ...] = (args.cash, args.drop_pct, args.target_pct, args.fee_bps)
    if not all(math.isfinite(value) for value in numeric_options):
        parser.error("all numeric options must be finite")
    if args.cash <= 0 or args.initial_units < 1 or args.max_adds < 0:
        parser.error("cash and initial units must be positive, and max adds cannot be negative")
    if not (0 < args.drop_pct < 100 and args.target_pct > 0 and 0 <= args.fee_bps < 10_000):
        parser.error("use a drop between 0 and 100%, a positive target, and fees below 10,000 bps")

    config = Config(
        cash=args.cash,
        initial_units=args.initial_units,
        drop=args.drop_pct / 100,
        target=args.target_pct / 100,
        max_adds=args.max_adds,
        fee_rate=args.fee_bps / 10_000,
    )
    try:
        bars = load_bars(args.csv)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    print(f"{args.csv.name} | {bars[0].date} to {bars[-1].date} | {len(bars)} bars")
    print_result("Equal-size averaging", run_backtest(bars, config, multiplier=1), config.cash, args.trades)
    print_result("Doubling", run_backtest(bars, config, multiplier=2), config.cash, args.trades)


if __name__ == "__main__":
    main()
