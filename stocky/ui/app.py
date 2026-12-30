import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

from stocky.core.config import settings
from stocky.core.models import FactorWeightsModel, FactorBreakdown, SignalType, OrderRequest, TradeSide
from stocky.factors.composite_engine import CompositeFactorEngine
from stocky.factors.geopolitical_flow import GeopoliticalFlowEngine
from stocky.factors.alternative_data import AlternativeDataFactor
from stocky.factors.intraday_flow import IntradayFlowFactor
from stocky.factors.institutional_flow import InstitutionalFlowFactor
from stocky.factors.options_flow import OptionsFlowFactor
from stocky.factors.short_squeeze import ShortSqueezeFactor
from stocky.factors.velocity_optimizer import CapitalVelocityOptimizer
from stocky.factors.structural_weakness import BigShortAnomalyDetector
from stocky.factors.economy_collapse import EconomicCollapseAnalyzer
from stocky.ingestion.congress_tracker import CongressTracker
from stocky.simulation.portfolio_optimizer import PortfolioDiversifier
from stocky.simulation.capital_tiers import CapitalProgressionEngine
from stocky.simulation.broker import PaperBroker, COMMODITY_MAP
from stocky.core.ai_bridge import AIBridge
from stocky.core.extensions import ExtensionRegistry
from stocky.learning.trade_learner import TradeLearner
from stocky.learning.ai_reflector import AIReflector
from stocky.risk.monte_carlo import MonteCarloStressTester
from stocky.execution.live_broker import AlpacaLiveBroker
from stocky.alerts.dispatcher import AlertDispatcher
from stocky.evaluation.forward_test import ForwardTester

# Page configuration
st.set_page_config(
    page_title="Stocky // Quantitative Trading Terminal",
    layout="wide",
    page_icon="⚡",
    initial_sidebar_state="expanded"
)

# Dark Bloomberg Terminal CSS
st.markdown("""
<style>
    .stApp { background-color: #0b0e14; color: #e5e7eb; }
    section[data-testid="stSidebar"] { background-color: #111620; border-right: 1px solid #1f2937; }
    .stMetric { background-color: #131924; border: 1px solid #263042; border-radius: 6px; padding: 12px; }
    .stMetric label { color: #f59e0b !important; font-size: 0.8rem !important; text-transform: uppercase; letter-spacing: 0.04em; }
    .stMetric [data-testid="stMetricValue"] { color: #38bdf8 !important; font-family: 'SF Mono', 'Courier New', monospace; font-size: 1.45rem !important; }
    .terminal-header { background: linear-gradient(90deg, #161e2e 0%, #111827 100%); padding: 12px 18px; border-left: 4px solid #f59e0b; border-radius: 4px; margin-bottom: 14px; }
    .stTabs [data-baseweb="tab-list"] { gap: 6px; }
    .stTabs [data-baseweb="tab"] { background-color: #131924; border: 1px solid #263042; border-radius: 4px; padding: 6px 12px; color: #cbd5e1; }
    .stTabs [aria-selected="true"] { background-color: #1e293b !important; border-color: #f59e0b !important; color: #f59e0b !important; }
</style>
""", unsafe_allow_html=True)

DARK_LAYOUT = dict(
    template="plotly_dark",
    paper_bgcolor="#0b0e14",
    plot_bgcolor="#131924",
    font=dict(color="#e5e7eb")
)

# Singletons
@st.cache_resource
def get_broker(): return PaperBroker()
@st.cache_resource
def get_geo_engine(): return GeopoliticalFlowEngine()
@st.cache_resource
def get_alt_factor(): return AlternativeDataFactor()
@st.cache_resource
def get_intraday_factor(): return IntradayFlowFactor()
@st.cache_resource
def get_inst_factor(): return InstitutionalFlowFactor()
@st.cache_resource
def get_options_factor(): return OptionsFlowFactor()
@st.cache_resource
def get_squeeze_factor(): return ShortSqueezeFactor()
@st.cache_resource
def get_congress_tracker(): return CongressTracker()
@st.cache_resource
def get_ai_bridge(): return AIBridge()
@st.cache_resource
def get_trade_learner(): return TradeLearner()
@st.cache_resource
def get_ai_reflector(): return AIReflector()
@st.cache_resource
def get_monte_carlo(): return MonteCarloStressTester(paths=10000, days=30)
@st.cache_resource
def get_live_broker(): return AlpacaLiveBroker(is_paper=True)
@st.cache_resource
def get_alert_dispatcher(): return AlertDispatcher()
@st.cache_resource
def get_big_short(): return BigShortAnomalyDetector()
@st.cache_resource
def get_collapse_analyzer(): return EconomicCollapseAnalyzer()
@st.cache_resource
def get_capital_tiers(): return CapitalProgressionEngine()
@st.cache_resource
def get_extensions(): return ExtensionRegistry()
@st.cache_resource
def get_forward_tester(): return ForwardTester()

broker = get_broker()
geo_engine = get_geo_engine()
alt_factor = get_alt_factor()
intraday_factor = get_intraday_factor()
inst_factor = get_inst_factor()
options_factor = get_options_factor()
squeeze_factor = get_squeeze_factor()
congress_tracker = get_congress_tracker()
diversifier = PortfolioDiversifier(max_sector_allocation=0.25)
ai_bridge = get_ai_bridge()
trade_learner = get_trade_learner()
ai_reflector = get_ai_reflector()
monte_carlo = get_monte_carlo()
live_broker = get_live_broker()
alert_dispatcher = get_alert_dispatcher()
big_short = get_big_short()
collapse_analyzer = get_collapse_analyzer()
capital_tiers = get_capital_tiers()
extensions = get_extensions()
fund = get_forward_tester()

if "active_weights" not in st.session_state:
    st.session_state.active_weights = FactorWeightsModel()

# Instant snapshot dataset so UI loads in <1s without blocking on Yahoo/Reddit rate limits
SNAPSHOT_DATA = {
    "NVDA":  {"sector": "Technology",  "price": 138.40, "pol": 0.82, "geo": -0.15, "val": 0.42, "alt": 0.55, "day": 0.68, "mac": 0.15, "sen": 0.72, "sup": 0.60, "sea": 0.45},
    "LMT":   {"sector": "Defense",     "price": 524.10, "pol": 0.76, "geo":  0.84, "val": 0.58, "alt": 0.25, "day": 0.35, "mac": 0.22, "sen": 0.30, "sup": 0.40, "sea": 0.32},
    "XOM":   {"sector": "Energy",      "price": 119.85, "pol": 0.64, "geo":  0.88, "val": 0.66, "alt": 0.18, "day": 0.42, "mac": 0.35, "sen": 0.25, "sup": 0.75, "sea": 0.28},
    "RTX":   {"sector": "Defense",     "price": 122.30, "pol": 0.61, "geo":  0.80, "val": 0.48, "alt": 0.20, "day": 0.28, "mac": 0.18, "sen": 0.22, "sup": 0.38, "sea": 0.30},
    "MSFT":  {"sector": "Technology",  "price": 428.50, "pol": 0.54, "geo": -0.10, "val": 0.52, "alt": 0.40, "day": 0.45, "mac": 0.12, "sen": 0.48, "sup": 0.45, "sea": 0.38},
    "AMZN":  {"sector": "Consumer",    "price": 209.75, "pol": 0.38, "geo": -0.35, "val": 0.55, "alt": 0.68, "day": 0.52, "mac": 0.05, "sen": 0.50, "sup": 0.20, "sea": 0.48},
    "JPM":   {"sector": "Financials",  "price": 241.20, "pol": 0.44, "geo":  0.10, "val": 0.62, "alt": 0.30, "day": 0.30, "mac": 0.48, "sen": 0.28, "sup": 0.15, "sea": 0.25},
    "AAPL":  {"sector": "Technology",  "price": 232.90, "pol": 0.15, "geo": -0.25, "val": 0.35, "alt": 0.32, "day": 0.38, "mac": 0.08, "sen": 0.42, "sup": 0.30, "sea": 0.40},
    "GOOGL": {"sector": "Technology",  "price": 178.60, "pol": 0.32, "geo": -0.12, "val": 0.60, "alt": 0.36, "day": 0.25, "mac": 0.10, "sen": 0.35, "sup": 0.25, "sea": 0.34},
    "UNH":   {"sector": "Healthcare",  "price": 589.40, "pol": 0.40, "geo":  0.05, "val": 0.56, "alt": 0.22, "day": 0.18, "mac": 0.20, "sen": 0.15, "sup": 0.10, "sea": 0.22},
    "META":  {"sector": "Technology",  "price": 585.10, "pol": 0.10, "geo": -0.15, "val": 0.46, "alt": 0.44, "day": 0.50, "mac": 0.06, "sen": 0.55, "sup": 0.20, "sea": 0.36},
    "TSLA":  {"sector": "Automotive",  "price": 342.80, "pol": -0.45, "geo": -0.48, "val": -0.35, "alt": 0.38, "day": 0.62, "mac": -0.22, "sen": 0.65, "sup": -0.30, "sea": 0.20},
    "CL=F":  {"sector": "Commodities", "price": 74.60,  "pol": 0.25, "geo":  0.92, "val": 0.30, "alt": 0.15, "day": 0.48, "mac": 0.40, "sen": 0.45, "sup": 0.85, "sea": 0.25},
    "GC=F":  {"sector": "Commodities", "price": 2685.00,"pol": 0.30, "geo":  0.86, "val": 0.40, "alt": 0.20, "day": 0.32, "mac": 0.55, "sen": 0.50, "sup": 0.50, "sea": 0.35},
}

def build_fast_evaluations(ticker_list, weights_model: FactorWeightsModel, horizon: str):
    """Fast local scoring using snapshot matrix so UI updates instantaneously on slider drag."""
    rows = []
    for tk in ticker_list:
        s = SNAPSHOT_DATA.get(tk, {"sector": "General", "price": 100.0, "pol": 0.05, "geo": 0.0, "val": 0.2, "alt": 0.1, "day": 0.15, "mac": 0.05, "sen": 0.1, "sup": 0.05, "sea": 0.1})
        rows.append({
            "ticker": tk, "sector": s["sector"], "price": s["price"],
            "factor_politician": s["pol"], "factor_geopolitical_flow": s["geo"],
            "factor_valuation": s["val"], "factor_alternative_data": s["alt"],
            "factor_intraday_flow": s["day"], "factor_macro": s["mac"],
            "factor_sentiment": s["sen"], "factor_supply": s["sup"], "factor_seasonality": s["sea"]
        })
    df = pd.DataFrame(rows)
    if df.empty:
        return []

    fw = {
        "factor_politician": weights_model.politician,
        "factor_geopolitical_flow": weights_model.geopolitical_flow,
        "factor_valuation": weights_model.valuation,
        "factor_alternative_data": weights_model.alternative_data,
        "factor_intraday_flow": weights_model.intraday_flow,
        "factor_macro": weights_model.macro,
        "factor_sentiment": weights_model.sentiment,
        "factor_supply": weights_model.supply,
        "factor_seasonality": weights_model.seasonality,
    }
    if horizon == "DAY_TRADE":
        fw["factor_intraday_flow"] *= 2.0
        fw["factor_sentiment"] *= 1.5
        fw["factor_valuation"] *= 0.5
    else:
        fw["factor_valuation"] *= 2.0
        fw["factor_macro"] *= 1.5
        fw["factor_intraday_flow"] *= 0.2

    total_w = sum(fw.values()) or 1.0
    norm_w = {k: v / total_w for k, v in fw.items()}

    df["composite_score"] = 0.0
    for f_name, w in norm_w.items():
        if len(df) > 1 and df[f_name].std() > 1e-6:
            rank = df[f_name].rank(pct=True)
        else:
            rank = (df[f_name] + 1.0) / 2.0
        df["composite_score"] += rank * w * 100.0
    df["composite_score"] = df["composite_score"].clip(0.0, 100.0).round(1)

    results = []
    for _, r in df.iterrows():
        sc = float(r["composite_score"])
        sig = (
            SignalType.STRONG_BUY if sc >= 75 else
            SignalType.BUY if sc >= 60 else
            SignalType.NEUTRAL if sc >= 40 else
            SignalType.UNDERWEIGHT if sc >= 25 else SignalType.STRONG_SELL
        )
        # Dynamic target gain & hold window scaled by score and horizon
        gain_pct = round((sc / 10.0) * (1.2 if horizon == "DAY_TRADE" else 3.8), 1)
        hold_days = 1 if (horizon == "DAY_TRADE" and sc >= 70) else (2 if horizon == "DAY_TRADE" else 14)
        vel = CapitalVelocityOptimizer.evaluate_payout_velocity(
            ticker=r["ticker"], current_price=r["price"],
            expected_gain_pct=gain_pct, expected_holding_days=hold_days,
            win_confidence=min(0.92, max(0.45, sc / 100.0)), mode=horizon
        )
        results.append(FactorBreakdown(
            ticker=r["ticker"],
            factor_politician=float(r["factor_politician"]),
            factor_macro=float(r["factor_macro"]),
            factor_sentiment=float(r["factor_sentiment"]),
            factor_supply=float(r["factor_supply"]),
            factor_seasonality=float(r["factor_seasonality"]),
            factor_valuation=float(r["factor_valuation"]),
            factor_geopolitical_flow=float(r["factor_geopolitical_flow"]),
            factor_alternative_data=float(r["factor_alternative_data"]),
            factor_intraday_flow=float(r["factor_intraday_flow"]),
            composite_score=sc,
            signal=sig,
            details={"sector": r["sector"], "price": r["price"], "velocity": vel}
        ))
    results.sort(key=lambda x: x.composite_score, reverse=True)
    return results

# ================= SIDEBAR =================
st.sidebar.markdown("### 🖥️ STOCKY TERMINAL")
data_mode = st.sidebar.radio(
    "📡 Data Feed Mode",
    options=["FAST_SNAPSHOT", "LIVE_FEEDS"],
    format_func=lambda x: "⚡ Instant Snapshot (Fast UI)" if x == "FAST_SNAPSHOT" else "🌐 Live Feeds (Yahoo / Reddit)"
)
horizon_mode = st.sidebar.radio(
    "🎯 Trading Horizon",
    options=["DAY_TRADE", "LONG_TERM"],
    format_func=lambda x: "⚡ Day Trading (Intraday & Swing)" if x == "DAY_TRADE" else "⏳ Long Term (Position & DCF)"
)
user_capital_override = st.sidebar.number_input(
    "💰 Active Bet Capital ($ for Tier Gating)",
    min_value=100.0, max_value=10000000.0, value=1500.0, step=500.0
)

st.sidebar.divider()
st.sidebar.markdown("### 🎛️ Factor Weights (Inputs)")
w_pol = st.sidebar.slider("🏛️ Politician Alpha", 0.0, 1.0, float(st.session_state.active_weights.politician), 0.05)
w_geo = st.sidebar.slider("🌍 Geopolitical War Flow", 0.0, 1.0, float(st.session_state.active_weights.geopolitical_flow), 0.05)
w_val = st.sidebar.slider("💎 Fundamental Valuation (DCF)", 0.0, 1.0, float(st.session_state.active_weights.valuation), 0.05)
w_alt = st.sidebar.slider("🛰️ Satellite / Spend / Alt Data", 0.0, 1.0, float(st.session_state.active_weights.alternative_data), 0.05)
w_day = st.sidebar.slider("⏱️ Intraday EOD Ramp Flow", 0.0, 1.0, float(st.session_state.active_weights.intraday_flow), 0.05)
w_mac = st.sidebar.slider("🌐 Macro (DXY / 10Y Rates)", 0.0, 1.0, float(st.session_state.active_weights.macro), 0.05)
w_sen = st.sidebar.slider("💬 Social Sentiment (X / Reddit)", 0.0, 1.0, float(st.session_state.active_weights.sentiment), 0.05)
w_sup = st.sidebar.slider("📦 Supply Chain & Commodities", 0.0, 1.0, float(st.session_state.active_weights.supply), 0.05)
w_sea = st.sidebar.slider("📅 Seasonality", 0.0, 1.0, float(st.session_state.active_weights.seasonality), 0.05)

weights = FactorWeightsModel(
    politician=w_pol, geopolitical_flow=w_geo, valuation=w_val,
    alternative_data=w_alt, intraday_flow=w_day, macro=w_mac,
    sentiment=w_sen, supply=w_sup, seasonality=w_sea
)
st.session_state.active_weights = weights

st.sidebar.divider()
watchlist_raw = st.sidebar.text_area(
    "Watchlist (Equities & Commodities)",
    value="NVDA,LMT,XOM,RTX,MSFT,AMZN,JPM,AAPL,GOOGL,UNH,META,TSLA,CL=F,GC=F",
    height=75
)
tickers = [t.strip().upper() for t in watchlist_raw.split(",") if t.strip()]

# ================= HEADER & TOP KPIs =================
mode_label = "INSTANT SNAPSHOT" if data_mode == "FAST_SNAPSHOT" else "LIVE NETWORK FEEDS"
st.markdown(f"""
<div class="terminal-header">
    <span style="color:#f59e0b; font-weight:bold; font-size:1.35rem;">STOCKY // BLOOMBERG-STYLE QUANTITATIVE TERMINAL</span>
    <span style="float:right; color:#9ca3af; font-size:0.85rem; padding-top:4px;">MODE: {mode_label} | HORIZON: {horizon_mode} | SETTLEMENT: T+2</span>
</div>
""", unsafe_allow_html=True)

portfolio = broker.get_portfolio()
m1, m2, m3, m4, m5, m6 = st.columns(6)
m1.metric("Total Equity", f"${portfolio.total_equity:,.2f}")
m2.metric("Settled Cash", f"${portfolio.settled_cash:,.2f}")
m3.metric("T+2 In Clearing", f"${portfolio.unsettled_cash:,.2f}")
m4.metric("Market Value", f"${portfolio.total_market_value:,.2f}")
m5.metric("Unrealized P&L", f"${portfolio.unrealized_pnl:,.2f}", delta=f"{portfolio.unrealized_pnl:,.2f}")
m6.metric("Realized P&L", f"${portfolio.realized_pnl:,.2f}")

# Run Screener
@st.cache_data(ttl=300)
def run_live_screener(ticker_tuple, w_dict, h_mode):
    engine = CompositeFactorEngine(weights=FactorWeightsModel(**w_dict))
    return engine.evaluate_universe(list(ticker_tuple), horizon=h_mode)

if data_mode == "FAST_SNAPSHOT":
    evaluations = build_fast_evaluations(tickers, weights, horizon_mode)
else:
    with st.spinner("Pulling live feeds across watchlist..."):
        evaluations = run_live_screener(tuple(tickers), weights.model_dump(), horizon_mode)

# ================= MAIN TABS =================
tabs = st.tabs([
    "📊 Screener & Flow",
    "⚡ Velocity & When to Sell",
    "🎯 Big Short & Insurance",
    "📉 Economy Collapse (USSR/Fiat)",
    "📈 Capital Tiers & Asset Builder",
    "🏛️ Politician Trades",
    "🌍 War & Macro Flow",
    "🛰️ Alt Data, GEX & Squeeze",
    "🧠 AI Self-Learning",
    "🎲 Monte Carlo Risk",
    "🎮 Paper Broker & T+2",
    "🧩 Skills, LLMs & MCPs",
    "🧪 Fund & Self-Test"
])

# ---------------- TAB 1: Screener & Bloomberg Input->Output Flow ----------------
with tabs[0]:
    st.subheader("Multi-Factor Ranked Screener")
    if evaluations:
        records = []
        for e in evaluations:
            v_data = e.details.get("velocity", {})
            records.append({
                "Ticker": e.ticker,
                "Price": f"${e.details.get('price', 0.0):,.2f}",
                "Score": e.composite_score,
                "Signal": e.signal.value,
                "Politician": e.factor_politician,
                "War Flow": e.factor_geopolitical_flow,
                "Valuation": e.factor_valuation,
                "Alt Data": e.factor_alternative_data,
                "Intraday": e.factor_intraday_flow,
                "Velocity": f"{v_data.get('daily_velocity_pct', 0.0)}%/day",
                "Sell Target": f"${v_data.get('suggested_exit_target', 0.0):,.2f}",
                "Sector": e.details.get("sector", "")
            })
        df_screen = pd.DataFrame(records)

        def color_badge(val):
            if val == "STRONG_BUY": return "background-color: #065f46; color: #6ee7b7; font-weight: bold"
            if val == "BUY": return "background-color: #047857; color: #a7f3d0"
            if val == "NEUTRAL": return "background-color: #92400e; color: #fde68a"
            if val == "UNDERWEIGHT": return "background-color: #991b1b; color: #fca5a5"
            if val == "STRONG_SELL": return "background-color: #7f1d1d; color: #fecdd3; font-weight: bold"
            return ""

        st.dataframe(df_screen.style.map(color_badge, subset=["Signal"]), width="stretch", hide_index=True)

        st.divider()
        c_left, c_right = st.columns([1.2, 1])

        with c_left:
            st.markdown("#### 🔀 Bloomberg Input → Output Signal Flow")
            top_picks = evaluations[:4]
            flow_labels = [
                "Politician Alpha", "War / Macro Flow", "Valuation (DCF)", "Alt Data & Intraday",
                "Composite Engine",
                *[f"{p.ticker} ({p.signal.value})" for p in top_picks]
            ]
            fig_io = go.Figure(data=[go.Sankey(
                node=dict(
                    pad=14, thickness=18, line=dict(color="#1f2937", width=0.5),
                    label=flow_labels,
                    color=["#f59e0b", "#ef4444", "#38bdf8", "#a855f7", "#eab308", "#10b981", "#10b981", "#34d399", "#34d399"]
                ),
                link=dict(
                    source=[0, 1, 2, 3, 4, 4, 4, 4],
                    target=[4, 4, 4, 4, 5, 6, 7, 8],
                    value=[
                        max(1, int(w_pol * 100)),
                        max(1, int((w_geo + w_mac) * 100)),
                        max(1, int(w_val * 100)),
                        max(1, int((w_alt + w_day + w_sen) * 100)),
                        *[max(10, int(p.composite_score)) for p in top_picks]
                    ]
                )
            )])
            fig_io.update_layout(height=340, margin=dict(l=10, r=10, t=15, b=15), **DARK_LAYOUT)
            st.plotly_chart(fig_io, width="stretch")

        with c_right:
            st.markdown("#### 🎯 Asset Factor Radar")
            pick_ticker = st.selectbox("Inspect Asset", options=df_screen["Ticker"].tolist())
            row = df_screen[df_screen["Ticker"] == pick_ticker].iloc[0]
            cats = ["Politician", "War Flow", "Valuation", "Alt Data", "Intraday"]
            raws = [row["Politician"], row["War Flow"], row["Valuation"], row["Alt Data"], row["Intraday"]]
            norm_r = [(v + 1.0) * 50.0 for v in raws]

            fig_r = go.Figure()
            fig_r.add_trace(go.Scatterpolar(r=norm_r, theta=cats, fill='toself', name=pick_ticker, line=dict(color='#f59e0b', width=2)))
            fig_r.update_layout(
                polar=dict(bgcolor="#131924", radialaxis=dict(visible=True, range=[0, 100], gridcolor="#263042")),
                height=300, margin=dict(l=30, r=30, t=20, b=20), **DARK_LAYOUT
            )
            st.plotly_chart(fig_r, width="stretch")

        # Sector Concentration Meter
        st.divider()
        pos_dicts = [p.model_dump() for p in portfolio.positions]
        weights_map = diversifier.check_sector_allocation(pos_dicts, portfolio.total_equity)
        hhi_report = diversifier.calculate_herfindahl_index(weights_map)
        st.markdown(f"**⚖️ Cross-Market Concentration Risk (HHI)**: `{hhi_report['hhi']}` — {hhi_report['status']} (25% max single-sector cap)")

# ---------------- TAB 2: Compounding Velocity & When to Sell ----------------
with tabs[1]:
    st.subheader("⚡ Capital Compounding Velocity & Payout Window Optimizer")
    st.caption("Compares fast turnover (e.g. 10% in 1 day recycled 3x = +33.1%) vs slow holds (50% in 14 days = 2.93%/day).")

    v_rows = []
    for e in evaluations:
        v = e.details.get("velocity", {})
        if v:
            v_rows.append({
                "Ticker": e.ticker,
                "Price": f"${v.get('current_price', 0.0):,.2f}",
                "Expected Gain": f"+{v.get('expected_gain_pct', 0.0)}%",
                "Payout Window": f"{v.get('payout_window_days', 1)} day(s)",
                "Daily Velocity": f"{v.get('daily_velocity_pct', 0.0)}%/day",
                "Target Exit": f"${v.get('suggested_exit_target', 0.0):,.2f}",
                "Stop Loss": f"${v.get('suggested_stop_loss', 0.0):,.2f}",
                "Sell By Date": v.get("target_sell_date", ""),
                "3-Cycle Compound": v.get("three_cycle_compound_gain", ""),
                "Verdict": v.get("velocity_verdict", "")
            })
    df_v = pd.DataFrame(v_rows)
    st.dataframe(df_v, width="stretch", hide_index=True)

# ---------------- TAB 3: Big Short & Crash Insurance ----------------
with tabs[2]:
    st.subheader("🎯 Steve Eisman / 'Big Short' Structural Weakness & Insurance Hunter")
    st.caption("Finds hidden divergences (rising delinquencies, refi walls, cash-flow/earnings gaps) and suggests short bets or crash insurance — gated by your capital.")

    prog = capital_tiers.evaluate_progression(user_capital_override)
    if not prog["can_buy_insurance"]:
        st.warning(f"🔒 **Capital Gate Active**: Current bet capital is `${user_capital_override:,.0f}` (Tier {prog['tier_number']}). Need at least `$2,500` to unlock inverse ETFs / crash insurance puts, and `$25,000` for direct shorts.")
    else:
        st.success(f"✅ **Hedge & Insurance Unlocked** (Tier {prog['tier_number']}: {prog['tier_name']})")

    anomalies = big_short.scan_anomalies(available_capital=user_capital_override)
    st.dataframe(pd.DataFrame(anomalies), width="stretch", hide_index=True)

# ---------------- TAB 4: Economy Collapse Analyzer (USSR / Fiat) ----------------
with tabs[3]:
    st.subheader("📉 Sovereign & Economic Collapse Analyzer (USSR / Hyperinflation Benchmarks)")
    st.caption("Evaluates currency debasement, debt spirals, and systemic breakdown to protect purchasing power by rotating from paper fiat into real assets.")

    econ_rows = collapse_analyzer.analyze_economies()
    st.dataframe(pd.DataFrame(econ_rows), width="stretch", hide_index=True)

    fig_col = px.bar(
        pd.DataFrame(econ_rows), x="fragility_score", y="economy", orientation="h",
        color="fragility_score", color_continuous_scale=["#10b981", "#f59e0b", "#ef4444"],
        title="Sovereign Fragility Score (0 = Stable, 100 = 1991 USSR Collapse)"
    )
    fig_col.update_layout(height=310, **DARK_LAYOUT)
    st.plotly_chart(fig_col, width="stretch")

    st.markdown("#### 📜 Historical Collapse Playbooks (What Went Worthless vs. What Preserved Wealth)")
    st.dataframe(pd.DataFrame(collapse_analyzer.get_historical_templates()), width="stretch", hide_index=True)

# ---------------- TAB 5: Capital Tiers & Asset Accumulation ----------------
with tabs[4]:
    st.subheader("📈 Capital Progression & Fluctuation-to-Asset Builder")
    st.caption("Overall goal: Leverage market fluctuations trading back and forth to accumulate more real, lasting assets — unlocking advanced strategies only when capital qualifies.")

    prog = capital_tiers.evaluate_progression(user_capital_override)
    p1, p2, p3, p4 = st.columns(4)
    p1.metric("Current Tier", f"Tier {prog['tier_number']}")
    p2.metric("Active Capital", f"${prog['current_capital']:,.2f}")
    p3.metric("Next Milestone", prog["next_tier_name"])
    p4.metric("Needed to Unlock", f"${prog['dollars_to_next_tier']:,.2f}")

    st.progress(int(prog["progress_pct"]) / 100.0, text=f"Progress to {prog['next_tier_name']}: {prog['progress_pct']}%")
    st.info(f"**Development Playbook**: {prog['development_focus']}")

    u_col, l_col = st.columns(2)
    with u_col:
        st.markdown("#### ✅ Unlocked Strategies")
        for s in prog["unlocked_strategies"]:
            st.write(f"- {s}")
    with l_col:
        st.markdown("#### 🔒 Locked Until Higher Capital")
        for s in prog["locked_strategies"]:
            st.write(f"- {s}")

# ---------------- TAB 6: Congressional Insider Trades ----------------
with tabs[5]:
    st.subheader("🏛️ US Congressional Disclosures (STOCK Act Filings)")
    st.caption("House & Senate trades weighted by committee oversight jurisdiction (1.5x boost) and filing lag decay.")

    t_filter = st.selectbox("Filter Ticker", options=["ALL"] + tickers)
    trades = congress_tracker.fetch_trades(ticker=None if t_filter == "ALL" else t_filter)
    if trades:
        t_rows = []
        for t in trades:
            sector_guess = SNAPSHOT_DATA.get(t.ticker, {}).get("sector", "Technology")
            aligned = congress_tracker.check_committee_alignment(t.committee or "", sector_guess)
            t_rows.append({
                "Politician": t.politician,
                "Chamber": t.chamber,
                "State": t.state,
                "Committee": t.committee,
                "Ticker": t.ticker,
                "Action": t.transaction_type,
                "Amount": t.amount_range,
                "Lag": f"{t.disclosure_lag_days}d",
                "Trade Date": str(t.transaction_date),
                "Filed": str(t.filing_date),
                "Oversight Match": "🚨 1.5x Jurisdiction" if aligned else "General"
            })
        st.dataframe(pd.DataFrame(t_rows), width="stretch", hide_index=True)
    else:
        st.info("No filings matching filter.")

# ---------------- TAB 7: Geopolitical War & Flow ----------------
with tabs[6]:
    st.subheader("🌍 Geopolitical War & Causal Flow-on Cascades")
    flow_data = geo_engine.get_flow_tree("middle_east_conflict")
    st.markdown(f"#### 📍 Active Macro Shock: `{flow_data['root_event']}` (Intensity: {flow_data['intensity']*100:.0f}%)")

    c1, c2, c3 = st.columns(3)
    c1.info(f"**Hop 1: Commodity**\n\n{flow_data['hop_1_commodity']['target']}\n\n{flow_data['hop_1_commodity']['impact']}")
    c2.warning(f"**Hop 2: Shipping & Logistics**\n\n{flow_data['hop_2_logistics']['target']}\n\n{flow_data['hop_2_logistics']['impact']}")
    c3.error(f"**Hop 3: Central Bank Rates**\n\n{flow_data['hop_3_monetary']['target']}\n\n{flow_data['hop_3_monetary']['impact']}")

    fig_flow = go.Figure(data=[go.Sankey(
        node=dict(
            pad=15, thickness=20, line=dict(color="#1f2937", width=0.5),
            label=["Middle East War", "Crude Oil (+14%)", "Tanker Shipping (+45%)", "CPI Inflation (+40bps)", "Energy (XOM/CVX)", "Defense (LMT/RTX)", "Gold (GC=F)", "Airlines (DAL/LUV)", "Tech (TSLA/AMZN)"],
            color=["#ef4444", "#f97316", "#eab308", "#e11d48", "#10b981", "#10b981", "#10b981", "#dc2626", "#dc2626"]
        ),
        link=dict(
            source=[0, 0, 1, 1, 2, 3, 3, 3, 3],
            target=[1, 2, 3, 4, 3, 5, 6, 7, 8],
            value=[8, 6, 7, 5, 4, 5, 4, 6, 5]
        )
    )])
    fig_flow.update_layout(title_text="War → Oil → Inflation → Rates → Sector Rotation", height=380, **DARK_LAYOUT)
    st.plotly_chart(fig_flow, width="stretch")

# ---------------- TAB 8: Alt Data, Intraday, Options GEX & Short Squeeze ----------------
with tabs[7]:
    st.subheader("🛰️ Alternative Data, Options GEX, Dark Pools & Short Squeeze Radar")

    top_l, top_r = st.columns(2)
    with top_l:
        st.markdown("#### 🛰️ Satellite Parking Lot, Card Spend & Weather")
        alt_rows = []
        for tk in ["WMT", "COST", "TGT", "AMZN", "TSLA", "XOM"]:
            m = alt_factor.get_ticker_metrics(tk)
            alt_rows.append({
                "Ticker": tk,
                "Parking Lot Fill": f"{m['parking_lot_fill']*100:.1f}%",
                "Card Spend YoY": f"{m['card_spend_growth']*100:.1f}%",
                "Store Openings": f"+{m['new_store_openings']}",
                "Disaster Drag": f"{m['disaster_drag']*100:.1f}%",
                "X Viral": f"{m['x_viral_score']:.2f}"
            })
        st.dataframe(pd.DataFrame(alt_rows), width="stretch", hide_index=True)

    with top_r:
        st.markdown("#### 🏦 Dark Pool Prints & Earnings Drift (PEAD)")
        dp_rows = []
        for tk in ["NVDA", "LMT", "XOM", "AAPL", "TSLA", "DAL"]:
            im = inst_factor.get_institutional_metrics(tk)
            dp_rows.append({
                "Ticker": tk,
                "Dark Pool %": f"{im['dark_pool_pct']*100:.0f}%",
                "Net Blocks": f"${im['block_net_dollars_millions']}M",
                "PEAD Surprise": f"{im['pead_eps_surprise_pct']:+.1f}%",
                "Short Vol": f"{im['short_volume_ratio']*100:.0f}%"
            })
        st.dataframe(pd.DataFrame(dp_rows), width="stretch", hide_index=True)

    st.divider()
    bot_l, bot_r = st.columns(2)
    with bot_l:
        st.markdown("#### 🌊 Options Gamma Exposure (GEX) & Whale Sweeps")
        gex_rows = []
        for tk in ["NVDA", "AAPL", "TSLA", "MSFT", "AMZN"]:
            om = options_factor.get_options_metrics(tk) if data_mode == "LIVE_FEEDS" else {
                "net_gex_millions": 42.0 if tk != "TSLA" else -38.5,
                "gamma_regime": "POSITIVE_GEX" if tk != "TSLA" else "NEGATIVE_GEX",
                "put_call_volume_ratio": 0.54 if tk == "NVDA" else 0.72,
                "unusual_whale_sweep": tk in ["NVDA", "TSLA"],
                "max_pain_price": SNAPSHOT_DATA.get(tk, {}).get("price", 100.0) * 0.98
            }
            gex_rows.append({
                "Ticker": tk,
                "Net GEX": f"${om['net_gex_millions']}M",
                "Regime": om["gamma_regime"],
                "Put/Call": f"{om['put_call_volume_ratio']:.2f}",
                "Whale Sweep": "🐳 OTM CALL" if om["unusual_whale_sweep"] else "None",
                "Max Pain": f"${om['max_pain_price']:.2f}"
            })
        st.dataframe(pd.DataFrame(gex_rows), width="stretch", hide_index=True)

    with bot_r:
        st.markdown("#### 🩳 Short Squeeze & Borrow Scarcity")
        sq_rows = []
        for tk in ["UPST", "CVNA", "GME", "TSLA", "AAPL"]:
            sm = squeeze_factor.get_squeeze_metrics(tk)
            sq_rows.append({
                "Ticker": tk,
                "Short % Float": f"{sm['short_percent_of_float']}%",
                "Days to Cover": f"{sm['days_to_cover']}d",
                "Borrow Fee": f"{sm['cost_to_borrow_pct']}%",
                "Score": f"{sm['squeeze_score']}/100",
                "Alert": sm["squeeze_risk"]
            })
        st.dataframe(pd.DataFrame(sq_rows), width="stretch", hide_index=True)

# ---------------- TAB 9: Self-Learning & AI Post-Mortem ----------------
with tabs[8]:
    st.subheader("🧠 Reinforcement Learning & AI Trade Post-Mortem")
    attr_info = trade_learner.compute_factor_attribution()

    l1, l2, l3 = st.columns(3)
    l1.metric("Closed Trades Analyzed", f"{attr_info['total_closed_trades']}")
    l2.metric("Top Alpha Factor", f"{attr_info['top_alpha_factor']}")
    l3.metric("Worst Drag Factor", f"{attr_info['worst_drag_factor']}")

    attr_df = pd.DataFrame(list(attr_info["attributions"].items()), columns=["Factor", "Realized Alpha"])
    attr_df["Color"] = attr_df["Realized Alpha"].apply(lambda x: "#10b981" if x > 0 else "#ef4444")
    fig_attr = px.bar(attr_df, x="Realized Alpha", y="Factor", orientation="h", color="Color", color_discrete_map="identity", title="Factor Alpha Attribution")
    fig_attr.update_layout(height=320, **DARK_LAYOUT)
    st.plotly_chart(fig_attr, width="stretch")

    a1, a2 = st.columns(2)
    with a1:
        if st.button("🚀 Reinforce Factor Weights Now", width="stretch"):
            reinforced = trade_learner.reinforce_weights(st.session_state.active_weights)
            st.session_state.active_weights = reinforced
            st.success("Weights updated from realized trade alpha!")
            st.json(reinforced.model_dump())
    with a2:
        if st.button("🧠 Run AI Self-Reflection Audit", width="stretch"):
            audit = ai_reflector.run_self_audit(st.session_state.active_weights)
            st.warning(f"**Diagnosis**: {audit['ai_diagnosis']}")
            for act in audit["corrective_actions"]:
                st.write(f"- {act}")

# ---------------- TAB 10: Monte Carlo 10k & Crash Stress-Test ----------------
with tabs[9]:
    st.subheader("🎲 Monte Carlo 10,000-Path Stress Test & Historical Crash Replay")
    mc_res = monte_carlo.run_simulation(current_equity=portfolio.total_equity)

    mc1, mc2, mc3, mc4 = st.columns(4)
    mc1.metric("30d Median Equity", f"${mc_res['median_equity']:,.2f}")
    mc2.metric("95% VaR", f"{mc_res['var_95_pct']}%", delta=f"-{mc_res['var_95_pct']}%")
    mc3.metric("99% CVaR (Tail)", f"{mc_res['cvar_99_pct']}%", delta=f"-{mc_res['cvar_99_pct']}%")
    mc4.metric("Worst Path Drop", f"{mc_res['worst_case_drawdown_pct']}%")

    days_x = list(range(31))
    fig_mc = go.Figure()
    fig_mc.add_trace(go.Scatter(x=days_x, y=mc_res["bands"]["p90"], mode="lines", name="90th Pct (Bull)", line=dict(color="#10b981", dash="dash")))
    fig_mc.add_trace(go.Scatter(x=days_x, y=mc_res["bands"]["p50"], mode="lines", name="50th Pct (Median)", line=dict(color="#38bdf8", width=3)))
    fig_mc.add_trace(go.Scatter(x=days_x, y=mc_res["bands"]["p10"], mode="lines", name="10th Pct (Bear)", line=dict(color="#ef4444", dash="dash")))
    fig_mc.update_layout(title="10,000-Path Equity Fan Chart", xaxis_title="Days", yaxis_title="Equity ($)", height=340, **DARK_LAYOUT)
    st.plotly_chart(fig_mc, width="stretch")

    st.markdown("#### 💥 Historical Crash Survival Matrix")
    st.dataframe(pd.DataFrame(mc_res["historical_scenarios"]), width="stretch", hide_index=True)

# ---------------- TAB 11: Simulation Broker & Commodities ----------------
with tabs[10]:
    st.subheader("🎮 Paper Broker & Commodity Trading (T+2 Clearing)")
    b1, b2 = st.columns([1, 2])
    with b1:
        with st.form("broker_order_form"):
            trade_ticker = st.selectbox("Asset (Stock or Commodity)", options=list(dict.fromkeys(tickers + list(COMMODITY_MAP.keys()))))
            trade_side = st.radio("Side", options=["BUY", "SELL"], horizontal=True)
            trade_shares = st.number_input("Shares / Contracts", min_value=1, max_value=10000, value=10)
            if st.form_submit_button("⚡ Execute Paper Trade", width="stretch"):
                req = OrderRequest(ticker=trade_ticker, shares=trade_shares, side=TradeSide(trade_side))
                res = broker.execute_order(req)
                if res.success:
                    st.success(f"Filled: {trade_side} {trade_shares} {trade_ticker} @ ${res.fill_price:.2f}")
                    st.rerun()
                else:
                    st.error(f"Rejected: {res.reason}")

    with b2:
        st.markdown("#### 💼 Open Positions")
        if portfolio.positions:
            st.dataframe(pd.DataFrame([p.model_dump() for p in portfolio.positions]), width="stretch", hide_index=True)
        else:
            st.info("No open positions. Place a paper trade on the left.")

    st.divider()
    st.markdown(f"**⏳ T+2 Settlement Queue**: Settled Cash `${portfolio.settled_cash:,.2f}` | Locked in T+2 Clearing `${portfolio.unsettled_cash:,.2f}`")

# ---------------- TAB 12: Pluggable Skills, LLMs, MCPs & Alerts ----------------
with tabs[11]:
    st.subheader("🧩 Pluggable Skills, LLMs, MCP Servers & Alerts")
    ext_data = extensions.list_all()

    e1, e2, e3 = st.columns(3)
    with e1:
        st.markdown("#### 🤖 Attached LLMs")
        st.dataframe(pd.DataFrame(ext_data.get("llms", [])), width="stretch", hide_index=True)
        with st.form("add_llm_form"):
            llm_name = st.text_input("LLM Name", placeholder="e.g. DeepSeek R1 Local")
            llm_provider = st.selectbox("Provider", ["ollama", "openai", "anthropic", "gemini", "custom"])
            llm_model = st.text_input("Model ID", placeholder="deepseek-r1:14b")
            llm_url = st.text_input("Endpoint", value="http://localhost:11434/api/generate")
            if st.form_submit_button("➕ Attach LLM"):
                if llm_name and llm_model:
                    extensions.add_llm(llm_name.lower().replace(" ", "-"), llm_name, llm_provider, llm_url, llm_model)
                    st.success(f"Attached {llm_name}")
                    st.rerun()

    with e2:
        st.markdown("#### 🔌 Attached MCP Servers")
        st.dataframe(pd.DataFrame(ext_data.get("mcps", [])), width="stretch", hide_index=True)
        with st.form("add_mcp_form"):
            mcp_name = st.text_input("MCP Name", placeholder="e.g. Polygon Options MCP")
            mcp_transport = st.selectbox("Transport", ["stdio", "sse"])
            mcp_cmd = st.text_input("Command / URL", placeholder="npx -y polygon-mcp")
            if st.form_submit_button("➕ Attach MCP"):
                if mcp_name and mcp_cmd:
                    extensions.add_mcp(mcp_name.lower().replace(" ", "-"), mcp_name, mcp_transport, mcp_cmd, ["custom_tools"])
                    st.success(f"Attached {mcp_name}")
                    st.rerun()

    with e3:
        st.markdown("#### 🧠 Installed Skills")
        st.dataframe(pd.DataFrame(ext_data.get("skills", [])), width="stretch", hide_index=True)
        with st.form("add_skill_form"):
            sk_name = st.text_input("Skill Name", placeholder="e.g. Housing Delinquency Radar")
            sk_trigger = st.text_input("Trigger / Rule", placeholder="Alert when 90d defaults > 6%")
            if st.form_submit_button("➕ Add Skill"):
                if sk_name and sk_trigger:
                    extensions.add_skill(sk_name.lower().replace(" ", "-"), sk_name, sk_trigger)
                    st.success(f"Added skill {sk_name}")
                    st.rerun()

    st.divider()
    col_ai, col_exec = st.columns(2)
    with col_ai:
        st.markdown("#### 🧠 AI Trade Thesis Generator")
        ai_ticker = st.selectbox("Select Asset", options=tickers)
        if st.button("Generate AI Trade Thesis", width="stretch"):
            match = next((e for e in evaluations if e.ticker == ai_ticker), None)
            payload = match.model_dump() if match else {"composite_score": 65.0}
            thesis = ai_bridge.generate_trade_thesis(ai_ticker, payload, horizon=horizon_mode)
            st.markdown(f"**Action**: `{thesis['ai_action']}` | **Confidence**: `{thesis['confidence_score']*100:.0f}%` | **Size**: `{thesis['recommended_allocation_pct']}%`")
            st.info(thesis["thesis"])

    with col_exec:
        st.markdown("#### 🔌 Live Alpaca Bridge & Multi-Channel Alerts")
        acc = live_broker.get_account_status()
        st.write(f"**Alpaca Status**: `{acc['status']}` | **Mode**: `{acc.get('mode', 'PAPER_SANDBOX')}` | **Circuit Breaker**: `$1,000/day`")
        alert_tk = st.selectbox("Test Alert Asset", options=["NVDA", "LMT", "XOM", "CL=F"])
        if st.button("🚀 Send Test Alert (macOS / Discord / Telegram)", width="stretch"):
            d_res = alert_dispatcher.dispatch_signal_alert(
                ticker=alert_tk, signal="STRONG_BUY", composite_score=87.2,
                daily_velocity_pct=4.4, target_exit=148.0, stop_loss=131.0,
                thesis="Politician alpha + geopolitical tailwind + high compounding velocity."
            )
            st.success(f"Dispatched → macOS: {d_res['macos']} | Discord: {d_res['discord']} | Telegram: {d_res['telegram']}")

# ---------------- TAB 13: Fund & Methodology Self-Test ----------------
with tabs[12]:
    st.subheader("🧪 Demo Fund & Methodology Self-Test")
    st.caption("Logs predictions before the outcome is known, invests demo money with the $30 fee per trade, settles against real prices, and grades whether the methodology actually has an edge.")

    f_sum = fund.fund_summary()
    f1, f2, f3, f4, f5 = st.columns(5)
    f1.metric("Start Cash", f"${f_sum['start_cash']:,.2f}")
    f2.metric("Demo Cash", f"${f_sum['cash']:,.2f}")
    f3.metric("Invested (Cost)", f"${f_sum['invested_at_cost']:,.2f}")
    f4.metric("Realised Net P&L", f"${f_sum['realised_net_pnl']:,.2f}")
    f5.metric("Fund Return", f"{f_sum['return_pct']}%")

    rep = fund.report()
    verdict = rep.get("verdict", "")
    if verdict.startswith("EDGE SHOWN"):
        st.success(f"**Verdict**: {verdict}")
    elif verdict.startswith("NOT ENOUGH DATA"):
        st.info(f"**Verdict**: {verdict}")
    else:
        st.warning(f"**Verdict**: {verdict}")

    ft_left, ft_right = st.columns([1, 1.5])
    with ft_left:
        st.markdown("#### 📝 Open Prediction (Invest Demo Money)")
        with st.form("forward_open_form"):
            ft_ticker = st.selectbox("Ticker", options=tickers, key="ft_tk")
            ft_dir = st.radio("Direction", options=["UP", "DOWN"], horizontal=True, key="ft_dir")
            ft_price = st.number_input("Entry Price ($)", min_value=0.01, value=float(SNAPSHOT_DATA.get("NVDA", {}).get("price", 100.0)), step=1.0)
            ft_stake = st.number_input("Demo Stake ($)", min_value=50.0, max_value=100000.0, value=500.0, step=50.0)
            ft_exp = st.number_input("Expected Move (%)", value=8.0, step=0.5)
            ft_like = st.slider("Claimed Likelihood", 0.1, 0.99, 0.70, 0.05)
            ft_days = st.number_input("Horizon (Days)", min_value=1, max_value=90, value=5)
            if st.form_submit_button("🚀 Log Prediction & Invest Demo Money", width="stretch"):
                res = fund.open_prediction(ft_ticker, ft_dir, ft_exp, ft_like, int(ft_days), ft_price, ft_stake)
                if res["ok"]:
                    st.success(f"Logged #{res['id']}: {res['shares']} shares, cost ${res['cost']:,.2f}")
                    st.rerun()
                else:
                    st.error(res["reason"])

    with ft_right:
        st.markdown("#### 📂 Open Predictions & Manual Settlement")
        open_pos = fund.open_positions()
        if open_pos:
            st.dataframe(pd.DataFrame(open_pos), width="stretch", hide_index=True)
            with st.form("forward_settle_form"):
                s_col1, s_col2, s_col3 = st.columns([1, 1, 1])
                with s_col1:
                    settle_id = st.selectbox("Prediction ID", options=[p["id"] for p in open_pos])
                with s_col2:
                    settle_px = st.number_input("Exit Price ($)", min_value=0.01, value=110.0, step=1.0)
                with s_col3:
                    st.write("")
                    if st.form_submit_button("✅ Settle Prediction", width="stretch"):
                        out = fund.settle(int(settle_id), float(settle_px))
                        if out:
                            st.success(f"Settled #{out['id']}: {out['actual_move_pct']:+.2f}% | Net P&L: ${out['net_pnl']:+,.2f}")
                            st.rerun()
        else:
            st.info("No open predictions yet. Log one on the left to start testing.")

    st.divider()
    if rep.get("settled", 0) > 0:
        r1, r2, r3, r4 = st.columns(4)
        r1.metric("Settled", rep["settled"])
        r2.metric("Hit Rate", f"{rep['hit_rate']*100:.1f}%")
        r3.metric("Brier Score", f"{rep['brier_score']}")
        r4.metric("Fees Paid", f"${rep['fees_paid']:,.2f}")

        c_col1, c_col2 = st.columns(2)
        with c_col1:
            st.markdown("#### 🎯 Likelihood Calibration")
            if rep.get("calibration"):
                st.dataframe(pd.DataFrame(rep["calibration"]), width="stretch", hide_index=True)
        with c_col2:
            st.markdown("#### 📈 Cumulative Net P&L Curve")
            eq = fund.equity_curve()
            if eq:
                fig_eq = px.line(pd.DataFrame(eq), x="settled_at", y="cumulative_net_pnl", title="Realised Net P&L (After Fees)")
                fig_eq.update_layout(height=280, **DARK_LAYOUT)
                st.plotly_chart(fig_eq, width="stretch")

        st.markdown("#### 📜 Settled Predictions Log")
        st.dataframe(pd.DataFrame(fund.settled_predictions()), width="stretch", hide_index=True)
