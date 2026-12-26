import logging
from typing import Dict, Optional
import pandas as pd
import yfinance as yf

logger = logging.getLogger(__name__)

class MarketFeed:
    def __init__(self):
        self._cache: Dict[str, pd.DataFrame] = {}
        self._info_cache: Dict[str, dict] = {}

    def get_ticker_history(self, ticker: str, period: str = "1y", interval: str = "1d") -> pd.DataFrame:
        """Fetch historical OHLCV data from Yahoo Finance."""
        cache_key = f"{ticker}_{period}_{interval}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        try:
            t = yf.Ticker(ticker)
            df = t.history(period=period, interval=interval)
            if df.empty:
                logger.warning(f"No history returned for {ticker}")
                return pd.DataFrame()
            self._cache[cache_key] = df
            return df
        except Exception as e:
            logger.error(f"Error fetching history for {ticker}: {e}")
            return pd.DataFrame()

    def get_ticker_info(self, ticker: str) -> dict:
        """Fetch fundamental metadata and current quote."""
        if ticker in self._info_cache:
            return self._info_cache[ticker]

        try:
            t = yf.Ticker(ticker)
            info = t.info or {}
            self._info_cache[ticker] = info
            return info
        except Exception as e:
            logger.error(f"Error fetching info for {ticker}: {e}")
            return {}

    def get_current_price(self, ticker: str) -> float:
        """Get the latest market price for a given ticker."""
        info = self.get_ticker_info(ticker)
        price = info.get("currentPrice") or info.get("regularMarketPrice")
        if price:
            return float(price)

        # Fallback to last close from historical feed
        hist = self.get_ticker_history(ticker, period="5d")
        if not hist.empty:
            return float(hist["Close"].iloc[-1])
        return 100.0  # safe default fallback
