from typing import Dict, Any, Optional

class RiskManager:
    """
    Manages portfolio risk, position sizing via Kelly Criterion,
    and calculates volatility-adjusted ATR stops.
    """
    def __init__(self, max_position_pct: float = 0.15, max_drawdown_limit: float = 0.20):
        self.max_position_pct = max_position_pct
        self.max_drawdown_limit = max_drawdown_limit

    def calculate_position_size(self, total_equity: float, stock_price: float, win_rate: float = 0.55, win_loss_ratio: float = 1.5) -> int:
        """
        Calculates recommended position size using Half-Kelly Criterion.
        Kelly % = W - (1 - W) / R
        Half-Kelly = 0.5 * Kelly %
        """
        if total_equity <= 0 or stock_price <= 0:
            return 0

        # Kelly fraction
        kelly_fraction = win_rate - ((1.0 - win_rate) / max(0.1, win_loss_ratio))
        half_kelly = max(0.02, min(self.max_position_pct, kelly_fraction * 0.5))

        target_allocation_dollars = total_equity * half_kelly
        shares = int(target_allocation_dollars // stock_price)
        return max(1, shares)

    def calculate_atr_stop(self, current_price: float, atr: float = 2.5, multiplier: float = 2.0) -> Dict[str, float]:
        """Calculates trailing stop loss and take profit targets based on ATR."""
        stop_distance = atr * multiplier
        stop_loss = max(0.01, current_price - stop_distance)
        take_profit = current_price + (stop_distance * 2.0) # 2:1 Reward to Risk
        return {
            "stop_loss": round(stop_loss, 2),
            "take_profit": round(take_profit, 2),
            "risk_per_share": round(stop_distance, 2)
        }

    def check_drawdown_brake(self, current_equity: float, peak_equity: float) -> bool:
        """Returns True if trading should be halted due to excess drawdown."""
        if peak_equity <= 0:
            return False
        drawdown = (peak_equity - current_equity) / peak_equity
        return drawdown >= self.max_drawdown_limit
