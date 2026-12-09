from datetime import date, timedelta
import json
import subprocess
import sys
import pytest
from quantlab_engine import Bar, load_bars
from quantlab_engine import Settings, simulate, rsi


def bars(prices):
    return [Bar(date(2024, 1, 1) + timedelta(days=i), p, p, p, p) for i, p in enumerate(prices)]


def test_next_open_and_mark_to_market():
    result = simulate(bars([10, 12, 9]), Settings())
    assert result['events'][0]['price'] == 12
    assert result['events'][0]['date'] == '2024-01-02'
    assert result['ending_equity'] == 997


def test_doubling_cash_and_unfinished_basket():
    result = simulate(bars([10, 10, 9, 9, 8, 8]), Settings(cash=50))
    assert [e['units'] for e in result['events'] if e['status'] == 'filled'] == [1, 2]
    assert result['events'][-1]['reason'] == 'insufficient_cash'
    assert result['ending_equity'] == 46


def test_target_is_observed_before_exit_and_can_gap():
    result = simulate(bars([10, 10, 12, 8]), Settings())
    assert result['events'][-1]['side'] == 'SELL'
    assert result['events'][-1]['price'] == 8
    assert result['ending_equity'] == 998


def test_costs_and_exposure():
    result = simulate(bars([10, 10]), Settings(fee_bps=100, slippage_bps=100))
    assert result['ending_equity'] == pytest.approx(999.799)
    result = simulate(bars([10, 10]), Settings(cash=10, max_exposure=.5))
    assert result['events'][0]['reason'] == 'exposure_limit'


@pytest.mark.parametrize('settings', [{'cash': -1}, {'cash': float('nan')}, {'max_adds': 1.5}, {'drop': 1}, {'rsi_period': 0}])
def test_invalid_settings(settings):
    with pytest.raises(ValueError):
        Settings(**settings)


def test_rsi_warmup_and_flat_market():
    assert rsi([10, 10], 2) is None
    assert rsi([10, 10, 10], 2) == 50
    assert rsi([10, 11, 12], 2) == 100
    assert simulate(bars([10, 11]), Settings(rsi_max=30))['events'] == []


def test_future_changes_preserve_past():
    first = simulate(bars([10, 9, 8, 7]), Settings())
    second = simulate(bars([10, 9, 8, 100]), Settings())
    assert first['equity_curve'][:3] == second['equity_curve'][:3]
    assert first['events'][:-1] == second['events'][:-1]


def test_csv_rejects_duplicate_dates(tmp_path):
    path = tmp_path / 'bad.csv'
    path.write_text('date,open,high,low,close\n2024-01-01,10,10,10,10\n2024-01-01,10,10,10,10\n')
    with pytest.raises(ValueError, match='unique'):
        load_bars(path)
