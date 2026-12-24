from datetime import date
from typing import Optional
import numpy as np
import pandas as pd
from stocky.factors.base import BaseFactor
from stocky.ingestion.market_feed import MarketFeed

class SeasonalityFactor(BaseFactor):
    """
    Evaluates historical calendar anomalies: month-of-year excess returns,
    tax-loss selling rebounds, and cyclical seasonal patterns.
    """
    def __init__(self, feed: Optional[MarketFeed] = None):
        self.feed = feed or MarketFeed()

    @property
    def name(self) -> str:
        return "factor_seasonality"

    def calculate(self, ticker: str, **kwargs) -> float:
        current_month = date.today().month

        # Broad market historic seasonal bias by month (S&P 500 50-year tendencies)
        # Jan: +1.0%, Feb: -0.1%, Mar: +1.1%, Apr: +1.5%, May: +0.2%, Jun: +0.1%,
        # Jul: +1.3%, Aug: -0.1%, Sep: -0.7%, Oct: +0.9%, Nov: +1.8%, Dec: +1.4%
        monthly_market_bias = {
            1: 0.20,   # January effect / small cap bounce
            2: -0.05,
            3: 0.25,
            4: 0.35,   # Strong historical April
            5: 0.05,   # Sell in May
            6: 0.00,
            7: 0.25,   # Summer earnings rally
            8: -0.10,
            9: -0.40,  # Historically weakest month
            10: 0.15,
            11: 0.45,  # Strong year-end rally
            12: 0.35   # Santa Claus rally
        }

        base_bias = monthly_market_bias.get(current_month, 0.1)

        # Calculate ticker-specific 2-year monthly performance if data exists
        hist = self.feed.get_ticker_history(ticker, period="2y", interval="1mo")
        if not hist.empty and len(hist) >= 12:
            try:
                hist["Month"] = hist.index.month
                hist["Return"] = hist["Close"].pct_change()
                current_month_returns = hist[hist["Month"] == current_month]["Return"].dropna()
                if not current_month_returns.empty:
                    ticker_avg_return = float(current_month_returns.mean())
                    # Blend ticker seasonality with broad market seasonality
                    blended = (base_bias * 0.4) + (np.clip(ticker_avg_return * 5.0, -1.0, 1.0) * 0.6)
                    return float(round(blended, 4))
            except Exception:
                pass

        return float(round(base_bias, 4))
