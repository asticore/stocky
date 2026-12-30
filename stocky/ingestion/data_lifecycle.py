import time
from datetime import datetime, timedelta
from typing import Optional, Set, Tuple

import pandas as pd


class TokenBucket:
    """Polite client-side rate limiter (e.g. 200 requests/minute). Sleeps rather than hammering a source."""

    def __init__(self, rate_per_min: int = 200):
        self.capacity = float(rate_per_min)
        self.tokens = float(rate_per_min)
        self.fill_per_sec = rate_per_min / 60.0
        self.last = time.monotonic()

    def acquire(self, n: int = 1) -> float:
        waited = 0.0
        while True:
            now = time.monotonic()
            self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.fill_per_sec)
            self.last = now
            if self.tokens >= n:
                self.tokens -= n
                return waited
            need = (n - self.tokens) / self.fill_per_sec
            time.sleep(need)
            waited += need


def downsample_to_extremes(df: pd.DataFrame, ts_col: str = "timestamp", price_col: str = "price") -> pd.DataFrame:
    """For each day keep only the highest and lowest price rows; drop everything in between."""
    if df.empty:
        return df
    d = df.copy()
    d["_day"] = pd.to_datetime(d[ts_col]).dt.date
    idx = set(d.groupby("_day")[price_col].idxmax()) | set(d.groupby("_day")[price_col].idxmin())
    return d.loc[sorted(idx)].drop(columns="_day").reset_index(drop=True)


def split_for_archive(df: pd.DataFrame, ts_col: str = "timestamp", price_col: str = "price",
                      older_than_days: int = 365, now: Optional[datetime] = None) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Returns (recent_full_resolution, archive_compacted_to_daily_high_low)."""
    now = now or datetime.utcnow()
    cutoff = pd.Timestamp(now - timedelta(days=older_than_days))
    ts = pd.to_datetime(df[ts_col])
    return df[ts >= cutoff].reset_index(drop=True), downsample_to_extremes(df[ts < cutoff], ts_col, price_col)


def diff_listings(known: Set[str], latest: Set[str]) -> Tuple[Set[str], Set[str]]:
    """Weekly new-listing check: (new_tickers, delisted_tickers)."""
    return latest - known, known - latest
