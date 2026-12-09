"""Close-observed signals execute at the following open."""
from dataclasses import dataclass, asdict
from math import isfinite
from quantlab_engine.data import Bar


@dataclass(frozen=True)
class Settings:
    cash: float = 1000
    initial_units: int = 1
    multiplier: int = 2
    drop: float = 0.02
    target: float = 0.10
    max_adds: int = 5
    fee_bps: float = 0
    slippage_bps: float = 0
    max_exposure: float = 1
    rsi_period: int = 14
    rsi_max: float = 100

    def __post_init__(self):
        if not all(isfinite(value) for value in asdict(self).values()):
            raise ValueError("Settings must be finite")
        for name in ('initial_units', 'multiplier', 'max_adds', 'rsi_period'):
            if type(getattr(self, name)) is not int:
                raise ValueError(f"{name} must be an integer")
        if self.cash <= 0 or self.initial_units < 1 or self.multiplier < 1 or self.max_adds < 0:
            raise ValueError("Invalid cash or position sizing")
        if not 0 < self.drop < 1 or self.target <= 0 or not 0 < self.max_exposure <= 1:
            raise ValueError("Invalid strategy or exposure limits")
        if not 0 <= self.fee_bps < 10000 or not 0 <= self.slippage_bps < 10000:
            raise ValueError("Invalid execution costs")
        if self.rsi_period < 1 or not 0 <= self.rsi_max <= 100:
            raise ValueError("Invalid RSI settings")


def rsi(values, period):
    """Wilder RSI using only closes already observed."""
    if len(values) <= period:
        return None
    changes = [right - left for left, right in zip(values, values[1:])]
    gain = sum(max(change, 0) for change in changes[:period]) / period
    loss = sum(max(-change, 0) for change in changes[:period]) / period
    for change in changes[period:]:
        gain = (gain * (period - 1) + max(change, 0)) / period
        loss = (loss * (period - 1) + max(-change, 0)) / period
    if gain == loss == 0:
        return 50.0
    return 100.0 if loss == 0 else 100 - 100 / (1 + gain / loss)


def simulate(bars, settings):
    if not bars:
        raise ValueError("At least one bar is required")
    cash = peak = settings.cash
    units = adds = 0
    cost = last_fill = drawdown = 0.0
    pending = None
    events, curve, closes = [], [], []
    fee_rate = settings.fee_bps / 10000
    slip = settings.slippage_bps / 10000
    for bar in bars:
        if pending:
            side, quantity = pending
            price = bar.open * (1 + slip if side == 'BUY' else 1 - slip)
            value = quantity * price
            fee = value * fee_rate
            reason = None
            if side == 'BUY':
                equity = cash + units * bar.open
                if value + fee > cash:
                    reason = 'insufficient_cash'
                elif (units + quantity) * bar.open > settings.max_exposure * (equity - fee - quantity * (price - bar.open)):
                    reason = 'exposure_limit'
                else:
                    adds += int(units > 0)
                    units += quantity
                    cash -= value + fee
                    cost += value + fee
                    last_fill = price
            else:
                cash += value - fee
                units = adds = 0
                cost = last_fill = 0.0
            events.append(dict(date=str(bar.date), side=side, units=quantity, price=price,
                               fee=fee, status='rejected' if reason else 'filled', reason=reason))
        equity = cash + units * bar.close
        peak = max(peak, equity)
        drawdown = max(drawdown, 1 - equity / peak)
        curve.append(dict(date=str(bar.date), equity=equity, cash=cash, units=units))
        closes.append(bar.close)
        indicator = rsi(closes, settings.rsi_period) if settings.rsi_max < 100 else 0
        allowed = indicator is not None and indicator <= settings.rsi_max
        pending = None
        if units and units * bar.close * (1 - fee_rate) >= cost * (1 + settings.target):
            pending = ('SELL', units)
        elif allowed and not units:
            pending = ('BUY', settings.initial_units)
        elif allowed and adds < settings.max_adds and bar.close <= last_fill * (1 - settings.drop):
            pending = ('BUY', settings.initial_units * settings.multiplier ** (adds + 1))
    return dict(events=events, equity_curve=curve, ending_equity=equity,
                account_return=equity / settings.cash - 1, max_drawdown=drawdown,
                open_units=units, open_cost=cost, pending_order=pending)
