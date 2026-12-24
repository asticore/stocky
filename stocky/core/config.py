import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

BASE_DIR = Path(__file__).resolve().parent.parent.parent

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    stocky_env: str = Field(default="development", alias="STOCKY_ENV")
    data_dir: Path = Field(default=BASE_DIR / "data", alias="DATA_DIR")
    duckdb_path: Path = Field(default=BASE_DIR / "data" / "duckdb" / "stocky.duckdb", alias="DUCKDB_PATH")
    sqlite_path: Path = Field(default=BASE_DIR / "data" / "sqlite" / "simulation.db", alias="SQLITE_PATH")
    
    # API Keys
    fred_api_key: str = Field(default="", alias="FRED_API_KEY")
    quiver_api_token: str = Field(default="", alias="QUIVER_API_TOKEN")
    
    # Watchlist
    default_watchlist: str = Field(
        default="AAPL,MSFT,NVDA,AMZN,GOOGL,META,TSLA,LMT,RTX,XOM,JPM,UNH",
        alias="DEFAULT_WATCHLIST"
    )
    
    # Simulation defaults
    initial_paper_cash: float = Field(default=100000.0, alias="INITIAL_PAPER_CASH")
    default_slippage_bps: float = Field(default=5.0, alias="DEFAULT_SLIPPAGE_BPS")
    default_commission: float = Field(default=0.0, alias="DEFAULT_COMMISSION")
    
    # Default Factor Weights
    weight_politician: float = 0.25
    weight_valuation: float = 0.20
    weight_macro: float = 0.15
    weight_sentiment: float = 0.15
    weight_supply: float = 0.15
    weight_seasonality: float = 0.10

settings = Settings()

# Ensure directories exist
settings.data_dir.mkdir(parents=True, exist_ok=True)
settings.duckdb_path.parent.mkdir(parents=True, exist_ok=True)
settings.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
