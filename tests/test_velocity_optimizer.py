import pytest
from stocky.factors.velocity_optimizer import CapitalVelocityOptimizer

def test_payout_velocity_fast_vs_slow():
    # 10% in 1 day
    fast_trade = CapitalVelocityOptimizer.evaluate_payout_velocity(
        ticker="NVDA", current_price=100.0, expected_gain_pct=10.0, expected_holding_days=1
    )
    # 50% in 14 days
    slow_trade = CapitalVelocityOptimizer.evaluate_payout_velocity(
        ticker="AAPL", current_price=100.0, expected_gain_pct=50.0, expected_holding_days=14
    )

    # 10% in 1 day has higher daily compounding velocity (~10%/day vs ~2.9%/day)
    assert fast_trade["daily_velocity_pct"] > slow_trade["daily_velocity_pct"]
    assert fast_trade["suggested_exit_target"] == 110.0
    assert fast_trade["suggested_stop_loss"] < 100.0
