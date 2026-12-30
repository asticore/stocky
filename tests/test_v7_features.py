import pandas as pd

from stocky.events.variables import (
    contract_odds, recurring_failure_words, score_variables, sector_effects, stabilisation_profile, ticker_effect,
)
from stocky.simulation.trade_tracker import aggregate_top_n


def test_lockdown_hurts_and_helps_by_category():
    assert sector_effects("lockdown")["Airlines"] < -0.5
    assert ticker_effect("E-commerce", "lockdown", 100)["effect"] > 0
    assert ticker_effect("Airlines", "lockdown", 50)["effect"] == -0.45
    assert ticker_effect("Mining", "lockdown")["effect"] == 0.0


def test_variable_scoring_direction_and_media_amplifier():
    bullish = {"stock_demand_vs_supply": 0.8, "announcement_demand": 0.9, "competitor_demand": 0.5}
    low = score_variables(bullish, media_size=0.0)
    high = score_variables(bullish, media_size=1.0)
    assert low["direction"] == "UP" and high["score"] > low["score"]
    assert score_variables({"issues_implication": -1.0, "supply_ability": -0.8})["direction"] == "DOWN"


def test_stabilisation_profile():
    base = [100.0 if i % 2 == 0 else 100.5 for i in range(20)]
    post = [110, 116, 118, 118.2, 118.4, 118.3, 118.5]
    res = stabilisation_profile(pd.Series(base + post), event_pos=20)
    assert res["days_to_stabilise"] == 3
    assert res["peak_move_pct"] > 17


def test_contract_odds():
    big = contract_odds(500, [300, 200])
    small = contract_odds(50, [500, 450])
    assert big > small
    assert contract_odds(500, [300, 200], incumbent=True) > big
    assert contract_odds(0, []) == 0.0


def test_recurring_failure_words():
    recs = [{"text": "Shocking merger rumour sends shares soaring", "correct": False},
            {"text": "Rumour of takeover shocking analysts", "correct": False},
            {"text": "Company reports steady quarterly earnings", "correct": True}]
    words = [w["word"] for w in recurring_failure_words(recs)]
    assert "rumour" in words and "shocking" in words
    assert "earnings" not in words


def test_aggregate_top_n_nets_out_fees():
    rows = [
        {"code": "A", "recommended_funding": 10000, "potential_increase_pct": 5, "time_to_increase_days": 5, "confidence": 0.8},
        {"code": "B", "recommended_funding": 1000, "potential_increase_pct": 5, "time_to_increase_days": 2, "confidence": 0.8},
        {"code": "C", "recommended_funding": 5000, "potential_increase_pct": 3, "time_to_increase_days": 4, "confidence": 0.5},
    ]
    agg = aggregate_top_n(rows, n=2)
    assert [p["code"] for p in agg["picks"]] == ["A", "C"]
    assert agg["fees"] == 120.0
    assert agg["expected_net"] == round(400 + 75 - 120, 2)
    # the $1,000 position loses money after the flat fee
    assert next(p for p in aggregate_top_n(rows, n=3)["picks"] if p["code"] == "B")["expected_net"] < 0
