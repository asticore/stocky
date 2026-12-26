import pytest
from stocky.risk.monte_carlo import MonteCarloStressTester

def test_monte_carlo_simulation():
    tester = MonteCarloStressTester(paths=1000, days=15)
    res = tester.run_simulation(current_equity=100000.0)

    assert res["current_equity"] == 100000.0
    assert res["var_95_pct"] > 0.0
    assert res["cvar_99_pct"] >= res["var_95_pct"] # Expected Shortfall >= VaR
    assert len(res["bands"]["p50"]) == 16
    assert len(res["historical_scenarios"]) == 4

def test_monte_carlo_zero_equity():
    tester = MonteCarloStressTester()
    res = tester.run_simulation(current_equity=0.0)
    assert res == {}
