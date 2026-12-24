import math
from typing import Optional
from stocky.factors.base import BaseFactor
from stocky.ingestion.fundamentals import FundamentalFeed
from stocky.ingestion.market_feed import MarketFeed

class ValuationFactor(BaseFactor):
    """
    Evaluates intrinsic value through Discounted Cash Flow (DCF) model
    and financial quality via Piotroski F-Score.
    """
    def __init__(self, fund_feed: Optional[FundamentalFeed] = None, market_feed: Optional[MarketFeed] = None):
        self.fund_feed = fund_feed or FundamentalFeed()
        self.market_feed = market_feed or MarketFeed()

    @property
    def name(self) -> str:
        return "factor_valuation"

    def calculate_dcf_value(self, fcf_per_share: float, growth_rate: float = 0.10, wacc: float = 0.09, terminal_growth: float = 0.025) -> float:
        """
        Calculates 5-year DCF intrinsic value per share.
        DCF = Σ [FCF_t / (1 + WACC)^t] + Terminal_Value / (1 + WACC)^5
        """
        if fcf_per_share <= 0:
            return 0.0

        pv_fcf = 0.0
        current_fcf = fcf_per_share

        for t in range(1, 6):
            current_fcf *= (1.0 + growth_rate)
            pv_fcf += current_fcf / math.pow(1.0 + wacc, t)

        # Terminal Value
        terminal_fcf = current_fcf * (1.0 + terminal_growth)
        terminal_value = terminal_fcf / max(0.01, (wacc - terminal_growth))
        pv_terminal = terminal_value / math.pow(1.0 + wacc, 5)

        intrinsic_value = pv_fcf + pv_terminal
        return max(0.0, intrinsic_value)

    def calculate_f_score(self, fund: dict) -> int:
        """Piotroski F-Score approximation (0 to 9 points)."""
        score = 0
        # Profitability
        if fund.get("roe", 0) > 0: score += 1
        if fund.get("fcf_yield", 0) > 0: score += 1
        if fund.get("fcf_yield", 0) > fund.get("roe", 0) * 0.2: score += 1
        if fund.get("revenue_growth", 0) > 0: score += 1

        # Leverage & Liquidity
        if fund.get("debt_to_equity", 1.0) < 1.0: score += 1
        if fund.get("current_ratio", 1.0) > 1.2: score += 1

        # Operating Efficiency
        if fund.get("gross_margin", 0) > 0.35: score += 1
        if fund.get("pe_forward", 25) < fund.get("pe_trailing", 30): score += 1
        if fund.get("peg_ratio", 2.0) < 1.8: score += 1

        return min(9, score)

    def calculate(self, ticker: str, **kwargs) -> float:
        fund = self.fund_feed.get_fundamental_snapshot(ticker)
        current_price = self.market_feed.get_current_price(ticker)
        
        fcf_per_share = fund.get("fcf_per_share", 4.0)
        growth_rate = min(0.25, max(0.02, fund.get("revenue_growth", 0.10)))
        intrinsic_val = self.calculate_dcf_value(fcf_per_share, growth_rate=growth_rate)

        # Margin of safety: (Intrinsic - Current) / Current
        margin_of_safety = (intrinsic_val - current_price) / max(1.0, current_price)

        # F-Score quality multiplier (0 to 9 -> 0.0 to 1.0)
        f_score = self.calculate_f_score(fund)
        quality_factor = (f_score - 4.5) / 4.5 # -1.0 to +1.0

        # Valuation blend
        raw_valuation = (math.tanh(margin_of_safety) * 0.7) + (quality_factor * 0.3)
        return float(round(raw_valuation, 4))
