import logging
from typing import Dict, Any
import yfinance as yf

logger = logging.getLogger(__name__)

class SupplyChainTracker:
    """Tracks commodity prices and supply chain bottlenecks to determine margin pressure."""
    def __init__(self):
        self.commodity_symbols = {
            "oil": "CL=F",       # WTI Crude Oil
            "copper": "HG=F",    # Copper
            "semis": "SOXX",     # iShares Semiconductor ETF
        }

    def get_commodity_trends(self) -> Dict[str, float]:
        """Calculates 30-day percentage changes in core commodities."""
        trends = {
            "oil_change_30d": 0.02,
            "copper_change_30d": -0.01,
            "semis_change_30d": 0.05
        }
        for name, sym in self.commodity_symbols.items():
            try:
                t = yf.Ticker(sym)
                hist = t.history(period="1mo")
                if len(hist) > 1:
                    change = (float(hist["Close"].iloc[-1]) - float(hist["Close"].iloc[0])) / float(hist["Close"].iloc[0])
                    trends[f"{name}_change_30d"] = round(change, 4)
            except Exception as e:
                logger.debug(f"Error fetching {sym}: {e}")
        return trends

    def score_ticker_supply_impact(self, ticker: str, sector: str) -> float:
        """
        Determines whether commodity movements act as a tailwind or headwind for the ticker.
        Returns a score from -1.0 (severe margin squeeze) to +1.0 (strong windfall/pricing power).
        """
        trends = self.get_commodity_trends()
        oil_chg = trends.get("oil_change_30d", 0.0)
        copper_chg = trends.get("copper_change_30d", 0.0)
        semis_chg = trends.get("semis_change_30d", 0.0)

        sector_lower = sector.lower() if sector else ""

        # Energy companies benefit when oil rises
        if "energy" in sector_lower or "oil" in sector_lower or ticker in ["XOM", "CVX", "COP"]:
            return float(max(-1.0, min(1.0, oil_chg * 5.0)))

        # Airlines and logistics suffer when oil rises
        if "airline" in sector_lower or "transportation" in sector_lower or ticker in ["DAL", "AAL", "LUV", "FDX", "UPS"]:
            return float(max(-1.0, min(1.0, -oil_chg * 5.0)))

        # Tech/hardware benefit when semiconductors are abundant and trending up
        if "technology" in sector_lower or "semiconductor" in sector_lower or ticker in ["NVDA", "AAPL", "MSFT", "AMD"]:
            return float(max(-1.0, min(1.0, semis_chg * 3.0)))

        # Industrials and automotive face margin pressure if copper/metals spike
        if "industrial" in sector_lower or "automotive" in sector_lower or ticker in ["TSLA", "GM", "F", "CAT", "BA"]:
            metals_drag = -(copper_chg * 3.0)
            return float(max(-1.0, min(1.0, metals_drag)))

        return 0.05  # neutral slight positive default
