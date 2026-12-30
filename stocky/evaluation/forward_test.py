"""Forward-test harness: log predictions, invest demo money, settle against real prices, grade the methodology."""
import sqlite3
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional

from stocky.core.database import get_sqlite_connection


class ForwardTester:
    """
    Every prediction is recorded BEFORE the outcome is known. UP calls are 'invested' with demo money
    (flat per-transaction fee applied on both sides). DOWN calls are tracked for hit rate only (no short selling).
    Settlement compares against the real price after the horizon. Results are graded on hit rate, calibration
    (does 70% likelihood actually win ~70% of the time?), Brier score, net P&L after fees, and vs a benchmark.
    """
    MIN_SAMPLES = 30

    def __init__(self, conn: Optional[sqlite3.Connection] = None, fee_per_txn: float = 30.0, start_cash: float = 1000.0):
        self.conn = conn or get_sqlite_connection()
        self.conn.row_factory = sqlite3.Row
        self.fee = fee_per_txn
        self.start_cash = start_cash
        self._init()

    def _init(self):
        cur = self.conn.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS fund_account (id INTEGER PRIMARY KEY CHECK (id = 1), cash REAL NOT NULL, start_cash REAL NOT NULL)")
        cur.execute("""
        CREATE TABLE IF NOT EXISTS fund_predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            direction TEXT NOT NULL,
            expected_move_pct REAL NOT NULL,
            likelihood REAL NOT NULL,
            horizon_days INTEGER NOT NULL,
            made_at TEXT NOT NULL,
            entry_price REAL NOT NULL,
            shares INTEGER NOT NULL DEFAULT 0,
            cost REAL NOT NULL DEFAULT 0,
            benchmark_entry REAL,
            status TEXT NOT NULL DEFAULT 'OPEN',
            exit_price REAL,
            settled_at TEXT,
            actual_move_pct REAL,
            hit INTEGER,
            gross_pnl REAL,
            fees REAL,
            net_pnl REAL,
            benchmark_move_pct REAL
        )""")
        if not cur.execute("SELECT 1 FROM fund_account WHERE id = 1").fetchone():
            cur.execute("INSERT INTO fund_account (id, cash, start_cash) VALUES (1, ?, ?)", (self.start_cash, self.start_cash))
        self.conn.commit()

    def _cash(self) -> float:
        return float(self.conn.execute("SELECT cash FROM fund_account WHERE id = 1").fetchone()["cash"])

    def _set_cash(self, value: float):
        self.conn.execute("UPDATE fund_account SET cash = ? WHERE id = 1", (value,))

    # ---------- open / settle ----------
    def open_prediction(self, ticker: str, direction: str, expected_move_pct: float, likelihood: float,
                        horizon_days: int, entry_price: float, stake: float, made_at: Optional[datetime] = None,
                        benchmark_entry: Optional[float] = None) -> Dict[str, Any]:
        made_at = made_at or datetime.utcnow()
        direction = direction.upper()
        shares, cost = 0, 0.0
        if direction == "UP":
            spend = min(stake, self._cash())
            shares = int((spend - self.fee) // entry_price) if entry_price > 0 else 0
            if shares < 1:
                return {"ok": False, "reason": f"Stake ${spend:,.2f} too small after the ${self.fee:,.0f} fee"}
            cost = shares * entry_price + self.fee
            self._set_cash(self._cash() - cost)
        cur = self.conn.execute(
            """INSERT INTO fund_predictions (ticker, direction, expected_move_pct, likelihood, horizon_days, made_at,
               entry_price, shares, cost, benchmark_entry) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (ticker, direction, expected_move_pct, likelihood, horizon_days, made_at.isoformat(), entry_price,
             shares, cost, benchmark_entry))
        self.conn.commit()
        return {"ok": True, "id": int(cur.lastrowid), "shares": shares, "cost": round(cost, 2)}

    def settle(self, prediction_id: int, exit_price: float, settled_at: Optional[datetime] = None,
               benchmark_exit: Optional[float] = None) -> Optional[Dict[str, Any]]:
        r = self.conn.execute("SELECT * FROM fund_predictions WHERE id = ? AND status = 'OPEN'", (prediction_id,)).fetchone()
        if not r or exit_price <= 0:
            return None
        settled_at = settled_at or datetime.utcnow()
        actual = (exit_price / r["entry_price"] - 1.0) * 100.0
        up = r["direction"] == "UP"
        hit = 1 if (up and actual > 0) or (not up and actual < 0) else 0
        if up:
            gross = r["shares"] * (exit_price - r["entry_price"])
            fees = 2.0 * self.fee
            self._set_cash(self._cash() + r["shares"] * exit_price - self.fee)
        else:
            gross, fees = 0.0, 0.0
        net = gross - fees if up else 0.0
        bench = None
        if r["benchmark_entry"] and benchmark_exit:
            bench = (benchmark_exit / r["benchmark_entry"] - 1.0) * 100.0
        self.conn.execute(
            """UPDATE fund_predictions SET status='SETTLED', exit_price=?, settled_at=?, actual_move_pct=?, hit=?,
               gross_pnl=?, fees=?, net_pnl=?, benchmark_move_pct=? WHERE id=?""",
            (exit_price, settled_at.isoformat(), round(actual, 3), hit, round(gross, 2), round(fees, 2),
             round(net, 2), bench, prediction_id))
        self.conn.commit()
        return {"id": prediction_id, "actual_move_pct": round(actual, 3), "hit": bool(hit), "net_pnl": round(net, 2)}

    def settle_due(self, price_for: Callable[[str], Optional[float]], now: Optional[datetime] = None) -> int:
        """Settle every open prediction whose horizon has elapsed. Skips (does not guess) if no real price is available."""
        now = now or datetime.utcnow()
        done = 0
        for r in self.conn.execute("SELECT id, ticker, made_at, horizon_days FROM fund_predictions WHERE status='OPEN'").fetchall():
            if datetime.fromisoformat(r["made_at"]) + timedelta(days=r["horizon_days"]) > now:
                continue
            price = price_for(r["ticker"])
            if price and self.settle(r["id"], price, now):
                done += 1
        return done

    # ---------- views ----------
    def open_positions(self) -> List[Dict[str, Any]]:
        return [dict(r) for r in self.conn.execute(
            "SELECT id, ticker, direction, expected_move_pct, likelihood, horizon_days, made_at, entry_price, shares, cost "
            "FROM fund_predictions WHERE status='OPEN' ORDER BY id DESC").fetchall()]

    def settled_predictions(self) -> List[Dict[str, Any]]:
        return [dict(r) for r in self.conn.execute(
            "SELECT id, ticker, direction, expected_move_pct, likelihood, entry_price, exit_price, actual_move_pct, hit, "
            "gross_pnl, fees, net_pnl, settled_at FROM fund_predictions WHERE status='SETTLED' ORDER BY settled_at").fetchall()]

    def fund_summary(self) -> Dict[str, Any]:
        acct = self.conn.execute("SELECT cash, start_cash FROM fund_account WHERE id = 1").fetchone()
        open_rows = self.open_positions()
        invested = sum(p["shares"] * p["entry_price"] for p in open_rows)
        equity = acct["cash"] + invested  # open positions valued at cost, not market
        realised = float(self.conn.execute("SELECT COALESCE(SUM(net_pnl),0) FROM fund_predictions WHERE status='SETTLED'").fetchone()[0])
        return {
            "start_cash": round(acct["start_cash"], 2), "cash": round(acct["cash"], 2),
            "invested_at_cost": round(invested, 2), "equity_at_cost": round(equity, 2),
            "open_count": len(open_rows), "settled_count": len(self.settled_predictions()),
            "realised_net_pnl": round(realised, 2),
            "return_pct": round((equity / acct["start_cash"] - 1.0) * 100.0, 2),
        }

    def equity_curve(self) -> List[Dict[str, Any]]:
        total, out = 0.0, []
        for s in self.settled_predictions():
            total += s["net_pnl"] or 0.0
            out.append({"settled_at": s["settled_at"], "cumulative_net_pnl": round(total, 2)})
        return out

    def report(self) -> Dict[str, Any]:
        rows = self.conn.execute("SELECT * FROM fund_predictions WHERE status='SETTLED'").fetchall()
        n = len(rows)
        if n == 0:
            return {"settled": 0, "verdict": f"NOT ENOUGH DATA: 0/{self.MIN_SAMPLES} settled predictions."}

        hit_rate = sum(r["hit"] for r in rows) / n
        brier = sum((r["likelihood"] - r["hit"]) ** 2 for r in rows) / n
        bins = [(0.0, 0.5), (0.5, 0.7), (0.7, 0.9), (0.9, 1.01)]
        calibration = []
        for lo, hi in bins:
            b = [r for r in rows if lo <= r["likelihood"] < hi]
            if b:
                calibration.append({"likelihood_bucket": f"{lo:.0%}-{min(hi, 1.0):.0%}", "predictions": len(b),
                                    "claimed": round(sum(r["likelihood"] for r in b) / len(b), 3),
                                    "actual_hit_rate": round(sum(r["hit"] for r in b) / len(b), 3)})
        traded = [r for r in rows if r["direction"] == "UP"]
        gross = sum(r["gross_pnl"] or 0 for r in traded)
        fees = sum(r["fees"] or 0 for r in traded)
        net = gross - fees
        directional = [r["actual_move_pct"] * (1 if r["direction"] == "UP" else -1) for r in rows]
        with_bench = [r for r in traded if r["benchmark_move_pct"] is not None]
        excess = None
        if with_bench:
            excess = round(sum(r["actual_move_pct"] - r["benchmark_move_pct"] for r in with_bench) / len(with_bench), 3)

        if n < self.MIN_SAMPLES:
            verdict = f"NOT ENOUGH DATA: {n}/{self.MIN_SAMPLES} settled predictions. Do not trust these results yet."
        elif hit_rate > 0.5 and net <= 0:
            verdict = "RIGHT OFTEN BUT NO EDGE AFTER FEES: fees consume the profit."
        elif hit_rate <= 0.5 or net <= 0:
            verdict = "NO EDGE SHOWN: do not use real money."
        elif excess is not None and excess <= 0:
            verdict = "PROFITABLE BUT NOT BEATING THE BENCHMARK: buy-and-hold did as well or better."
        else:
            verdict = "EDGE SHOWN IN DEMO: still paper money and a small sample; keep forward-testing."

        return {
            "settled": n, "hit_rate": round(hit_rate, 3), "brier_score": round(brier, 4),
            "avg_expected_move_pct": round(sum(abs(r["expected_move_pct"]) for r in rows) / n, 3),
            "avg_actual_move_in_called_direction_pct": round(sum(directional) / n, 3),
            "gross_pnl": round(gross, 2), "fees_paid": round(fees, 2), "net_pnl": round(net, 2),
            "avg_excess_vs_benchmark_pct": excess, "calibration": calibration, "verdict": verdict,
        }
