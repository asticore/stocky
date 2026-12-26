import pytest
import sqlite3
from stocky.simulation.settlement import SettlementEngine

def test_settlement_engine():
    conn = sqlite3.connect(":memory:")
    engine = SettlementEngine(settlement_days=2)

    # Schedule $5,000 in T+2 settlement
    release_date = engine.schedule_settlement(conn, 5000.0)
    pending = engine.get_pending_unsettled_total(conn)
    assert pending == 5000.0

    # Since release_date is 2 days in the future, matured should be 0 today
    matured = engine.process_matured_settlements(conn)
    assert matured == 0.0
