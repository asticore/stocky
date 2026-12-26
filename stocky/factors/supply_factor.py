from typing import Optional
from stocky.factors.base import BaseFactor
from stocky.ingestion.supply_chain import SupplyChainTracker

class SupplyFactor(BaseFactor):
    """
    Evaluates upstream commodity supply chain and shortage pressures on corporate margins.
    """
    def __init__(self, tracker: Optional[SupplyChainTracker] = None):
        self.tracker = tracker or SupplyChainTracker()

    @property
    def name(self) -> str:
        return "factor_supply"

    def calculate(self, ticker: str, sector: str = "Technology", **kwargs) -> float:
        score = self.tracker.score_ticker_supply_impact(ticker, sector)
        return float(round(score, 4))
