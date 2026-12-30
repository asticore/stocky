import sqlite3
from datetime import datetime, timedelta

from stocky.evaluation.forward_test import ForwardTester


def make(start_cash=1000.0):
    return ForwardTester(conn=sqlite3.connect(":memory:"), fee_per_txn=30.0, start_cash=start_cash)


def test_demo_investing_applies_fee_both_sides():
    ft = make()
    res = ft.open_prediction("AAA", "UP", 10.0, 0.7, 5, entry_price=10.0, stake=500)
    assert res["ok"] and res["shares"] == 47 and res["cost"] == 500.0
    assert ft.fund_summary()["cash"] == 500.0
    out = ft.settle(res["id"], exit_price=11.0)
    assert out["hit"] and out["net_pnl"] == -13.0  # +$47 gross, -$60 in fees: a right call that lost money
    assert ft.fund_summary()["cash"] == 987.0


def test_too_small_stake_rejected_and_down_calls_not_traded():
    ft = make()
    assert ft.open_prediction("AAA", "UP", 5, 0.6, 3, 10.0, stake=30)["ok"] is False
    d = ft.open_prediction("BBB", "DOWN", -5, 0.8, 3, 20.0, stake=500)
    assert d["ok"] and d["shares"] == 0 and ft.fund_summary()["cash"] == 1000.0
    s = ft.settle(d["id"], 18.0)
    assert s["hit"] and s["net_pnl"] == 0.0


def test_settle_due_only_settles_elapsed_and_never_guesses_prices():
    ft = make()
    now = datetime(2025, 3, 10)
    ft.open_prediction("OLD", "UP", 5, 0.6, 2, 10.0, 200, made_at=now - timedelta(days=5))
    ft.open_prediction("NEW", "UP", 5, 0.6, 5, 10.0, 200, made_at=now - timedelta(days=1))
    assert ft.settle_due(lambda t: 11.0, now) == 1
    ft2 = make()
    ft2.open_prediction("OLD", "UP", 5, 0.6, 2, 10.0, 200, made_at=now - timedelta(days=5))
    assert ft2.settle_due(lambda t: None, now) == 0  # no real price -> stays open


def test_report_needs_samples_then_grades_edge_and_calibration():
    ft = make(start_cash=10_000_000)
    assert ft.report()["verdict"].startswith("NOT ENOUGH DATA")
    for i in range(40):
        r = ft.open_prediction("X", "UP", 8.0, 0.7, 5, 100.0, stake=5000, benchmark_entry=100.0)
        ft.settle(r["id"], 110.0 if i < 28 else 95.0, benchmark_exit=101.0)
    rep = ft.report()
    assert rep["settled"] == 40 and rep["hit_rate"] == 0.7
    assert rep["net_pnl"] > 0 and rep["fees_paid"] == 2400.0
    bucket = next(c for c in rep["calibration"] if c["likelihood_bucket"] == "70%-90%")
    assert bucket["claimed"] == 0.7 and bucket["actual_hit_rate"] == 0.7
    assert rep["verdict"].startswith("EDGE SHOWN")
    assert len(ft.equity_curve()) == 40


def test_fee_eats_small_account_edge():
    ft = make(start_cash=100_000)
    for i in range(30):
        r = ft.open_prediction("Y", "UP", 1.0, 0.6, 2, 100.0, stake=1000)
        ft.settle(r["id"], 101.5 if i < 20 else 99.0)  # right 2/3 of the time, small moves
    rep = ft.report()
    assert rep["hit_rate"] > 0.6 and rep["net_pnl"] < 0
    assert rep["verdict"].startswith("RIGHT OFTEN BUT NO EDGE AFTER FEES")
