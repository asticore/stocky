import sqlite3
from datetime import datetime

import numpy as np
import pandas as pd

from stocky.events.event_ledger import EventLedger
from stocky.events.pipeline import EventPipeline, trendline
from stocky.events.variables import DEFAULT_WEIGHTS, learn_weights, report_proximity

IDX = pd.date_range("2025-01-01", periods=60, freq="D")
STARTS = (5, 15, 25, 35, 45)


def make_closes(sign=1.0):
    vals = np.full(60, 100.0)
    for s in STARTS:
        vals[s + 1:] *= 1.0 + sign * 0.06
    return pd.Series(vals, index=IDX)


def make_pipeline():
    return EventPipeline(ledger=EventLedger(conn=sqlite3.connect(":memory:")))


def ingest_five(pipe):
    out = None
    for s in STARTS:
        out = pipe.ingest_article(
            "XYZ", "Company wins record contract, profit surge expected", author="calm_cara",
            announced_at=IDX[s].to_pydatetime(), url=f"https://example.com/{s}",
            variables={"announcement_demand": 0.9, "fx_demand": -0.6},
        )
    return out


def test_full_flow_ingest_backfill_forecast_decide():
    pipe = make_pipeline()
    first = ingest_five(pipe)
    assert first["est_direction"] == "UP"

    closes = make_closes()
    assert pipe.backfill_all(lambda t: closes) == 5
    assert pipe.backfill_all(lambda t: closes) == 0  # nothing left unresolved

    cat = first["category"]
    f = pipe.forecast(cat, first["severity_pct"], "UP", "calm_cara")
    assert f["samples"] == 5 and f["expected_move_pct"] > 5.0
    assert f["trendline"][0]["cum_pct"] == 0.0 and f["trendline"][-1]["cum_pct"] == f["expected_move_pct"]

    # 95% rule is hard to hit with 5 samples and a mostly-calm author: default stays HOLD, looser threshold acts
    assert pipe.decide("XYZ", cat, first["severity_pct"], "UP", "calm_cara")["action"] == "HOLD"
    assert pipe.decide("XYZ", cat, first["severity_pct"], "UP", "calm_cara", threshold=0.7)["action"] == "BUY_BEFORE_NEWS"
    # an article estimated DOWN in the same category flips the sign of the expected move
    down = pipe.decide("XYZ", cat, first["severity_pct"], "DOWN", "calm_cara", threshold=0.7)
    assert down["expected_move_pct"] < 0


def test_learning_rewards_right_variable_and_penalises_wrong_one():
    pipe = make_pipeline()
    ingest_five(pipe)
    closes = make_closes()
    pipe.backfill_all(lambda t: closes)
    before = dict(pipe.weights)
    after = pipe.learn()
    assert after["announcement_demand"] > before["announcement_demand"]
    assert after["fx_demand"] < before["fx_demand"]
    assert abs(sum(after.values()) - 1.0) < 0.01


def test_benchmark_removes_market_wide_moves():
    led = EventLedger(conn=sqlite3.connect(":memory:"))
    eid = led.add_event("XYZ", "earnings", "UP", 40, 60, IDX[5].to_pydatetime())
    stock = make_closes()
    market = make_closes()  # market moved the exact same way
    res = led.backfill_from_prices(eid, stock, benchmark=market)
    assert res["realised_pct"] == 0.0


def test_rank_orders_by_move_times_confidence():
    d = [
        {"ticker": "A", "expected_move_pct": 2.0, "prob_up": 0.9, "prob_down": 0.1},
        {"ticker": "B", "expected_move_pct": 6.0, "prob_up": 0.8, "prob_down": 0.2},
        {"ticker": "C", "expected_move_pct": -9.0, "prob_up": 0.1, "prob_down": 0.9},
    ]
    assert [x["ticker"] for x in EventPipeline.rank(d)] == ["C", "B", "A"]


def test_report_proximity_and_standalone_learn():
    assert report_proximity(1)["in_window"] is True
    assert report_proximity(30)["uncertainty"] == 0.0
    assert report_proximity(None)["in_window"] is False
    w = learn_weights([({"a": 1.0, "b": 1.0}, 5.0)] * 3 + [({"a": -1.0, "b": 1.0}, -5.0)] * 3,
                      {"a": 0.3, "b": 0.3})
    assert w["a"] > w["b"]
    assert len(trendline(4.0, 48, days=5)) == 6
    assert "report_proximity" in DEFAULT_WEIGHTS
