from datetime import datetime, timedelta
from typing import Dict, List, Any
import math

class CapitalVelocityOptimizer:
    """
    Optimizes trade selection for maximum capital compounding velocity.
    Compares quick turnover (e.g. 10% in 1 day) vs larger delayed gains (e.g. 50% in 14 days),
    accounting for capital recycling, settlement delays, and when to sell.
    """
    @staticmethod
    def evaluate_payout_velocity(
        ticker: str,
        current_price: float,
        expected_gain_pct: float,
        expected_holding_days: int,
        win_confidence: float = 0.70,
        mode: str = "DAY_TRADE" # or "LONG_TERM"
    ) -> Dict[str, Any]:
        """
        Calculates daily compounding velocity and payout timing.
        """
        days = max(1, expected_holding_days)
        gain_fraction = max(0.001, expected_gain_pct / 100.0)

        # Compounding daily velocity: (1 + gain)^(1/days) - 1
        daily_velocity = math.pow(1.0 + gain_fraction, 1.0 / days) - 1.0
        
        # Risk-adjusted velocity factoring in confidence and days locked up
        risk_adjusted_velocity = daily_velocity * win_confidence

        target_exit_price = current_price * (1.0 + gain_fraction)
        trailing_stop_price = current_price * (1.0 - (gain_fraction * 0.4)) # 2.5:1 reward to risk

        today = datetime.now()
        target_sell_date = today + timedelta(days=days)

        # Compounding multiplier if capital is recycled 3 times across equivalent setups
        three_turn_compound = math.pow(1.0 + gain_fraction, 3) - 1.0

        return {
            "ticker": ticker,
            "mode": mode,
            "current_price": round(current_price, 2),
            "expected_gain_pct": round(expected_gain_pct, 1),
            "payout_window_days": days,
            "target_sell_date": target_sell_date.strftime("%Y-%m-%d"),
            "daily_velocity_pct": round(daily_velocity * 100.0, 2),
            "risk_adjusted_velocity": round(risk_adjusted_velocity * 100.0, 3),
            "suggested_exit_target": round(target_exit_price, 2),
            "suggested_stop_loss": round(trailing_stop_price, 2),
            "three_cycle_compound_gain": f"+{round(three_turn_compound * 100.0, 1)}%",
            "velocity_verdict": (
                "⚡ ULTRA-HIGH RECYCLE VELOCITY" if daily_velocity >= 0.05 else (
                    "🚀 HIGH COMPOUNDING VELOCITY" if daily_velocity >= 0.02 else "⏳ STEADY POSITION ACCRETION"
                )
            )
        }

    @staticmethod
    def rank_velocity_opportunities(opportunities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Ranks setups by highest daily compounding velocity."""
        return sorted(opportunities, key=lambda x: x["risk_adjusted_velocity"], reverse=True)
