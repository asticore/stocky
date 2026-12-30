import sqlite3
from datetime import datetime, timedelta

import pandas as pd

from stocky.events.event_ledger import EventLedger, analyse_article, timing_action
from stocky.factors.peer_valuation import peer_relative_value
from stocky.ingestion.data_lifecycle import TokenBucket, diff_listings, downsample_to_extremes, split_for_archive
from stocky.simulation.goal_planner import GoalPlanner
from stocky.simulation.trade_tracker import TrackedPosition, TradeTracker


def make_ledger():
    return EventLedger(conn=sqlite3.connect(":memory:"))


def test_article_analyser_direction_and_drama():
    a = analyse_article("Company wins record contract, profit surge expected")
    assert a["est_direction"] == "UP"
    b = analyse_article("SHOCKING bombshell: fraud probe, CEO to resign in meltdown")
    assert b["est_direction"] == "DOWN"
    assert b["category"] == "legal_scandal"
    assert b["drama_score"] > a["drama_score"]


def test_author_credibility_drops_for_drama_authors():
    led = make_ledger()
    assert led.author_credibility("nobody") == 0.5
    for _ in range(8):
        led.record_author_article("drama_dave", 0.9)
    for _ in range(8):
        led.record_author_article("calm_cara", 0.0)
    assert led.author_credibility("drama_dave") < 0.2
    assert led.author_credibility("calm_cara") > 0.8


def test_event_study_backfill_and_predict():
    led = make_ledger()
    start = datetime(2025, 1, 6)
    closes = pd.Series([100, 101, 104, 108, 107, 106], index=[start + timedelta(days=i) for i in range(6)], dtype=float)
    eid = led.add_event("XYZ", "earnings", "UP", 40.0, 70.0, start, author="calm_cara")
    res = led.backfill_from_prices(eid, closes, horizon_days=5)
    assert res["real_direction"] == "UP"
    assert res["realised_pct"] == 8.0
    stats = led.category_stats()
    assert stats[0]["category"] == "earnings" and stats[0]["samples"] == 1
    pred = led.predict("earnings", severity_pct=80.0, author="calm_cara")
    assert pred["expected_move_pct"] == 16.0  # severity doubled -> move doubled
    assert led.predict("legal_scandal", 50.0)["samples"] == 0


def test_timing_action_95_rule():
    assert timing_action(0.1, 0.96) == "SELL_BEFORE_NEWS"
    assert timing_action(0.97, 0.01) == "BUY_BEFORE_NEWS"
    assert timing_action(0.8, 0.2) == "HOLD"


def test_goal_planner_flags_extreme_target_and_fee_drag():
    plan = GoalPlanner().assess(start=1000, target=100000, days=10)
    assert 58 < plan["required_daily_return_pct"] < 59
    assert plan["round_trip_fee_pct_of_capital"] == 6.0
    assert plan["min_capital_for_0_5pct_fee_drag"] == 12000.0
    assert "NOT ACHIEVABLE" in plan["verdict"]
    assert plan["equity_at_realistic_return"] < 1000  # $30/txn fees swamp a small account


def test_trade_tracker_sell_and_issue_rules():
    tr = TradeTracker(fee_per_txn=30.0)
    p = TrackedPosition("ASX", "CCL", "Coca-Cola Europacific", 1000, 1004, 5, 1.2, 9, 1000)
    assert tr.review(p, still_recommended=False)["action"] == "ISSUE"
    assert tr.review(p, still_recommended=True)["action"] == "HOLD_REVIEW"
    assert tr.review(p, still_recommended=True, prob_down=0.96)["action"] == "SELL"
    assert tr.review(p, still_recommended=True, overvalued=True)["action"] == "SELL"
    row = tr.table([p])[0]
    assert row["days_over_recommended"] == 4
    assert row["net_profit_after_fees"] == -56.0  # +4 gain, -60 round-trip fees


def test_peer_relative_value():
    cheap = peer_relative_value(10.0, [14, 15, 16])
    assert cheap["status"] == "UNDERVALUED" and cheap["undervalued_ratio"] > 0.4
    rich = peer_relative_value(20.0, [14, 15, 16])
    assert rich["status"] == "OVERVALUED"


def test_downsample_keeps_daily_high_low_and_archives():
    ts = pd.date_range("2024-01-02 09:30", periods=6, freq="h").tolist() + pd.date_range("2025-06-02 09:30", periods=3, freq="h").tolist()
    df = pd.DataFrame({"timestamp": ts, "price": [10, 12, 11, 9, 10, 13, 20, 21, 19]})
    compact = downsample_to_extremes(df.iloc[:6])
    assert sorted(compact["price"]) == [9, 13]
    recent, archive = split_for_archive(df, older_than_days=365, now=datetime(2025, 6, 3))
    assert len(recent) == 3 and len(archive) == 2


def test_listing_diff_and_token_bucket():
    new, gone = diff_listings({"A", "B"}, {"B", "C"})
    assert new == {"C"} and gone == {"A"}
    bucket = TokenBucket(rate_per_min=6000)
    assert bucket.acquire(5) == 0.0
