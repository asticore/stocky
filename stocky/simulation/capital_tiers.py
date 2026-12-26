from typing import Dict, List, Any

class CapitalProgressionEngine:
    """
    Capital-Gated Strategy Unlocker & Asset Accumulation Coach.
    Prevents Stocky from suggesting shorts, options insurance, or PDT day trades
    before the user has sufficient capital in the bet, and guides progression
    from small cash swings to owning larger real & productive assets.
    """
    TIERS = [
        {
            "tier": 1,
            "name": "Seed & Volatility Accumulator",
            "min_capital": 0.0,
            "max_capital": 2500.0,
            "unlocked": [
                "Cash-only fractional/small-lot equity swings",
                "Compounding velocity recycling (T+2 aware)",
                "Core hard-asset ETFs (Gold/Energy proxies)"
            ],
            "locked": [
                "Short selling & Margin leverage",
                "Crash insurance put options (contract minimums)",
                "Unlimited day trading (PDT $25k rule)"
            ],
            "development_focus": "Harvest high-probability fluctuations, keep strict 2% risk/trade, and compound profits into core asset base until $2,500."
        },
        {
            "tier": 2,
            "name": "Swing Trader & Crash Insurance Builder",
            "min_capital": 2500.0,
            "max_capital": 25000.0,
            "unlocked": [
                "Inverse ETFs (SH, SQQQ, SRS) to bet against weak sectors",
                "Defined-risk long Put options (crash insurance)",
                "Multi-sector diversification (max 25% per category)"
            ],
            "locked": [
                "Unlimited intraday day trading (PDT rule < $25k)",
                "Direct naked short selling / Portfolio margin"
            ],
            "development_focus": "Trade swings back and forth, allocate 2-5% of wins into asymmetric crash insurance when fragility spikes, build toward $25,000."
        },
        {
            "tier": 3,
            "name": "Active Margin, Short Seller & Commodities",
            "min_capital": 25000.0,
            "max_capital": 100000.0,
            "unlocked": [
                "Unlimited intraday day trading (PDT cleared)",
                "Direct short selling on Big Short anomalies",
                "Options spreads & Micro Commodity futures (Oil/Gold/Copper)"
            ],
            "locked": [
                "Institutional portfolio margin & sovereign macro pair books"
            ],
            "development_focus": "Pair long undervalued winners with targeted structural shorts; sweep realized trading profits into permanent income/hard assets."
        },
        {
            "tier": 4,
            "name": "Asset Builder & Macro Hedge Desk",
            "min_capital": 100000.0,
            "max_capital": float("inf"),
            "unlocked": [
                "Full Big Short credit/sector hedge book",
                "Multi-leg tail-risk insurance overlays",
                "Sovereign currency & commodity macro rotation",
                "Automated profit-sweep into long-term real & productive assets"
            ],
            "locked": [],
            "development_focus": "Protect purchasing power against currency debasement while compounding asset ownership across cycles."
        }
    ]

    def evaluate_progression(self, current_capital: float) -> Dict[str, Any]:
        """Returns current unlocked tier, next milestone, progress %, and actionable development plan."""
        cap = max(0.0, float(current_capital))
        active = self.TIERS[0]
        next_tier = None

        for idx, t in enumerate(self.TIERS):
            if t["min_capital"] <= cap < t["max_capital"]:
                active = t
                next_tier = self.TIERS[idx + 1] if idx + 1 < len(self.TIERS) else None
                break

        if next_tier:
            span = next_tier["min_capital"] - active["min_capital"]
            progress_pct = round(min(100.0, ((cap - active["min_capital"]) / max(1.0, span)) * 100.0), 1)
            dollars_needed = round(max(0.0, next_tier["min_capital"] - cap), 2)
        else:
            progress_pct = 100.0
            dollars_needed = 0.0

        return {
            "current_capital": round(cap, 2),
            "tier_number": active["tier"],
            "tier_name": active["name"],
            "unlocked_strategies": active["unlocked"],
            "locked_strategies": active["locked"],
            "development_focus": active["development_focus"],
            "next_tier_name": next_tier["name"] if next_tier else "MAX TIER UNLOCKED",
            "next_tier_threshold": next_tier["min_capital"] if next_tier else cap,
            "dollars_to_next_tier": dollars_needed,
            "progress_pct": progress_pct,
            "can_buy_insurance": cap >= 2500.0,
            "can_short_directly": cap >= 25000.0,
            "can_pdt_day_trade": cap >= 25000.0
        }
