from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

import pandas as pd

from stocky.events.event_ledger import EventLedger, analyse_article, timing_action
from stocky.events.variables import DEFAULT_WEIGHTS, learn_weights, report_proximity, score_variables


def trendline(expected_pct: float, lag_hours: Optional[float], days: int = 10) -> List[Dict[str, float]]:
    """Cumulative expected % move per day, ramping to the full move at the learned average lag."""
    lag_days = max(1.0, (lag_hours or 24.0) / 24.0)
    return [{"day": d, "cum_pct": round(expected_pct * min(1.0, d / lag_days), 3)} for d in range(days + 1)]


class EventPipeline:
    """
    article -> analyse -> rate variables -> store -> backfill real outcome from prices -> learn weights
    -> forecast (expected %, lag, trendline) -> decision (95% pre-news rule) -> rank.
    """

    def __init__(self, ledger: Optional[EventLedger] = None, weights: Optional[Dict[str, float]] = None):
        self.ledger = ledger or EventLedger()
        w = dict(weights or DEFAULT_WEIGHTS)
        total = sum(w.values()) or 1.0
        self.weights = {k: v / total for k, v in w.items()}

    def ingest_article(self, ticker: str, title: str, body: str = "", author: Optional[str] = None,
                       url: Optional[str] = None, announced_at: Optional[datetime] = None,
                       variables: Optional[Dict[str, float]] = None, media_size: float = 0.0) -> Dict[str, Any]:
        announced_at = announced_at or datetime.utcnow()
        a = analyse_article(title, body)
        if author:
            self.ledger.record_author_article(author, a["drama_score"])
        cred = self.ledger.author_credibility(author)

        values = dict(variables or {})
        vs = score_variables(values, media_size, self.weights)
        direction = a["est_direction"] if a["est_direction"] != "FLAT" else {"UP": "UP", "DOWN": "DOWN"}.get(vs["direction"], "FLAT")
        likelihood_pct = round(100.0 * max(0.05, cred) * (0.5 + 0.5 * abs(vs["score"])), 1)

        stored = {**values, "media_size": media_size}
        eid = self.ledger.add_event(ticker, a["category"], direction, a["severity_pct"], likelihood_pct,
                                    announced_at, author=author, url=url, headline=title, variables=stored)
        return {"event_id": eid, **a, "est_direction": direction, "variable_score": vs,
                "credibility": cred, "likelihood_pct": likelihood_pct}

    def backfill_all(self, closes_for: Callable[[str], Optional[pd.Series]], horizon_days: int = 10,
                     benchmark: Optional[pd.Series] = None) -> int:
        """Run every unresolved past event against prices and record what really happened."""
        done = 0
        for ev in self.ledger.unresolved_events():
            closes = closes_for(ev["ticker"])
            if closes is None or len(closes) < 2:
                continue
            if self.ledger.backfill_from_prices(ev["id"], closes, horizon_days, benchmark):
                done += 1
        return done

    def learn(self, eta: float = 0.5) -> Dict[str, float]:
        """Adjust variable weights from resolved events."""
        samples = [(r["variables"], r["realised_pct"]) for r in self.ledger.resolved_with_variables()]
        self.weights = learn_weights(samples, self.weights, eta=eta)
        return self.weights

    def forecast(self, category: str, severity_pct: float, est_direction: str = "UP",
                 author: Optional[str] = None, days: int = 10) -> Dict[str, Any]:
        pred = self.ledger.predict(category, severity_pct, author, est_direction)
        pred["trendline"] = trendline(pred["expected_move_pct"], pred["expected_lag_hours"], days)
        return pred

    def decide(self, ticker: str, category: str, severity_pct: float, est_direction: str = "UP",
               author: Optional[str] = None, days_to_report: Optional[float] = None,
               threshold: float = 0.95) -> Dict[str, Any]:
        f = self.forecast(category, severity_pct, est_direction, author)
        p = f["likelihood"]
        prob_up, prob_down = (p, 1.0 - p) if est_direction == "UP" else (1.0 - p, p) if est_direction == "DOWN" else (0.5, 0.5)
        action = timing_action(prob_up, prob_down, threshold)
        rep = report_proximity(days_to_report)
        return {
            "ticker": ticker, "action": action, "prob_up": round(prob_up, 3), "prob_down": round(prob_down, 3),
            "expected_move_pct": f["expected_move_pct"], "expected_lag_hours": f["expected_lag_hours"],
            "samples": f["samples"], "trendline": f["trendline"],
            "act_before_report": action != "HOLD" and rep["in_window"] is False and days_to_report is not None,
            "report_window": rep,
        }

    @staticmethod
    def rank(decisions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Sort by absolute expected move x confidence in the called direction."""
        return sorted(decisions, key=lambda d: abs(d["expected_move_pct"]) * max(d["prob_up"], d["prob_down"]), reverse=True)
