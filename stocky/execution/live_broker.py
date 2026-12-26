import logging
from typing import Dict, Any, Optional
import requests
from stocky.core.models import OrderRequest, TradeSide
from stocky.execution.circuit_breaker import CircuitBreaker

logger = logging.getLogger(__name__)

class AlpacaLiveBroker:
    """
    Connects Stocky to Alpaca Markets (Paper or Live accounts)
    with strict circuit breaker protection.
    """
    def __init__(
        self,
        api_key: Optional[str] = None,
        secret_key: Optional[str] = None,
        is_paper: bool = True
    ):
        self.api_key = api_key or ""
        self.secret_key = secret_key or ""
        self.is_paper = is_paper
        self.base_url = "https://paper-api.alpaca.markets" if is_paper else "https://api.alpaca.markets"
        self.circuit_breaker = CircuitBreaker()

    def get_account_status(self) -> Dict[str, Any]:
        """Fetches account buying power and status."""
        if not self.api_key or not self.secret_key:
            return {
                "connected": False,
                "mode": "PAPER_SANDBOX" if self.is_paper else "LIVE_CAPITAL",
                "status": "NO_KEYS_CONFIGURED",
                "buying_power": 100000.0,
                "cash": 100000.0
            }

        headers = {
            "APCA-API-KEY-ID": self.api_key,
            "APCA-API-SECRET-KEY": self.secret_key
        }
        try:
            res = requests.get(f"{self.base_url}/v2/account", headers=headers, timeout=5)
            if res.status_code == 200:
                data = res.json()
                return {
                    "connected": True,
                    "mode": "PAPER_SANDBOX" if self.is_paper else "LIVE_CAPITAL",
                    "status": data.get("status", "ACTIVE"),
                    "buying_power": float(data.get("buying_power", 0.0)),
                    "cash": float(data.get("cash", 0.0)),
                    "portfolio_value": float(data.get("portfolio_value", 0.0))
                }
        except Exception as e:
            logger.warning(f"Alpaca account fetch failed: {e}")

        return {"connected": False, "status": "CONNECTION_FAILED"}

    def submit_order(self, order: OrderRequest, estimated_price: float) -> Dict[str, Any]:
        """Submits market order through Alpaca API with circuit breaker verification."""
        notional = order.shares * estimated_price
        passed, msg = self.circuit_breaker.validate_order(notional)
        if not passed:
            return {"success": False, "reason": msg}

        if not self.api_key or not self.secret_key:
            # Fallback simulated response
            return {
                "success": True,
                "order_id": f"SIM_ALPACA_{order.ticker}_{order.shares}",
                "status": "FILLED_IN_SIMULATOR",
                "ticker": order.ticker,
                "shares": order.shares,
                "side": order.side.value,
                "notional": round(notional, 2)
            }

        headers = {
            "APCA-API-KEY-ID": self.api_key,
            "APCA-API-SECRET-KEY": self.secret_key,
            "Content-Type": "application/json"
        }
        payload = {
            "symbol": order.ticker,
            "qty": order.shares,
            "side": order.side.value.lower(),
            "type": "market",
            "time_in_force": "day"
        }
        try:
            res = requests.post(f"{self.base_url}/v2/orders", json=payload, headers=headers, timeout=5)
            if res.status_code in [200, 201]:
                return {"success": True, "data": res.json()}
            return {"success": False, "reason": res.text}
        except Exception as e:
            return {"success": False, "reason": str(e)}
