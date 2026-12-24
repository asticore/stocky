import pytest
from stocky.factors.institutional_flow import InstitutionalFlowFactor

def test_institutional_dark_pool_score():
    inst = InstitutionalFlowFactor()
    # NVDA has high dark pool accumulation (+$420M)
    nvda_score = inst.calculate("NVDA")
    assert nvda_score > 0.0

    # TSLA has heavy net block distribution (-$150M) and high short volume
    tsla_score = inst.calculate("TSLA")
    assert tsla_score < nvda_score
