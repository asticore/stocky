from typing import Dict, List, Any
import math
from stocky.factors.base import BaseFactor

class BigShortAnomalyDetector(BaseFactor):
    """
    Steve Eisman / 'Big Short' Structural Weakness & Anomaly Hunter.
    Scans for hidden systemic divergences where surface prices look calm while
    underlying credit, cash flows, or delinquencies are deteriorating rapidly.
    Generates short-side / market-insurance playbooks (inverse ETFs, tail puts, hedges).
    """
    def __init__(self):
        # Structural fragility radar covering sectors & vulnerable themes
        self.anomaly_themes = [
            {
                "theme": "Commercial Real Estate (CRE) Office Refinancing Wall",
                "target_ticker": "KRE",
                "insurance_play": "Long OTM Puts on KRE / SRS (Inverse Real Estate)",
                "delinquency_trend_pct": 11.4,       # Office CMBS delinquency surging
                "price_vs_fundamental_gap": 0.78,    # Market complacency vs defaults
                "debt_refi_wall_pct": 68.0,          # % debt rolling at +300bps higher rates
                "cashflow_earnings_divergence": 0.65,
                "min_capital_required": 2500.0,
                "eisman_thesis": "Regional banks carry concentrated office CRE loans maturing into higher rates while equity multiples ignore rising charge-offs."
            },
            {
                "theme": "Subprime Auto & Consumer Credit Delinquency Spike",
                "target_ticker": "CVNA",
                "insurance_play": "Defined-Risk Put Spreads / Short High-Subprime Lenders",
                "delinquency_trend_pct": 8.9,
                "price_vs_fundamental_gap": 0.84,
                "debt_refi_wall_pct": 54.0,
                "cashflow_earnings_divergence": 0.72,
                "min_capital_required": 2500.0,
                "eisman_thesis": "60-day subprime auto delinquencies at multi-decade highs while securitized loan valuations remain priced for perfection."
            },
            {
                "theme": "Zombie Leveraged Tech & Private Credit Stress",
                "target_ticker": "HYG",
                "insurance_play": "Long SQQQ / SH (Inverse Index) + HYG Puts",
                "delinquency_trend_pct": 6.2,
                "price_vs_fundamental_gap": 0.70,
                "debt_refi_wall_pct": 61.0,
                "cashflow_earnings_divergence": 0.58,
                "min_capital_required": 5000.0,
                "eisman_thesis": "Floating-rate borrowers face interest coverage < 1.2x; credit spreads remain artificially tight compared to default velocity."
            },
            {
                "theme": "Broad Equity Tail-Risk / Volatility Complacency",
                "target_ticker": "SPY",
                "insurance_play": "Tail-Risk Insurance: 2% Allocation to 90-Day 15%-OTM SPY Puts + Gold (GC=F)",
                "delinquency_trend_pct": 4.5,
                "price_vs_fundamental_gap": 0.62,
                "debt_refi_wall_pct": 40.0,
                "cashflow_earnings_divergence": 0.44,
                "min_capital_required": 2500.0,
                "eisman_thesis": "Low implied volatility makes crash insurance cheap; asymmetric 5x-15x payoff if liquidity event hits."
            }
        ]

    @property
    def name(self) -> str:
        return "factor_structural_weakness"

    def scan_anomalies(self, available_capital: float = 100000.0) -> List[Dict[str, Any]]:
        """Scores structural weaknesses and flags whether user has capital to execute each short/insurance bet."""
        results = []
        for item in self.anomaly_themes:
            # Fragility score 0 to 100
            raw = (
                min(15.0, item["delinquency_trend_pct"]) * 2.4 +
                item["price_vs_fundamental_gap"] * 30.0 +
                (item["debt_refi_wall_pct"] / 100.0) * 20.0 +
                item["cashflow_earnings_divergence"] * 20.0
            )
            fragility_score = round(min(100.0, raw), 1)
            unlocked = available_capital >= item["min_capital_required"]

            results.append({
                "theme": item["theme"],
                "target_ticker": item["target_ticker"],
                "fragility_score": fragility_score,
                "delinquency_pct": item["delinquency_trend_pct"],
                "refi_wall_pct": item["debt_refi_wall_pct"],
                "insurance_play": item["insurance_play"],
                "min_capital_required": item["min_capital_required"],
                "capital_status": "✅ UNLOCKED" if unlocked else f"🔒 NEED ${item['min_capital_required']:,.0f}",
                "eisman_thesis": item["eisman_thesis"]
            })

        results.sort(key=lambda x: x["fragility_score"], reverse=True)
        return results

    def calculate(self, ticker: str, **kwargs) -> float:
        """Returns negative score if ticker matches a structural weakness target, else neutral."""
        for item in self.anomaly_themes:
            if item["target_ticker"].upper() == ticker.upper():
                return -0.75
        return 0.0
