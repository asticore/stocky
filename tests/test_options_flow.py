import pytest
from stocky.factors.options_flow import OptionsFlowFactor

def test_options_flow_metrics():
    of = OptionsFlowFactor()
    m = of.get_options_metrics("NVDA")
    assert "net_gex_millions" in m
    assert "put_call_volume_ratio" in m
    assert "gamma_regime" in m

def test_options_flow_score():
    of = OptionsFlowFactor()
    score = of.calculate("AAPL")
    assert -1.0 <= score <= 1.0
