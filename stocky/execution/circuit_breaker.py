from typing import Tuple

class CircuitBreaker:
    """
    Capital preservation circuit breaker.
    Stops automated live execution if daily losses exceed hard limit or single order is too large.
    """
    def __init__(self, max_daily_loss: float = 1000.0, max_order_notional: float = 15000.0):
        self.max_daily_loss = max_daily_loss
        self.max_order_notional = max_order_notional
        self.accumulated_daily_loss = 0.0
        self.is_tripped = False

    def validate_order(self, notional_value: float) -> Tuple[bool, str]:
        """Validates if order passes risk limits."""
        if self.is_tripped:
            return False, "🚨 CIRCUIT BREAKER TRIPPED: Max daily loss reached. Trading halted."

        if notional_value > self.max_order_notional:
            return False, f"Order value ${notional_value:,.2f} exceeds max order limit of ${self.max_order_notional:,.2f}"

        if self.accumulated_daily_loss >= self.max_daily_loss:
            self.is_tripped = True
            return False, f"🚨 Daily loss of ${self.accumulated_daily_loss:.2f} exceeded cap of ${self.max_daily_loss:.2f}"

        return True, "PASSED"

    def record_loss(self, loss_amount: float):
        """Records realized loss towards daily circuit breaker."""
        if loss_amount > 0:
            self.accumulated_daily_loss += loss_amount
            if self.accumulated_daily_loss >= self.max_daily_loss:
                self.is_tripped = True

    def reset(self):
        """Resets daily loss counter."""
        self.accumulated_daily_loss = 0.0
        self.is_tripped = False
