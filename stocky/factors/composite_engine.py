from datetime import datetime, timezone
from typing import List, Dict, Optional
import pandas as pd
import numpy as np

from stocky.core.config import settings
from stocky.core.models import FactorWeightsModel, FactorBreakdown, SignalType
from stocky.core.database import get_duckdb_connection
from stocky.ingestion.market_feed import MarketFeed
from stocky.factors.politician_factor import PoliticianAlphaFactor
from stocky.factors.macro_factor import MacroRegimeFactor
from stocky.factors.sentiment_factor import SentimentFactor
from stocky.factors.supply_factor import SupplyFactor
from stocky.factors.seasonality_factor import SeasonalityFactor
from stocky.factors.valuation_factor import ValuationFactor
from stocky.factors.geopolitical_flow import GeopoliticalFlowEngine
from stocky.factors.alternative_data import AlternativeDataFactor
from stocky.factors.intraday_flow import IntradayFlowFactor
from stocky.factors.velocity_optimizer import CapitalVelocityOptimizer

class CompositeFactorEngine:
    """
    Orchestrates the comprehensive multi-factor pipeline:
    Politician Alpha, Macro, Sentiment, Supply Chain, Seasonality, Valuation,
    Geopolitical Flow (War/Oil/Rates), Alternative Data (Satellite/Spend), and Intraday Diurnal Flow.
    """
    def __init__(self, weights: Optional[FactorWeightsModel] = None):
        self.weights = weights or FactorWeightsModel()
        self.market_feed = MarketFeed()
        self.factors = {
            "factor_politician": PoliticianAlphaFactor(),
            "factor_macro": MacroRegimeFactor(),
            "factor_sentiment": SentimentFactor(),
            "factor_supply": SupplyFactor(),
            "factor_seasonality": SeasonalityFactor(),
            "factor_valuation": ValuationFactor(),
            "factor_geopolitical_flow": GeopoliticalFlowEngine(),
            "factor_alternative_data": AlternativeDataFactor(),
            "factor_intraday_flow": IntradayFlowFactor(),
        }
        self.velocity_optimizer = CapitalVelocityOptimizer()

    def evaluate_universe(self, tickers: List[str], horizon: str = "DAY_TRADE") -> List[FactorBreakdown]:
        """Runs the multi-factor model across all specified tickers with horizon adaptation."""
        raw_rows = []

        for ticker in tickers:
            info = self.market_feed.get_ticker_info(ticker)
            sector = info.get("sector", "Technology")
            price = self.market_feed.get_current_price(ticker)

            row = {"ticker": ticker, "sector": sector, "price": price}
            for factor_name, factor_instance in self.factors.items():
                try:
                    score = factor_instance.calculate(ticker=ticker, sector=sector)
                    row[factor_name] = score
                except Exception:
                    row[factor_name] = 0.0

            raw_rows.append(row)

        df = pd.DataFrame(raw_rows)
        if df.empty:
            return []

        # Cross-sectional percentile ranking
        factor_weights = {
            "factor_politician": self.weights.politician,
            "factor_macro": self.weights.macro,
            "factor_sentiment": self.weights.sentiment,
            "factor_supply": self.weights.supply,
            "factor_seasonality": self.weights.seasonality,
            "factor_valuation": self.weights.valuation,
            "factor_geopolitical_flow": self.weights.geopolitical_flow,
            "factor_alternative_data": self.weights.alternative_data,
            "factor_intraday_flow": self.weights.intraday_flow,
        }

        # Horizon tilt: Day trading weights Intraday & Sentiment higher; Long term weights Valuation & Macro higher
        if horizon == "DAY_TRADE":
            factor_weights["factor_intraday_flow"] *= 2.0
            factor_weights["factor_sentiment"] *= 1.5
            factor_weights["factor_valuation"] *= 0.5
        elif horizon == "LONG_TERM":
            factor_weights["factor_valuation"] *= 2.0
            factor_weights["factor_macro"] *= 1.5
            factor_weights["factor_intraday_flow"] *= 0.2

        total_w = sum(factor_weights.values()) or 1.0
        norm_weights = {k: v / total_w for k, v in factor_weights.items()}

        for f_name in factor_weights.keys():
            if len(df) > 1 and df[f_name].std() > 1e-6:
                df[f"{f_name}_rank"] = df[f_name].rank(pct=True)
            else:
                df[f"{f_name}_rank"] = (df[f_name] + 1.0) / 2.0

        # Calculate Composite Score (0.0 to 100.0)
        df["composite_score"] = 0.0
        for f_name, w in norm_weights.items():
            df["composite_score"] += df[f"{f_name}_rank"] * w * 100.0

        df["composite_score"] = df["composite_score"].clip(0.0, 100.0).round(1)

        def get_signal(score: float) -> SignalType:
            if score >= 75.0:
                return SignalType.STRONG_BUY
            elif score >= 60.0:
                return SignalType.BUY
            elif score >= 40.0:
                return SignalType.NEUTRAL
            elif score >= 25.0:
                return SignalType.UNDERWEIGHT
            return SignalType.STRONG_SELL

        results: List[FactorBreakdown] = []
        now = datetime.now(timezone.utc)

        conn = get_duckdb_connection()
        try:
            for _, r in df.iterrows():
                sig = get_signal(r["composite_score"])
                
                # Compute payout window & capital velocity
                target_gain = 8.0 if horizon == "DAY_TRADE" else 25.0
                hold_days = 1 if horizon == "DAY_TRADE" else 21
                velocity_info = self.velocity_optimizer.evaluate_payout_velocity(
                    ticker=r["ticker"],
                    current_price=r["price"],
                    expected_gain_pct=target_gain,
                    expected_holding_days=hold_days,
                    mode=horizon
                )

                item = FactorBreakdown(
                    ticker=r["ticker"],
                    factor_politician=float(r["factor_politician"]),
                    factor_macro=float(r["factor_macro"]),
                    factor_sentiment=float(r["factor_sentiment"]),
                    factor_supply=float(r["factor_supply"]),
                    factor_seasonality=float(r["factor_seasonality"]),
                    factor_valuation=float(r["factor_valuation"]),
                    factor_geopolitical_flow=float(r["factor_geopolitical_flow"]),
                    factor_alternative_data=float(r["factor_alternative_data"]),
                    factor_intraday_flow=float(r["factor_intraday_flow"]),
                    composite_score=float(r["composite_score"]),
                    signal=sig,
                    details={
                        "sector": r["sector"],
                        "price": r["price"],
                        "velocity": velocity_info
                    }
                )
                results.append(item)

                # Persist to DuckDB
                conn.execute("""
                INSERT OR REPLACE INTO factor_scores VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, [
                    item.ticker, now, item.factor_politician, item.factor_macro,
                    item.factor_sentiment, item.factor_supply, item.factor_seasonality,
                    item.factor_valuation, item.composite_score, item.signal.value
                ])
        finally:
            conn.close()

        results.sort(key=lambda x: x.composite_score, reverse=True)
        return results
