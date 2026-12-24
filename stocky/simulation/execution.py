from dataclasses import dataclass
from typing import Tuple

@dataclass
class ExecutionResult:
    fill_price: float
    slippage: float
    commission: float
    total_cost: float
    success: bool
    reason: str = ""

class ExecutionSimulator:
    """
    Simulates realistic exchange fill mechanics including bid-ask spread,
    market impact slippage, and regulatory/broker commissions.
    """
    def __init__(self, slippage_bps: float = 5.0, commission_per_trade: float = 0.0):
        self.slippage_rate = slippage_bps / 10000.0  # 5 bps = 0.0005
        self.commission = commission_per_trade

    def simulate_fill(self, side: str, requested_shares: int, market_price: float, limit_price: float = None) -> ExecutionResult:
        if market_price <= 0 or requested_shares <= 0:
            return ExecutionResult(0.0, 0.0, 0.0, 0.0, False, "Invalid price or shares")

        # Calculate adverse slippage
        slippage_per_share = market_price * self.slippage_rate
        
        if side.upper() == "BUY":
            fill_price = market_price + slippage_per_share
            if limit_price and fill_price > limit_price:
                return ExecutionResult(0.0, 0.0, 0.0, 0.0, False, f"Limit price {limit_price} exceeded by fill {fill_price:.2f}")
        else: # SELL
            fill_price = max(0.01, market_price - slippage_per_share)
            if limit_price and fill_price < limit_price:
                return ExecutionResult(0.0, 0.0, 0.0, 0.0, False, f"Fill price {fill_price:.2f} below limit price {limit_price}")

        total_trade_value = fill_price * requested_shares
        total_cost = total_trade_value + self.commission if side.upper() == "BUY" else total_trade_value - self.commission

        return ExecutionResult(
            fill_price=round(fill_price, 4),
            slippage=round(slippage_per_share * requested_shares, 4),
            commission=self.commission,
            total_cost=round(total_cost, 2),
            success=True
        )
