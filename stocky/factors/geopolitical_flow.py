from typing import Dict, List, Any
import math
from stocky.factors.base import BaseFactor

class GeopoliticalFlowEngine(BaseFactor):
    """
    Models causal geopolitical flow-on effects:
    Conflict/War (e.g. Iran/Middle East) -> Oil & Energy Shock -> Shipping Inflation ->
    Central Bank Rates -> Consumer Demand Erosion -> Equity Sector Rotation.
    """
    def __init__(self):
        # Known geopolitical nodes and simulated/live shock levels
        self.shock_scenarios = {
            "middle_east_conflict": {
                "name": "Middle East / Iran Strait of Hormuz Bottleneck",
                "intensity": 0.75, # 0.0 to 1.0
                "direct_commodity": "Crude Oil",
                "direct_impact_pct": 0.14, # +14% oil surge
                "shipping_cost_mult": 1.45, # +45% tanker rates
                "inflation_shock_bps": 40,   # +0.40% CPI headline
                "rate_expectation_shift": "HAWKISH", # Rate cut delay
                "winners": ["XOM", "CVX", "LMT", "RTX", "OXY", "GC=F"], # Energy, Defense, Gold
                "losers": ["DAL", "AAL", "LUV", "AMZN", "NKE", "TSLA"]  # Airlines, Consumer Discretionary
            },
            "taiwan_strait_tension": {
                "name": "Taiwan Strait Semiconductor Supply Route",
                "intensity": 0.40,
                "direct_commodity": "Semiconductor Silicon",
                "direct_impact_pct": 0.20,
                "shipping_cost_mult": 1.60,
                "inflation_shock_bps": 25,
                "rate_expectation_shift": "NEUTRAL",
                "winners": ["INTC", "GF", "LMT", "RTX"],
                "losers": ["AAPL", "NVDA", "AMD", "QCOM", "TSLA"]
            }
        }

    @property
    def name(self) -> str:
        return "factor_geopolitical_flow"

    def get_flow_tree(self, scenario_key: str = "middle_east_conflict") -> Dict[str, Any]:
        """Returns step-by-step causal chain for Bloomberg flow diagram."""
        sc = self.shock_scenarios.get(scenario_key, self.shock_scenarios["middle_east_conflict"])
        return {
            "root_event": sc["name"],
            "intensity": sc["intensity"],
            "hop_1_commodity": {
                "target": sc["direct_commodity"],
                "impact": f"+{sc['direct_impact_pct']*100:.1f}% price shock"
            },
            "hop_2_logistics": {
                "target": "Global Freight / Tanker Rates",
                "impact": f"+{(sc['shipping_cost_mult']-1.0)*100:.1f}% maritime insurance & route detour"
            },
            "hop_3_monetary": {
                "target": "Central Bank Interest Rates",
                "impact": f"+{sc['inflation_shock_bps']} bps CPI inflation; {sc['rate_expectation_shift']} stance"
            },
            "hop_4_sector_divergence": {
                "beneficiaries": sc["winners"],
                "penalized": sc["losers"]
            }
        }

    def calculate(self, ticker: str, sector: str = "Technology", **kwargs) -> float:
        """
        Calculates geopolitical transmission score for ticker.
        Positive = net beneficiary / flight-to-safety asset.
        Negative = vulnerable to input inflation, rates, or logistics bottlenecks.
        """
        # Aggregate active shocks
        total_impact = 0.0
        for sc in self.shock_scenarios.values():
            intensity = sc["intensity"]
            if ticker in sc["winners"]:
                total_impact += intensity * 0.8
            elif ticker in sc["losers"]:
                total_impact -= intensity * 0.75
            else:
                # Sector general heuristics
                sector_lower = sector.lower() if sector else ""
                if "energy" in sector_lower or "defense" in sector_lower or "gold" in ticker.lower():
                    total_impact += intensity * 0.5
                elif "airline" in sector_lower or "discretionary" in sector_lower or "transportation" in sector_lower:
                    total_impact -= intensity * 0.5
                elif "technology" in sector_lower:
                    total_impact -= intensity * 0.15 # slight drag from rates

        return float(round(math.tanh(total_impact), 4))
