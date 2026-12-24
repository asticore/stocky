import pytest
from stocky.factors.short_squeeze import ShortSqueezeFactor

def test_short_squeeze_high_target():
    sf = ShortSqueezeFactor()
    # UPST seeded with 31% short float, 7 days to cover, 42% CTB
    m = sf.get_squeeze_metrics("UPST")
    assert m["short_percent_of_float"] >= 20.0
    assert m["days_to_cover"] >= 4.0
    assert m["squeeze_score"] >= 65.0
    assert "SQUEEZE" in m["squeeze_risk"]

def test_short_squeeze_score():
    sf = ShortSqueezeFactor()
    score = sf.calculate("TSLA")
    assert -1.0 <= score <= 1.0
