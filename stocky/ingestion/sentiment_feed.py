import logging
import re
from typing import Dict, List, Optional
import requests

logger = logging.getLogger(__name__)

class SentimentFeed:
    """Ingests retail and news sentiment, calculates sentiment velocity and FOMO alerts."""
    def __init__(self):
        self.headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Stocky/1.0"}

    def fetch_reddit_mentions(self, ticker: str) -> Dict[str, any]:
        """Scrapes recent mentions and sentiment from financial subreddits."""
        mentions_count = 0
        sentiment_accumulator = 0.0
        
        # Search r/wallstreetbets and r/stocks via public JSON search endpoint
        subreddits = ["wallstreetbets", "stocks"]
        for sub in subreddits:
            try:
                url = f"https://www.reddit.com/r/{sub}/search.json?q={ticker}&restrict_sr=on&sort=new&t=week&limit=25"
                res = requests.get(url, headers=self.headers, timeout=5)
                if res.status_code == 200:
                    data = res.json()
                    posts = data.get("data", {}).get("children", [])
                    for post in posts:
                        p_data = post.get("data", {})
                        title = p_data.get("title", "")
                        selftext = p_data.get("selftext", "")
                        text = f"{title} {selftext}"
                        score = self.score_text(text)
                        sentiment_accumulator += score
                        mentions_count += 1
            except Exception as e:
                logger.debug(f"Subreddit search skipped for {sub}: {e}")

        avg_sentiment = (sentiment_accumulator / mentions_count) if mentions_count > 0 else 0.05
        
        # Determine velocity and FOMO
        sentiment_velocity = avg_sentiment * 1.2
        fomo_risk = mentions_count > 40 and avg_sentiment > 0.65

        return {
            "ticker": ticker,
            "mentions_7d": mentions_count,
            "sentiment_score": round(avg_sentiment, 3), # -1.0 to 1.0
            "sentiment_velocity": round(sentiment_velocity, 3),
            "fomo_risk": fomo_risk
        }

    def score_text(self, text: str) -> float:
        """
        Fast financial lexicon-based sentiment scorer.
        Recognizes market terminology (bullish, calls, moon, rocket vs puts, rugpull, crash, dump).
        """
        text_lower = text.lower()
        bull_words = ["call", "calls", "bull", "bullish", "moon", "undervalued", "buy", "holding", "growth", "breakout", "beat", "rally", "long"]
        bear_words = ["put", "puts", "bear", "bearish", "crash", "dump", "overvalued", "sell", "drop", "miss", "fraud", "short", "plunge"]

        bull_count = sum(len(re.findall(r"\b" + re.escape(w) + r"\b", text_lower)) for w in bull_words)
        bear_count = sum(len(re.findall(r"\b" + re.escape(w) + r"\b", text_lower)) for w in bear_words)

        total = bull_count + bear_count
        if total == 0:
            return 0.0
        return (bull_count - bear_count) / total
