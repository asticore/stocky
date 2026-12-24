import pytest
from stocky.learning.trade_learner import TradeLearner
from stocky.core.models import FactorWeightsModel

def test_trade_learner_attribution():
    learner = TradeLearner()
    # Log sample trades
    learner.log_closed_trade(
        ticker="TEST_WIN", side="BUY", entry_price=100.0, exit_price=110.0, hold_days=2,
        entry_factors={"factor_politician": 0.8, "factor_sentiment": -0.2}
    )
    learner.log_closed_trade(
        ticker="TEST_LOSS", side="BUY", entry_price=100.0, exit_price=90.0, hold_days=2,
        entry_factors={"factor_politician": -0.5, "factor_sentiment": 0.9}
    )

    attr = learner.compute_factor_attribution()
    assert attr["total_closed_trades"] >= 2
    assert "factor_politician" in attr["attributions"]
    # Politician was positive on win (+0.8 * 0.10) and negative on loss (-0.5 * -0.10) -> strongly positive attribution
    assert attr["attributions"]["factor_politician"] > 0

def test_reinforce_weights():
    learner = TradeLearner()
    current_weights = FactorWeightsModel()
    updated_weights = learner.reinforce_weights(current_weights)
    
    # Ensure weights are normalized and sum to 1.0 (approx)
    total_w = sum(updated_weights.model_dump().values())
    assert 0.98 <= total_w <= 1.02
