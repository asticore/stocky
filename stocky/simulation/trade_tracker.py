from dataclasses import dataclass, asdict
from typing import Any, Dict, List


@dataclass
class TrackedPosition:
    exchange: str
    code: str
    name: str
    initial_investment: float
    current_value: float
    time_to_increase_days: int
    potential_increase_pct: float
    days_held: int
    recommended_funding: float


class TradeTracker:
    """Recommendation table + sell review (flat per-transaction fee aware)."""

    def __init__(self, fee_per_txn: float = 30.0):
        self.fee = fee_per_txn

    def table(self, positions: List[TrackedPosition]) -> List[Dict[str, Any]]:
        rows = []
        for p in positions:
            gain_pct = (p.current_value / p.initial_investment - 1.0) * 100.0 if p.initial_investment else 0.0
            net_after_exit = p.current_value - self.fee - p.initial_investment
            row = asdict(p)
            row.update({
                "current_gain_pct": round(gain_pct, 2),
                "days_over_recommended": max(0, p.days_held - p.time_to_increase_days),
                "net_profit_after_fees": round(net_after_exit - self.fee, 2),
            })
            rows.append(row)
        return rows

    def review(self, p: TrackedPosition, still_recommended: bool, prob_down: float = 0.0, overvalued: bool = False) -> Dict[str, Any]:
        """
        Sell rules: >=95% likelihood of going down, or overvalued even slightly -> SELL.
        Past recommended window with under half the promised gain and no longer recommended -> ISSUE (not paying out).
        """
        gain_pct = (p.current_value / p.initial_investment - 1.0) * 100.0 if p.initial_investment else 0.0
        over = p.days_held > p.time_to_increase_days
        if prob_down >= 0.95:
            action, why = "SELL", "Likelihood of decline >= 95%"
        elif overvalued:
            action, why = "SELL", "Overvalued vs peers"
        elif over and gain_pct < p.potential_increase_pct * 0.5 and not still_recommended:
            action, why = "ISSUE", "Past window, under half the promised gain, no longer recommended"
        elif over and still_recommended:
            action, why = "HOLD_REVIEW", "Past window but thesis still valid; reset target"
        else:
            action, why = "HOLD", "On track"
        return {"code": p.code, "action": action, "reason": why, "gain_pct": round(gain_pct, 2)}

    def issues_table(self, reviews: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return [r for r in reviews if r["action"] == "ISSUE"]
