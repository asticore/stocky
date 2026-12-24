import pytest
from stocky.alerts.dispatcher import AlertDispatcher
from stocky.execution.circuit_breaker import CircuitBreaker

def test_alert_dispatcher_format():
    dispatcher = AlertDispatcher()
    res = dispatcher.dispatch_signal_alert(
        ticker="NVDA", signal="STRONG_BUY", composite_score=85.0,
        daily_velocity_pct=3.5, target_exit=130.0, stop_loss=110.0, thesis="Strong test alpha"
    )
    # macOS notification should attempt execution
    assert "macos" in res
    assert "discord" in res
    assert "telegram" in res

def test_circuit_breaker_limits():
    cb = CircuitBreaker(max_daily_loss=1000.0, max_order_notional=15000.0)

    # Order exceeding $15k limit
    passed, msg = cb.validate_order(notional_value=20000.0)
    assert passed is False
    assert "exceeds max order limit" in msg

    # Order within limits
    passed, msg = cb.validate_order(notional_value=5000.0)
    assert passed is True

    # Realize $1,200 loss -> trips circuit breaker
    cb.record_loss(1200.0)
    assert cb.is_tripped is True
    passed, msg = cb.validate_order(notional_value=1000.0)
    assert passed is False
    assert "CIRCUIT BREAKER TRIPPED" in msg
