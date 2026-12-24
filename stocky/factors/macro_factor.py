import math
from typing import Optional
from stocky.factors.base import BaseFactor
from stocky.ingestion.macro_feed import MacroFeed

class MacroRegimeFactor(BaseFactor):
    """
    Evaluates current macroeconomic backdrop: US Dollar (DXY), Yield Curve, and Rate Sensitivity.
    """
    def __init__(self, feed: Optional[MacroFeed] = None):
        self.feed = feed or MacroFeed()

    @property
    def name(self) -> str:
        return "factor_macro"

    def calculate(self, ticker: str, sector: str = "Technology", foreign_rev_pct: float = 40.0, **kwargs) -> float:
        snapshot = self.feed.get_macro_snapshot()
        dxy_trend = snapshot.get("dxy_trend_30d", 0.0)
        yield_spread = snapshot.get("yield_curve_spread", 0.15)
        treasury_10y = snapshot.get("treasury_10y", 4.25)

        # 1. Currency Headwind: High foreign revenue + surging dollar = negative
        fx_drag = self.feed.calculate_currency_impact(foreign_rev_pct, dxy_trend)

        # 2. Rate drag for high-duration growth tech vs financial tailwind
        sector_lower = sector.lower() if sector else ""
        rate_impact = 0.0
        if "financial" in sector_lower or "bank" in sector_lower:
            # Banks benefit from higher yields and normal curve
            rate_impact = 0.25 if yield_spread > 0 else -0.15
        elif "technology" in sector_lower or "software" in sector_lower:
            # High-multiple tech penalized when 10Y yield surges (>4.5%)
            rate_impact = -0.2 if treasury_10y > 4.5 else 0.1
        elif "utility" in sector_lower or "real estate" in sector_lower:
            # Bond proxies hurt by high yields
            rate_impact = -0.3 if treasury_10y > 4.0 else 0.0

        composite_macro = (fx_drag * 0.5) + (rate_impact * 0.5)
        return float(round(math.tanh(composite_macro), 4))
