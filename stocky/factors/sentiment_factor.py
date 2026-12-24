import math
from typing import Optional
from stocky.factors.base import BaseFactor
from stocky.ingestion.sentiment_feed import SentimentFeed

class SentimentFactor(BaseFactor):
    """
    Evaluates customer and retail sentiment velocity with retail FOMO exhaustion filter.
    """
    def __init__(self, feed: Optional[SentimentFeed] = None):
        self.feed = feed or SentimentFeed()

    @property
    def name(self) -> str:
        return "factor_sentiment"

    def calculate(self, ticker: str, **kwargs) -> float:
        stats = self.feed.fetch_reddit_mentions(ticker)
        sentiment_score = stats.get("sentiment_score", 0.0)
        velocity = stats.get("sentiment_velocity", 0.0)
        fomo_risk = stats.get("fomo_risk", False)

        # Base sentiment + velocity boost
        raw_sentiment = sentiment_score + (velocity * 0.3)

        # FOMO Exhaustion Guard: If retail mentions hit parabolic euphoria, penalize
        if fomo_risk:
            raw_sentiment = raw_sentiment * -0.5  # Contrarian fade on extreme retail FOMO

        return float(round(math.tanh(raw_sentiment), 4))
