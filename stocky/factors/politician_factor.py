import math
from typing import List, Dict, Optional
from stocky.factors.base import BaseFactor
from stocky.ingestion.congress_tracker import CongressTracker
from stocky.core.models import PoliticianTrade

class PoliticianAlphaFactor(BaseFactor):
    """
    Quantifies US Congressional market trading activity.
    Combines net dollar volume, committee oversight jurisdiction, and filing lag decay.
    """
    def __init__(self, tracker: Optional[CongressTracker] = None):
        self.tracker = tracker or CongressTracker()

    @property
    def name(self) -> str:
        return "factor_politician"

    def calculate(self, ticker: str, sector: str = "Technology", **kwargs) -> float:
        trades = self.tracker.fetch_trades(ticker=ticker)
        if not trades:
            return 0.0

        net_weighted_score = 0.0

        for t in trades:
            # Side multiplier: Purchase = +1, Sale = -1, Exchange = 0
            side_multiplier = 1.0 if t.transaction_type.lower() == "purchase" else (-1.0 if "sale" in t.transaction_type.lower() else 0.0)
            
            # Committee jurisdiction boost (1.5x if committee oversees ticker's industry)
            is_aligned = self.tracker.check_committee_alignment(t.committee or "", sector)
            committee_boost = 1.5 if is_aligned else 1.0

            # Filing lag decay factor (0.95^days_lag)
            decay = math.pow(0.95, min(60, t.disclosure_lag_days))

            # Dollar volume weighting (log-scaled to prevent skew)
            volume_weight = math.log10(max(1000.0, t.estimated_amount))

            trade_score = side_multiplier * committee_boost * decay * volume_weight
            net_weighted_score += trade_score

        # Bound score smoothly to [-1.0, 1.0] using hyperbolic tangent
        raw_score = math.tanh(net_weighted_score / 20.0)
        return float(round(raw_score, 4))
