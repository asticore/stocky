from typing import Dict, Any, Optional
import math
from stocky.factors.base import BaseFactor

class AlternativeDataFactor(BaseFactor):
    """
    Ingests alternative datasets:
    1. Satellite imagery proxies (retail parking lot fill rate % vs 3yr baseline).
    2. Consumer credit card spend velocity (debit/credit transaction volume).
    3. Store expansion & physical footprint growth rate.
    4. Extreme weather & natural disaster shocks (hurricanes, freezes).
    5. Social media (X / Twitter) viral sentiment acceleration.
    """
    def __init__(self):
        # Simulated alternative data feeds calibrated to realistic industry indices
        self.alt_benchmarks = {
            "WMT": {"parking_lot_fill": 1.12, "card_spend_growth": 0.065, "new_store_openings": 45, "disaster_drag": 0.0, "x_viral_score": 0.2},
            "COST": {"parking_lot_fill": 1.18, "card_spend_growth": 0.082, "new_store_openings": 28, "disaster_drag": 0.0, "x_viral_score": 0.35},
            "TGT": {"parking_lot_fill": 0.94, "card_spend_growth": -0.015, "new_store_openings": 12, "disaster_drag": -0.05, "x_viral_score": -0.1},
            "AMZN": {"parking_lot_fill": 1.05, "card_spend_growth": 0.110, "new_store_openings": 80, "disaster_drag": -0.02, "x_viral_score": 0.40},
            "TSLA": {"parking_lot_fill": 1.02, "card_spend_growth": 0.035, "new_store_openings": 60, "disaster_drag": 0.0, "x_viral_score": 0.65},
            "XOM": {"parking_lot_fill": 1.00, "card_spend_growth": 0.040, "new_store_openings": 5, "disaster_drag": -0.15, "x_viral_score": 0.1}, # Gulf hurricane risk
            "CVX": {"parking_lot_fill": 1.00, "card_spend_growth": 0.038, "new_store_openings": 4, "disaster_drag": -0.12, "x_viral_score": 0.05},
        }

    @property
    def name(self) -> str:
        return "factor_alternative_data"

    def get_ticker_metrics(self, ticker: str) -> Dict[str, Any]:
        """Returns raw alternative metrics for inspection."""
        default = {
            "parking_lot_fill": 1.02,
            "card_spend_growth": 0.045,
            "new_store_openings": 10,
            "disaster_drag": 0.0,
            "x_viral_score": 0.15
        }
        return self.alt_benchmarks.get(ticker, default)

    def calculate(self, ticker: str, **kwargs) -> float:
        m = self.get_ticker_metrics(ticker)
        
        # 1. Satellite parking lot excess: 1.10 = +10% above normal -> score boost
        sat_score = (m["parking_lot_fill"] - 1.0) * 4.0 # e.g. 0.12 * 4 = +0.48

        # 2. Card spend acceleration: > 5% annual run-rate = strong demand
        spend_score = (m["card_spend_growth"] - 0.03) * 10.0 # e.g. (0.065 - 0.03) * 10 = +0.35

        # 3. Store expansion score
        expansion_score = math.log10(max(1, m["new_store_openings"])) * 0.15

        # 4. Disaster / weather drag
        weather_score = m["disaster_drag"] # -0.15 to 0.0

        # 5. X / Twitter viral score
        viral_score = m["x_viral_score"] * 0.3

        composite = (sat_score * 0.3) + (spend_score * 0.3) + (expansion_score * 0.15) + (weather_score * 0.15) + (viral_score * 0.1)
        return float(round(math.tanh(composite), 4))
