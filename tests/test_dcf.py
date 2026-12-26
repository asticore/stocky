import pytest
from stocky.factors.valuation_factor import ValuationFactor

def test_dcf_calculation():
    vf = ValuationFactor()
    # Test positive DCF computation
    val = vf.calculate_dcf_value(fcf_per_share=5.0, growth_rate=0.10, wacc=0.09)
    assert val > 50.0

def test_dcf_zero_fcf():
    vf = ValuationFactor()
    val = vf.calculate_dcf_value(fcf_per_share=0.0)
    assert val == 0.0

def test_f_score_scoring():
    vf = ValuationFactor()
    fund = {
        "roe": 0.20,
        "fcf_yield": 0.05,
        "revenue_growth": 0.15,
        "debt_to_equity": 0.5,
        "current_ratio": 1.5,
        "gross_margin": 0.40,
        "pe_forward": 20,
        "pe_trailing": 25,
        "peg_ratio": 1.2
    }
    score = vf.calculate_f_score(fund)
    assert score >= 7
