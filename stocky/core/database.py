import sqlite3
import duckdb
from stocky.core.config import settings

def get_duckdb_connection():
    """Returns a DuckDB connection for analytical factor queries."""
    conn = duckdb.connect(str(settings.duckdb_path))
    init_duckdb_schema(conn)
    return conn

def init_duckdb_schema(conn: duckdb.DuckDBPyConnection):
    """Initializes tables for factor metrics and raw ticks."""
    conn.execute("""
    CREATE TABLE IF NOT EXISTS factor_scores (
        ticker VARCHAR,
        calculated_at TIMESTAMP,
        factor_politician DOUBLE,
        factor_macro DOUBLE,
        factor_sentiment DOUBLE,
        factor_supply DOUBLE,
        factor_seasonality DOUBLE,
        factor_valuation DOUBLE,
        composite_score DOUBLE,
        signal VARCHAR,
        PRIMARY KEY (ticker, calculated_at)
    );
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS congress_trades (
        filing_id VARCHAR PRIMARY KEY,
        politician VARCHAR,
        chamber VARCHAR,
        state VARCHAR,
        committee VARCHAR,
        ticker VARCHAR,
        transaction_type VARCHAR,
        amount_range VARCHAR,
        estimated_amount DOUBLE,
        transaction_date DATE,
        filing_date DATE,
        disclosure_lag_days INTEGER
    );
    """)

def get_sqlite_connection():
    """Returns a SQLite connection for paper broker ledger and orders."""
    conn = sqlite3.connect(str(settings.sqlite_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    init_sqlite_schema(conn)
    return conn

def init_sqlite_schema(conn: sqlite3.Connection):
    """Initializes transactional tables for portfolio, orders, and trade fills."""
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS portfolio (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        cash DOUBLE NOT NULL,
        realized_pnl DOUBLE DEFAULT 0.0,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS positions (
        ticker TEXT PRIMARY KEY,
        shares INTEGER NOT NULL,
        avg_cost DOUBLE NOT NULL,
        current_price DOUBLE NOT NULL,
        unrealized_pnl DOUBLE NOT NULL,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS trades (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ticker TEXT NOT NULL,
        side TEXT NOT NULL,
        shares INTEGER NOT NULL,
        price DOUBLE NOT NULL,
        slippage DOUBLE NOT NULL,
        commission DOUBLE NOT NULL,
        total_cost DOUBLE NOT NULL,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS equity_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        total_equity DOUBLE NOT NULL,
        cash DOUBLE NOT NULL,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    conn.commit()
