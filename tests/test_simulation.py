import pytest
from stocky.simulation.execution import ExecutionSimulator
from stocky.simulation.risk_manager import RiskManager
from stocky.simulation.performance import PerformanceAnalytics
from stocky.simulation.broker import PaperBroker
from stocky.core.models import OrderRequest, TradeSide

def test_execution_simulator_buy():
    sim = ExecutionSimulator(slippage_bps=5.0, commission_per_trade=1.0)
    res = sim.simulate_fill(side="BUY", requested_shares=10, market_price=100.0)
    assert res.success is True
    # Slippage: 5 bps = 0.05 per share, fill price = 100.05
    assert res.fill_price == 100.05
    assert res.total_cost == (100.05 * 10) + 1.0

def test_risk_manager_kelly_sizing():
    rm = RiskManager(max_position_pct=0.10)
    shares = rm.calculate_position_size(total_equity=100000.0, stock_price=100.0)
    assert shares > 0
    # max 10% = $10,000 / 100 = 100 shares
    assert shares <= 100

def test_performance_metrics():
    # Equity sequence simulating gains
    equity = [100000.0, 102000.0, 101500.0, 105000.0, 108000.0]
    metrics = PerformanceAnalytics.calculate_metrics(equity)
    assert metrics["total_return_pct"] == 8.0
    assert metrics["max_drawdown_pct"] >= 0.0

def test_paper_broker_order_execution():
    broker = PaperBroker(initial_cash=50000.0)
    # Execute buy
    order = OrderRequest(ticker="AAPL", shares=5, side=TradeSide.BUY)
    res = broker.execute_order(order)
    assert res.success is True

    port = broker.get_portfolio()
    assert port.cash < 50000.0
    assert any(p.ticker == "AAPL" and p.shares >= 5 for p in port.positions)
