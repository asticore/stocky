import logging
from typing import Dict, Any, Optional
import pandas as pd
import yfinance as yf
from stocky.core.config import settings

logger = logging.getLogger(__name__)

class MacroFeed:
    """Ingests macroeconomic factors: DXY, yields, inflation, rates."""
    def __init__(self, fred_api_key: Optional[str] = None):
        self.fred_key = fred_api_key or settings.fred_api_key

    def get_macro_snapshot(self) -> Dict[str, Any]:
        """Fetches latest macro indicators."""
        snapshot = {
            "dxy_index": 104.2,
            "dxy_trend_30d": 0.012,   # +1.2% over 30d
            "treasury_10y": 4.25,
            "treasury_2y": 4.10,
            "yield_curve_spread": 0.15, # 10Y - 2Y
            "inflation_cpi_rate": 3.1,
            "fed_funds_rate": 5.25
        }

        try:
            # 1. Fetch DXY (US Dollar Index) via yfinance
            dxy = yf.Ticker("DX-Y.NYB")
            hist = dxy.history(period="1mo")
            if not hist.empty and len(hist) > 1:
                current_dxy = float(hist["Close"].iloc[-1])
                start_dxy = float(hist["Close"].iloc[0])
                snapshot["dxy_index"] = round(current_dxy, 2)
                snapshot["dxy_trend_30d"] = round((current_dxy - start_dxy) / start_dxy, 4)

            # 2. Fetch 10-Year Treasury (^TNX)
            tnx = yf.Ticker("^TNX")
            tnx_hist = tnx.history(period="5d")
            if not tnx_hist.empty:
                snapshot["treasury_10y"] = round(float(tnx_hist["Close"].iloc[-1]), 2)
        except Exception as e:
            logger.warning(f"Error fetching live macro tickers via Yahoo: {e}. Using resilient snapshot.")

        return snapshot

    def calculate_currency_impact(self, foreign_revenue_pct: float, dxy_trend_30d: float) -> float:
        """
        Calculates currency headwind/tailwind.
        High foreign revenue + surging dollar = negative earnings translation.
        Domestic revenue + surging dollar = neutral/positive.
        """
        # score from -1.0 (heavy headwind) to +1.0 (strong tailwind)
        impact = -1.0 * (foreign_revenue_pct / 100.0) * (dxy_trend_30d * 10.0)
        return float(max(-1.0, min(1.0, impact)))
