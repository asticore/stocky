import logging
from typing import Dict, Any, Optional
import yfinance as yf

logger = logging.getLogger(__name__)

class FundamentalFeed:
    """Extracts balance sheet, income statement, and valuation metrics for DCF & F-Score."""
    def get_fundamental_snapshot(self, ticker: str) -> Dict[str, Any]:
        """Gathers fundamental data for valuation and quality scoring."""
        defaults = {
            "ticker": ticker,
            "pe_forward": 22.0,
            "pe_trailing": 25.0,
            "peg_ratio": 1.5,
            "ev_ebitda": 16.0,
            "fcf_yield": 0.045,
            "roe": 0.18,
            "debt_to_equity": 0.85,
            "current_ratio": 1.4,
            "gross_margin": 0.45,
            "fcf_per_share": 5.0,
            "revenue_growth": 0.12,
            "sector": "Technology"
        }

        try:
            t = yf.Ticker(ticker)
            info = t.info or {}
            
            defaults["pe_forward"] = float(info.get("forwardPE") or defaults["pe_forward"])
            defaults["pe_trailing"] = float(info.get("trailingPE") or defaults["pe_trailing"])
            defaults["peg_ratio"] = float(info.get("pegRatio") or defaults["peg_ratio"])
            defaults["ev_ebitda"] = float(info.get("enterpriseToEbitda") or defaults["ev_ebitda"])
            defaults["roe"] = float(info.get("returnOnEquity") or defaults["roe"])
            defaults["debt_to_equity"] = float(info.get("debtToEquity") or 85.0) / 100.0
            defaults["current_ratio"] = float(info.get("currentRatio") or defaults["current_ratio"])
            defaults["gross_margin"] = float(info.get("grossMargins") or defaults["gross_margin"])
            defaults["sector"] = info.get("sector") or defaults["sector"]

            # Free Cash Flow estimate
            fcf = info.get("freeCashflow")
            shares = info.get("sharesOutstanding")
            if fcf and shares and shares > 0:
                defaults["fcf_per_share"] = float(fcf) / float(shares)
                current_price = float(info.get("currentPrice") or 100.0)
                defaults["fcf_yield"] = defaults["fcf_per_share"] / current_price
        except Exception as e:
            logger.debug(f"Error fetching fundamental info for {ticker}: {e}")

        return defaults
