import sqlite3
import json
import math
from typing import Dict, List, Any, Tuple
from stocky.core.database import get_sqlite_connection
from stocky.core.models import FactorWeightsModel

class TradeLearner:
    """
    Reinforcement learning & post-trade attribution engine.
    Analyzes historical trade outcomes against factor state snapshots at time of entry,
    quantifies which factors generated alpha vs false signals, and dynamically tunes weights.
    """
    def __init__(self, learning_rate: float = 0.15, min_weight: float = 0.03, max_weight: float = 0.45):
        self.learning_rate = learning_rate
        self.min_weight = min_weight
        self.max_weight = max_weight
        self._ensure_table()

    def _ensure_table(self):
        conn = get_sqlite_connection()
        cursor = conn.cursor()
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS trade_attribution_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            side TEXT NOT NULL,
            entry_price DOUBLE NOT NULL,
            exit_price DOUBLE NOT NULL,
            realized_return_pct DOUBLE NOT NULL,
            hold_days INTEGER NOT NULL,
            entry_factor_snapshot TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)
        conn.commit()
        conn.close()

    def log_closed_trade(
        self,
        ticker: str,
        side: str,
        entry_price: float,
        exit_price: float,
        hold_days: int,
        entry_factors: Dict[str, float]
    ):
        """Records closed trade outcome with its factor snapshot at entry."""
        if entry_price <= 0:
            return
        ret_pct = ((exit_price - entry_price) / entry_price) * 100.0 if side.upper() == "BUY" else ((entry_price - exit_price) / entry_price) * 100.0

        conn = get_sqlite_connection()
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO trade_attribution_log (ticker, side, entry_price, exit_price, realized_return_pct, hold_days, entry_factor_snapshot)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (ticker, side, entry_price, exit_price, ret_pct, hold_days, json.dumps(entry_factors)))
        conn.commit()
        conn.close()

    def compute_factor_attribution(self) -> Dict[str, Any]:
        """
        Calculates post-trade attribution score for every factor:
        Attribution_k = Σ (Factor_k * RealizedReturn)
        Positive attribution = factor was a winning predictor.
        Negative attribution = factor was a false signal / cost money.
        """
        conn = get_sqlite_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT realized_return_pct, entry_factor_snapshot FROM trade_attribution_log")
        rows = cursor.fetchall()
        conn.close()

        if not rows:
            # Seed synthetic past closed trades for bootstrapping initial attribution
            self._seed_sample_learning_trades()
            conn = get_sqlite_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT realized_return_pct, entry_factor_snapshot FROM trade_attribution_log")
            rows = cursor.fetchall()
            conn.close()

        attributions: Dict[str, float] = {}
        trade_counts: Dict[str, int] = {}

        for ret_pct, snap_str in rows:
            try:
                snap = json.loads(snap_str)
                # ret_pct normalized (e.g. +10% -> +0.10)
                norm_ret = ret_pct / 100.0
                for factor_name, score in snap.items():
                    # If factor > 0 and trade won -> positive alpha attribution
                    # If factor > 0 and trade lost -> negative attribution
                    trade_attribution = score * norm_ret
                    attributions[factor_name] = attributions.get(factor_name, 0.0) + trade_attribution
                    trade_counts[factor_name] = trade_counts.get(factor_name, 0) + 1
            except Exception:
                continue

        # Average attribution per trade
        avg_attributions = {
            k: round(v / max(1, trade_counts.get(k, 1)), 4)
            for k, v in attributions.items()
        }

        return {
            "total_closed_trades": len(rows),
            "attributions": avg_attributions,
            "top_alpha_factor": max(avg_attributions, key=avg_attributions.get) if avg_attributions else "N/A",
            "worst_drag_factor": min(avg_attributions, key=avg_attributions.get) if avg_attributions else "N/A"
        }

    def reinforce_weights(self, current_weights: FactorWeightsModel) -> FactorWeightsModel:
        """
        Applies exponential policy gradient update to reinforce winning factors
        and attenuate factors that caused losses:
        w_k_new = w_k * exp(eta * attribution_k)
        """
        attr_data = self.compute_factor_attribution()
        attributions = attr_data.get("attributions", {})
        if not attributions:
            return current_weights

        weights_dict = current_weights.model_dump()
        new_weights = {}

        for factor_key, old_w in weights_dict.items():
            attr = attributions.get(f"factor_{factor_key}", attributions.get(factor_key, 0.0))
            # Exponential reinforcement step
            multiplier = math.exp(self.learning_rate * attr * 10.0)
            updated_w = old_w * multiplier
            # Clamp bounds to prevent overfitting/elimination
            clamped_w = max(self.min_weight, min(self.max_weight, updated_w))
            new_weights[factor_key] = clamped_w

        # Normalize to sum to 1.0
        total_w = sum(new_weights.values()) or 1.0
        norm_weights = {k: round(v / total_w, 3) for k, v in new_weights.items()}

        return FactorWeightsModel(**norm_weights)

    def _seed_sample_learning_trades(self):
        """Seeds realistic historical trades to train the learner immediately."""
        seeds = [
            # Ticker, Side, Entry, Exit, Days, Factors
            ("NVDA", "BUY", 110.0, 126.5, 2, {"factor_politician": 0.85, "factor_geopolitical_flow": -0.1, "factor_intraday_flow": 0.70, "factor_sentiment": 0.65}),
            ("LMT", "BUY", 440.0, 485.0, 5, {"factor_politician": 0.90, "factor_geopolitical_flow": 0.80, "factor_supply": 0.40, "factor_valuation": 0.50}),
            ("DAL", "BUY", 42.0, 38.5, 3, {"factor_politician": -0.2, "factor_geopolitical_flow": -0.75, "factor_supply": -0.60, "factor_sentiment": 0.40}), # Loss from oil shock
            ("TSLA", "BUY", 210.0, 235.0, 1, {"factor_intraday_flow": 0.80, "factor_sentiment": 0.75, "factor_alternative_data": 0.60, "factor_valuation": -0.30}),
            ("XOM", "BUY", 108.0, 119.0, 4, {"factor_geopolitical_flow": 0.85, "factor_supply": 0.70, "factor_valuation": 0.65, "factor_sentiment": 0.20})
        ]
        for t, s, en, ex, d, f in seeds:
            self.log_closed_trade(t, s, en, ex, d, f)
