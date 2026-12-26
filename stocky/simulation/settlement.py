from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple
import sqlite3

class SettlementEngine:
    """
    Simulates clearing house settlement delays (T+1 / T+2).
    Tracks unsettled cash locks upon sale to model realistic capital turnover.
    """
    def __init__(self, settlement_days: int = 2):
        self.settlement_days = settlement_days

    def schedule_settlement(self, conn: sqlite3.Connection, amount: float) -> datetime:
        """Records an unsettled transaction and returns clearing timestamp."""
        release_date = datetime.now() + timedelta(days=self.settlement_days)
        cursor = conn.cursor()
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS unsettled_funds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amount DOUBLE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            release_at TIMESTAMP NOT NULL,
            settled INTEGER DEFAULT 0
        );
        """)
        cursor.execute(
            "INSERT INTO unsettled_funds (amount, release_at) VALUES (?, ?)",
            (amount, release_date)
        )
        conn.commit()
        return release_date

    def process_matured_settlements(self, conn: sqlite3.Connection) -> float:
        """Releases all settled cash where release_at <= now, returns total unlocked cash."""
        cursor = conn.cursor()
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS unsettled_funds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amount DOUBLE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            release_at TIMESTAMP NOT NULL,
            settled INTEGER DEFAULT 0
        );
        """)
        now = datetime.now()
        cursor.execute("SELECT id, amount FROM unsettled_funds WHERE release_at <= ? AND settled = 0", (now,))
        matured = cursor.fetchall()
        
        total_unlocked = sum(r[1] for r in matured)
        for r in matured:
            cursor.execute("UPDATE unsettled_funds SET settled = 1 WHERE id = ?", (r[0],))
        
        conn.commit()
        return total_unlocked

    def get_pending_unsettled_total(self, conn: sqlite3.Connection) -> float:
        """Returns total dollar amount currently locked in T+2 clearing."""
        cursor = conn.cursor()
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS unsettled_funds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amount DOUBLE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            release_at TIMESTAMP NOT NULL,
            settled INTEGER DEFAULT 0
        );
        """)
        cursor.execute("SELECT SUM(amount) FROM unsettled_funds WHERE settled = 0")
        res = cursor.fetchone()
        return float(res[0] or 0.0)
