from datetime import datetime
from typing import Dict, List, Optional
import sqlite3

from stocky.core.config import settings
from stocky.core.database import get_sqlite_connection
from stocky.core.models import (
    TradeSide, OrderRequest, PositionModel, PortfolioSummary
)
from stocky.ingestion.market_feed import MarketFeed
from stocky.simulation.execution import ExecutionSimulator, ExecutionResult
from stocky.simulation.risk_manager import RiskManager
from stocky.simulation.settlement import SettlementEngine

COMMODITY_MAP = {
    "CL=F": "Crude Oil Futures",
    "GC=F": "Gold Futures",
    "SI=F": "Silver Futures",
    "NG=F": "Natural Gas Futures",
    "HG=F": "Copper Futures"
}

class PaperBroker:
    """
    Event-driven simulation broker.
    Maintains persistent paper trading state in SQLite: cash, positions, trade ledger, and equity logs.
    Includes T+2 clearing settlement mechanics and commodity contract trading.
    """
    def __init__(self, initial_cash: float = None, slippage_bps: float = None, settlement_days: int = 2):
        self.initial_cash = initial_cash or settings.initial_paper_cash
        self.market_feed = MarketFeed()
        self.executor = ExecutionSimulator(
            slippage_bps=slippage_bps or settings.default_slippage_bps,
            commission_per_trade=settings.default_commission
        )
        self.risk_manager = RiskManager()
        self.settlement_engine = SettlementEngine(settlement_days=settlement_days)
        self._ensure_initialized()

    def _ensure_initialized(self):
        """Initializes portfolio record in SQLite if not present."""
        conn = get_sqlite_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM portfolio")
        count = cursor.fetchone()[0]
        if count == 0:
            cursor.execute(
                "INSERT INTO portfolio (id, cash, realized_pnl) VALUES (1, ?, 0.0)",
                (self.initial_cash,)
            )
            cursor.execute(
                "INSERT INTO equity_history (total_equity, cash) VALUES (?, ?)",
                (self.initial_cash, self.initial_cash)
            )
            conn.commit()
        conn.close()

    def get_portfolio(self) -> PortfolioSummary:
        """Retrieves full portfolio summary with live marked-to-market prices and T+2 settlement."""
        conn = get_sqlite_connection()
        cursor = conn.cursor()

        # Unlock any matured T+2 settlements into available cash
        unlocked = self.settlement_engine.process_matured_settlements(conn)
        if unlocked > 0:
            cursor.execute("UPDATE portfolio SET cash = cash + ? WHERE id = 1", (unlocked,))
            conn.commit()

        cursor.execute("SELECT cash, realized_pnl FROM portfolio WHERE id = 1")
        row = cursor.fetchone()
        settled_cash = row["cash"] if row else self.initial_cash
        realized_pnl = row["realized_pnl"] if row else 0.0

        unsettled_cash = self.settlement_engine.get_pending_unsettled_total(conn)
        total_cash = settled_cash + unsettled_cash

        cursor.execute("SELECT ticker, shares, avg_cost FROM positions WHERE shares > 0")
        pos_rows = cursor.fetchall()

        positions: List[PositionModel] = []
        total_market_val = 0.0
        total_unrealized_pnl = 0.0

        for p in pos_rows:
            ticker = p["ticker"]
            shares = p["shares"]
            avg_cost = p["avg_cost"]
            current_price = self.market_feed.get_current_price(ticker)
            mkt_val = shares * current_price
            unrealized = (current_price - avg_cost) * shares
            
            is_commodity = ticker in COMMODITY_MAP or ticker.endswith("=F")
            info = self.market_feed.get_ticker_info(ticker)
            sector = "Commodities" if is_commodity else (info.get("sector") or "General")

            positions.append(PositionModel(
                ticker=ticker,
                shares=shares,
                avg_cost=round(avg_cost, 2),
                current_price=round(current_price, 2),
                unrealized_pnl=round(unrealized, 2),
                market_value=round(mkt_val, 2),
                asset_type="COMMODITY" if is_commodity else "EQUITY",
                sector=sector
            ))
            total_market_val += mkt_val
            total_unrealized_pnl += unrealized

        total_equity = total_cash + total_market_val

        # Update equity snapshot
        cursor.execute(
            "INSERT INTO equity_history (total_equity, cash) VALUES (?, ?)",
            (total_equity, total_cash)
        )
        conn.commit()
        conn.close()

        return PortfolioSummary(
            cash=round(total_cash, 2),
            settled_cash=round(settled_cash, 2),
            unsettled_cash=round(unsettled_cash, 2),
            total_market_value=round(total_market_val, 2),
            total_equity=round(total_equity, 2),
            realized_pnl=round(realized_pnl, 2),
            unrealized_pnl=round(total_unrealized_pnl, 2),
            positions=positions
        )

    def execute_order(self, order: OrderRequest) -> ExecutionResult:
        """Processes an order with slippage, T+2 settlement on sells, and updates portfolio."""
        current_price = self.market_feed.get_current_price(order.ticker)
        res = self.executor.simulate_fill(
            side=order.side.value,
            requested_shares=order.shares,
            market_price=current_price,
            limit_price=order.limit_price
        )

        if not res.success:
            return res

        conn = get_sqlite_connection()
        cursor = conn.cursor()

        try:
            # Process matured settlements first
            unlocked = self.settlement_engine.process_matured_settlements(conn)
            if unlocked > 0:
                cursor.execute("UPDATE portfolio SET cash = cash + ? WHERE id = 1", (unlocked,))

            cursor.execute("SELECT cash, realized_pnl FROM portfolio WHERE id = 1")
            port_row = cursor.fetchone()
            current_settled_cash = port_row["cash"]
            current_realized_pnl = port_row["realized_pnl"]

            cursor.execute("SELECT shares, avg_cost FROM positions WHERE ticker = ?", (order.ticker,))
            pos_row = cursor.fetchone()
            existing_shares = pos_row["shares"] if pos_row else 0
            existing_cost = pos_row["avg_cost"] if pos_row else 0.0

            if order.side == TradeSide.BUY:
                if current_settled_cash < res.total_cost:
                    return ExecutionResult(0.0, 0.0, 0.0, 0.0, False, f"Insufficient settled funds. Required: ${res.total_cost:.2f}, Settled Available: ${current_settled_cash:.2f} (Check T+2 clearing)")

                new_cash = current_settled_cash - res.total_cost
                new_shares = existing_shares + order.shares
                new_avg_cost = ((existing_shares * existing_cost) + (order.shares * res.fill_price)) / new_shares

                cursor.execute(
                    "INSERT OR REPLACE INTO positions (ticker, shares, avg_cost, current_price, unrealized_pnl) VALUES (?, ?, ?, ?, ?)",
                    (order.ticker, new_shares, new_avg_cost, current_price, (current_price - new_avg_cost) * new_shares)
                )
                cursor.execute("UPDATE portfolio SET cash = ? WHERE id = 1", (new_cash,))

            elif order.side == TradeSide.SELL:
                if existing_shares < order.shares:
                    return ExecutionResult(0.0, 0.0, 0.0, 0.0, False, f"Insufficient shares to sell. Owned: {existing_shares}, Requested: {order.shares}")

                proceeds = res.total_cost
                # Schedule proceeds into T+2 clearing
                self.settlement_engine.schedule_settlement(conn, proceeds)

                trade_realized_pnl = (res.fill_price - existing_cost) * order.shares - res.commission
                new_realized_pnl = current_realized_pnl + trade_realized_pnl
                remaining_shares = existing_shares - order.shares

                if remaining_shares > 0:
                    cursor.execute(
                        "UPDATE positions SET shares = ?, current_price = ?, unrealized_pnl = ? WHERE ticker = ?",
                        (remaining_shares, current_price, (current_price - existing_cost) * remaining_shares, order.ticker)
                    )
                else:
                    cursor.execute("DELETE FROM positions WHERE ticker = ?", (order.ticker,))

                cursor.execute("UPDATE portfolio SET realized_pnl = ? WHERE id = 1", (new_realized_pnl,))

            # Record trade log
            cursor.execute("""
            INSERT INTO trades (ticker, side, shares, price, slippage, commission, total_cost)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (order.ticker, order.side.value, order.shares, res.fill_price, res.slippage, res.commission, res.total_cost))

            conn.commit()
            return res

        except Exception as e:
            conn.rollback()
            return ExecutionResult(0.0, 0.0, 0.0, 0.0, False, f"Execution failed: {str(e)}")
        finally:
            conn.close()

    def get_equity_history(self) -> List[float]:
        """Returns historical total equity records."""
        conn = get_sqlite_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT total_equity FROM equity_history ORDER BY id ASC")
        rows = cursor.fetchall()
        conn.close()
        return [float(r["total_equity"]) for r in rows] if rows else [self.initial_cash]
