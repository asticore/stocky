from fastapi import FastAPI, HTTPException, Query
from typing import List, Optional
from stocky.core.config import settings
from stocky.core.models import (
    FactorWeightsModel, FactorBreakdown, OrderRequest, PortfolioSummary, PoliticianTrade
)
from stocky.factors.composite_engine import CompositeFactorEngine
from stocky.ingestion.congress_tracker import CongressTracker
from stocky.ingestion.macro_feed import MacroFeed
from stocky.simulation.broker import PaperBroker
from stocky.simulation.performance import PerformanceAnalytics

app = FastAPI(
    title="Stocky API",
    description="Autonomous Multi-Factor Stock Prediction & Simulation Broker API",
    version="1.0.0"
)

broker = PaperBroker()
congress_tracker = CongressTracker()
macro_feed = MacroFeed()
current_weights = FactorWeightsModel()

@app.get("/health")
def health():
    return {"status": "ok", "app": "stocky", "version": "1.0.0"}

@app.get("/api/factors/evaluate", response_model=List[FactorBreakdown])
def evaluate_factors(tickers: Optional[str] = Query(None, description="Comma-separated ticker list")):
    ticker_list = [t.strip().upper() for t in tickers.split(",")] if tickers else [t.strip() for t in settings.default_watchlist.split(",")]
    engine = CompositeFactorEngine(weights=current_weights)
    return engine.evaluate_universe(ticker_list)

@app.post("/api/factors/weights")
def update_weights(weights: FactorWeightsModel):
    global current_weights
    current_weights = weights
    return {"status": "updated", "weights": current_weights}

@app.get("/api/congress/trades", response_model=List[PoliticianTrade])
def get_congress_trades(ticker: Optional[str] = None, days: int = 90):
    return congress_tracker.fetch_trades(ticker=ticker, days=days)

@app.get("/api/macro/snapshot")
def get_macro_snapshot():
    return macro_feed.get_macro_snapshot()

@app.get("/api/simulation/portfolio", response_model=PortfolioSummary)
def get_portfolio():
    return broker.get_portfolio()

@app.post("/api/simulation/order")
def execute_simulated_order(order: OrderRequest):
    res = broker.execute_order(order)
    if not res.success:
        raise HTTPException(status_code=400, detail=res.reason)
    return {
        "status": "filled",
        "ticker": order.ticker,
        "shares": order.shares,
        "side": order.side.value,
        "fill_price": res.fill_price,
        "total_cost": res.total_cost,
        "slippage": res.slippage
    }

@app.get("/api/simulation/metrics")
def get_simulation_metrics():
    history = broker.get_equity_history()
    return PerformanceAnalytics.calculate_metrics(history)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("stocky.api.app:app", host="0.0.0.0", port=8000, reload=True)
