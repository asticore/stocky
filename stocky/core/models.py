from datetime import date, datetime
from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

class SignalType(str, Enum):
    STRONG_BUY = "STRONG_BUY"
    BUY = "BUY"
    NEUTRAL = "NEUTRAL"
    UNDERWEIGHT = "UNDERWEIGHT"
    STRONG_SELL = "STRONG_SELL"

class TradeSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"

class FactorWeightsModel(BaseModel):
    politician: float = Field(default=0.20, ge=0.0, le=1.0)
    valuation: float = Field(default=0.15, ge=0.0, le=1.0)
    macro: float = Field(default=0.10, ge=0.0, le=1.0)
    sentiment: float = Field(default=0.10, ge=0.0, le=1.0)
    supply: float = Field(default=0.10, ge=0.0, le=1.0)
    seasonality: float = Field(default=0.05, ge=0.0, le=1.0)
    geopolitical_flow: float = Field(default=0.10, ge=0.0, le=1.0)
    alternative_data: float = Field(default=0.10, ge=0.0, le=1.0)
    intraday_flow: float = Field(default=0.10, ge=0.0, le=1.0)

class PoliticianTrade(BaseModel):
    filing_id: str
    politician: str
    chamber: str  # House or Senate
    state: Optional[str] = None
    committee: Optional[str] = None
    ticker: str
    transaction_type: str  # Purchase, Sale, Exchange
    amount_range: str
    estimated_amount: float
    transaction_date: date
    filing_date: date
    disclosure_lag_days: int

class FactorBreakdown(BaseModel):
    ticker: str
    factor_politician: float
    factor_macro: float
    factor_sentiment: float
    factor_supply: float
    factor_seasonality: float
    factor_valuation: float
    factor_geopolitical_flow: float = 0.0
    factor_alternative_data: float = 0.0
    factor_intraday_flow: float = 0.0
    composite_score: float
    signal: SignalType
    details: Dict[str, Any] = Field(default_factory=dict)

class OrderRequest(BaseModel):
    ticker: str
    shares: int
    side: TradeSide
    limit_price: Optional[float] = None

class PositionModel(BaseModel):
    ticker: str
    shares: int
    avg_cost: float
    current_price: float
    unrealized_pnl: float
    market_value: float
    asset_type: str = "EQUITY" # EQUITY or COMMODITY
    sector: Optional[str] = "General"

class PortfolioSummary(BaseModel):
    cash: float
    settled_cash: float = 0.0
    unsettled_cash: float = 0.0
    total_market_value: float
    total_equity: float
    realized_pnl: float
    unrealized_pnl: float
    positions: List[PositionModel]
