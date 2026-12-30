import math
from typing import Any, Dict


class GoalPlanner:
    """
    Reality-check calculator for growth targets (e.g. $1k -> $100k in 10 days) with flat per-transaction fees.
    Does not promise outcomes: it shows what the target demands and what flat fees do to a small account.
    """

    @staticmethod
    def required_daily_return_pct(start: float, target: float, days: int) -> float:
        return ((target / start) ** (1.0 / max(1, days)) - 1.0) * 100.0

    @staticmethod
    def round_trip_fee_pct(capital: float, fee_per_txn: float = 30.0) -> float:
        """Buy fee + sell fee as % of capital deployed in the trade."""
        return (2.0 * fee_per_txn / max(1.0, capital)) * 100.0

    @staticmethod
    def min_capital_for_fee_efficiency(fee_per_txn: float = 30.0, max_fee_pct: float = 0.5) -> float:
        """Smallest position where the round-trip fee stays under max_fee_pct."""
        return 2.0 * fee_per_txn / (max_fee_pct / 100.0)

    def assess(
        self, start: float, target: float, days: int, fee_per_txn: float = 30.0,
        realistic_daily_gross_pct: float = 1.0, daily_vol_pct: float = 2.0, round_trips_per_day: int = 1,
    ) -> Dict[str, Any]:
        need_pct = self.required_daily_return_pct(start, target, days)
        fee_pct = self.round_trip_fee_pct(start, fee_per_txn)

        equity = start
        for _ in range(days):
            equity = equity * (1.0 + realistic_daily_gross_pct / 100.0) - 2.0 * fee_per_txn * round_trips_per_day

        sigmas = need_pct / daily_vol_pct if daily_vol_pct else float("inf")
        if need_pct > 25:
            verdict = "NOT ACHIEVABLE AS A PLAN: requires an extreme daily return every day; expect large probability of losing most/all capital."
        elif need_pct > 5:
            verdict = "VERY AGGRESSIVE: far above sustainable returns."
        else:
            verdict = "PLAUSIBLE RANGE: still risky; validate with paper trading."

        return {
            "start": start,
            "target": target,
            "days": days,
            "required_daily_return_pct": round(need_pct, 2),
            "required_multiple": round(target / start, 2),
            "round_trip_fee_pct_of_capital": round(fee_pct, 2),
            "gross_needed_per_trade_pct": round(need_pct + fee_pct, 2),
            "daily_move_in_sigmas": round(sigmas, 1),
            "min_capital_for_0_5pct_fee_drag": round(self.min_capital_for_fee_efficiency(fee_per_txn), 2),
            "equity_at_realistic_return": round(equity, 2),
            "verdict": verdict,
        }
