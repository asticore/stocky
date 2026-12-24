from typing import Dict, Any, Optional
import math
from stocky.factors.base import BaseFactor

class InstitutionalFlowFactor(BaseFactor):
    """
    Tracks off-exchange dark pool volume prints, institutional block trades,
    and Post-Earnings Announcement Drift (PEAD).
    """
    def __init__(self):
        # Sample dark pool volume metrics & PEAD surprises across coverage universe
        self.institutional_prints = {
            "NVDA": {"dark_pool_pct": 0.54, "block_net_dollars_millions": 420.0, "pead_eps_surprise_pct": 18.5, "short_volume_ratio": 0.38},
            "LMT": {"dark_pool_pct": 0.48, "block_net_dollars_millions": 180.0, "pead_eps_surprise_pct": 6.2, "short_volume_ratio": 0.32},
            "XOM": {"dark_pool_pct": 0.46, "block_net_dollars_millions": 210.0, "pead_eps_surprise_pct": 8.0, "short_volume_ratio": 0.35},
            "AAPL": {"dark_pool_pct": 0.42, "block_net_dollars_millions": 95.0, "pead_eps_surprise_pct": 3.4, "short_volume_ratio": 0.42},
            "TSLA": {"dark_pool_pct": 0.58, "block_net_dollars_millions": -150.0, "pead_eps_surprise_pct": -4.1, "short_volume_ratio": 0.52},
            "DAL": {"dark_pool_pct": 0.35, "block_net_dollars_millions": -45.0, "pead_eps_surprise_pct": -2.0, "short_volume_ratio": 0.48}
        }

    @property
    def name(self) -> str:
        return "factor_institutional_flow"

    def get_institutional_metrics(self, ticker: str) -> Dict[str, Any]:
        default = {
            "dark_pool_pct": 0.42,
            "block_net_dollars_millions": 20.0,
            "pead_eps_surprise_pct": 2.5,
            "short_volume_ratio": 0.40
        }
        return self.institutional_prints.get(ticker, default)

    def calculate(self, ticker: str, **kwargs) -> float:
        m = self.get_institutional_metrics(ticker)
        
        # 1. Dark pool net block accumulation (> 0 = smart money buying)
        block_dollars = m["block_net_dollars_millions"]
        block_score = math.tanh(block_dollars / 150.0)

        # 2. Earnings Surprise Drift (PEAD)
        pead_score = math.tanh(m["pead_eps_surprise_pct"] / 10.0)

        # 3. Short volume ratio penalty (> 0.50 = heavy shorting pressure)
        short_penalty = (0.40 - m["short_volume_ratio"]) * 3.0

        composite = (block_score * 0.5) + (pead_score * 0.3) + (short_penalty * 0.2)
        return float(round(math.tanh(composite), 4))
