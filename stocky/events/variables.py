import math
import re
from collections import Counter
from typing import Any, Dict, List, Optional

import pandas as pd

# ---------------------------------------------------------------------------
# 1. Country / category shock mapping (e.g. a lockdown hits some sectors, helps others)
# ---------------------------------------------------------------------------
SHOCKS: Dict[str, Dict[str, float]] = {
    "lockdown": {"Airlines": -0.9, "Travel": -0.9, "Restaurants": -0.8, "Retail": -0.6, "Consumer Discretionary": -0.7,
                 "Healthcare": 0.4, "Technology": 0.3, "E-commerce": 0.6, "Consumer Staples": 0.2},
    "tariff": {"Industrials": -0.5, "Technology": -0.4, "Retail": -0.4, "Steel": 0.5, "Domestic Manufacturing": 0.4},
    "sanction": {"Energy": 0.4, "Defense": 0.3, "Financials": -0.3},
    "war": {"Defense": 0.8, "Energy": 0.7, "Airlines": -0.6, "Technology": -0.2},
    "rate_hike": {"Financials": 0.3, "Real Estate": -0.6, "Technology": -0.4, "Utilities": -0.3},
    "product_recall": {"Consumer Staples": -0.5, "Healthcare": -0.3},
}


def sector_effects(shock: str) -> Dict[str, float]:
    return dict(SHOCKS.get(shock, {}))


def ticker_effect(sector: str, shock: str, severity_pct: float = 100.0) -> Dict[str, Any]:
    """Signed effect (-1..1) of a shock on a sector, scaled by severity. Positive and negative both reported."""
    effects = SHOCKS.get(shock, {})
    s = (sector or "").lower()
    match = next((k for k in effects if k.lower() in s or s in k.lower()), None)
    raw = effects.get(match, 0.0) if match else 0.0
    return {"sector": sector, "shock": shock, "matched": match,
            "effect": round(raw * max(0.0, min(100.0, severity_pct)) / 100.0, 3)}


# ---------------------------------------------------------------------------
# 2. Demand / supply / visibility variable set (each rated -1..1, combined with weights)
# ---------------------------------------------------------------------------
DEFAULT_WEIGHTS: Dict[str, float] = {
    "stock_demand_vs_supply": 0.15,
    "competitor_demand": 0.10,
    "announcement_demand": 0.12,
    "supply_ability": 0.10,
    "social_political_demand": 0.08,   # e.g. a product shortage like baby formula
    "fx_demand": 0.07,
    "seasonality": 0.08,
    "social_status": 0.07,
    "visibility": 0.08,                # likelihood others are seeing the stock
    "issues_implication": 0.15,        # negative issues by importance; feed negative values
    "report_proximity": 0.05,          # nearness of the stock-report (earnings) release date
}


def score_variables(values: Dict[str, float], media_size: float = 0.0,
                    weights: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
    """
    Weighted score in -1..1. `media_size` (0..1) is a magnitude multiplier: bigger media presence
    amplifies the move, it does not set direction.
    """
    w = weights or DEFAULT_WEIGHTS
    total_w = sum(w.values()) or 1.0
    breakdown = {k: round(max(-1.0, min(1.0, values.get(k, 0.0))) * wt / total_w, 4) for k, wt in w.items()}
    raw = sum(breakdown.values())
    amplified = max(-1.0, min(1.0, raw * (1.0 + 0.5 * max(0.0, min(1.0, media_size)))))
    return {"score": round(amplified, 4), "direction": "UP" if amplified > 0.05 else "DOWN" if amplified < -0.05 else "FLAT",
            "breakdown": breakdown}


def report_proximity(days_to_report: Optional[float], avg_report_move_pct: float = 5.0) -> Dict[str, Any]:
    """Stock-report release date variable: near a report, outcomes are more uncertain and moves are larger."""
    if days_to_report is None or days_to_report < 0:
        return {"in_window": False, "uncertainty": 0.0, "expected_report_move_pct": 0.0}
    uncertainty = round(max(0.0, 1.0 - days_to_report / 10.0), 3)
    return {"in_window": days_to_report <= 3, "uncertainty": uncertainty,
            "expected_report_move_pct": round(avg_report_move_pct * uncertainty, 2)}


def learn_weights(samples: List[Any], weights: Dict[str, float], eta: float = 0.5,
                  w_min: float = 0.01, w_max: float = 0.4, min_samples: int = 3) -> Dict[str, float]:
    """
    'Uses experience to adjust its rating'. samples = [(variable_values, realised_pct), ...].
    A variable whose sign matched the realised move gains weight; one that pointed the wrong way loses it.
    Variables with fewer than `min_samples` observations are left alone. Result is normalised to sum 1.
    """
    new = dict(weights)
    for name, w in weights.items():
        agree = [v[name] * (1 if r > 0 else -1 if r < 0 else 0) for v, r in samples if name in v]
        if len(agree) < min_samples:
            continue
        edge = sum(agree) / len(agree)  # -1..1
        new[name] = max(w_min, min(w_max, w * math.exp(eta * edge)))
    total = sum(new.values()) or 1.0
    return {k: round(v / total, 4) for k, v in new.items()}


# ---------------------------------------------------------------------------
# 3. Start-up / stabilisation rating
# ---------------------------------------------------------------------------
def stabilisation_profile(closes: pd.Series, event_pos: int, baseline_window: int = 20,
                          band: float = 1.5, calm_days: int = 3) -> Dict[str, Any]:
    """
    After a spike/drop at `event_pos` (position in closes), how many days until daily moves settle back
    within `band` x baseline volatility for `calm_days` in a row, and where was the peak move.
    """
    rets = closes.pct_change().dropna().reset_index(drop=True)
    base_slice = rets.iloc[max(0, event_pos - 1 - baseline_window): max(0, event_pos - 1)]
    base = float(base_slice.std()) if len(base_slice) > 2 else 0.0
    base = max(base, 0.002)  # floor so zero-vol baselines don't make "calm" impossible
    post = rets.iloc[max(0, event_pos - 1):].reset_index(drop=True)
    if post.empty:
        return {"days_to_stabilise": None, "peak_day": None, "peak_move_pct": 0.0, "baseline_vol_pct": round(base * 100, 3)}

    anchor = float(closes.iloc[event_pos - 1]) if event_pos >= 1 else float(closes.iloc[0])
    cum = (closes.iloc[event_pos:].reset_index(drop=True) / anchor - 1.0) * 100.0
    peak_idx = int(cum.abs().idxmax())

    stabilise = None
    thresh = band * base
    for k in range(0, len(post) - calm_days + 1):
        if all(abs(x) <= thresh for x in post.iloc[k:k + calm_days]):
            stabilise = k
            break
    return {"days_to_stabilise": stabilise, "peak_day": peak_idx + 1,
            "peak_move_pct": round(float(cum.iloc[peak_idx]), 2), "baseline_vol_pct": round(base * 100, 3)}


# ---------------------------------------------------------------------------
# 4. Company policy / contract odds
# ---------------------------------------------------------------------------
def contract_odds(company_cap: float, rival_caps: List[float], policy_weight: float = 1.0,
                  incumbent: bool = False) -> float:
    """Heuristic: share of industry market cap, boosted if incumbent, scaled by how much policy favours the industry."""
    total = company_cap + sum(rival_caps)
    if total <= 0:
        return 0.0
    odds = (company_cap / total) * (1.25 if incumbent else 1.0) * policy_weight
    return round(min(0.95, odds), 3)


# ---------------------------------------------------------------------------
# 5. Wrong-call word audit
# ---------------------------------------------------------------------------
_STOP = set("the a an and or of to in on for with at by from is are was were be been it its this that as has have "
            "will would not but after over new says said up down than more".split())


def recurring_failure_words(records: List[Dict[str, Any]], top: int = 10, min_count: int = 2) -> List[Dict[str, Any]]:
    """
    records: [{"text": str, "correct": bool}, ...]. Words over-represented in articles where the call was
    wrong, ranked by lift = (wrong+1)/(right+1).
    """
    wrong, right = Counter(), Counter()
    for r in records:
        tokens = {t for t in re.findall(r"[a-z']{3,}", r["text"].lower()) if t not in _STOP}
        (right if r["correct"] else wrong).update(tokens)
    rows = [{"word": w, "wrong": c, "right": right.get(w, 0), "lift": round((c + 1) / (right.get(w, 0) + 1), 2)}
            for w, c in wrong.items() if c >= min_count]
    return sorted(rows, key=lambda x: (x["lift"], x["wrong"]), reverse=True)[:top]
