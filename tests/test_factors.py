import pytest
from stocky.factors.politician_factor import PoliticianAlphaFactor
from stocky.factors.macro_factor import MacroRegimeFactor
from stocky.factors.sentiment_factor import SentimentFactor
from stocky.factors.supply_factor import SupplyFactor
from stocky.factors.seasonality_factor import SeasonalityFactor
from stocky.factors.composite_engine import CompositeFactorEngine
from stocky.core.models import FactorWeightsModel

def test_politician_factor_bounds():
    pf = PoliticianAlphaFactor()
    score = pf.calculate("NVDA", sector="Technology")
    assert -1.0 <= score <= 1.0

def test_macro_factor_bounds():
    mf = MacroRegimeFactor()
    score = mf.calculate("AAPL", sector="Technology")
    assert -1.0 <= score <= 1.0

def test_sentiment_factor_bounds():
    sf = SentimentFactor()
    score = sf.calculate("TSLA")
    assert -1.0 <= score <= 1.0

def test_supply_factor_bounds():
    sf = SupplyFactor()
    score = sf.calculate("XOM", sector="Energy")
    assert -1.0 <= score <= 1.0

def test_seasonality_factor_bounds():
    seas = SeasonalityFactor()
    score = seas.calculate("MSFT")
    assert -1.0 <= score <= 1.0

def test_composite_engine_evaluation():
    engine = CompositeFactorEngine()
    results = engine.evaluate_universe(["AAPL", "NVDA", "MSFT"])
    assert len(results) == 3
    for r in results:
        assert 0.0 <= r.composite_score <= 100.0
        assert r.signal is not None
