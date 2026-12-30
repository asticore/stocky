import math
from statistics import median
from typing import Any, Dict, List


def peer_relative_value(own_multiple: float, peer_multiples: List[float], risk_likelihood: float = 0.3,
                        half_life_days: float = 45.0) -> Dict[str, Any]:
    """
    Compares a company's valuation multiple to the median of its peers (news excluded).
    Returns the two requested numbers: risk likelihood and undervalued ratio, plus a heuristic
    time-to-normalise (days to close 80% of the gap at the given half-life) and likelihood.
    """
    peers = [m for m in peer_multiples if m and m > 0]
    if not peers or own_multiple <= 0:
        return {"undervalued_ratio": 0.0, "risk_likelihood": risk_likelihood, "status": "INSUFFICIENT_DATA"}

    peer_med = median(peers)
    ratio = peer_med / own_multiple - 1.0          # >0 undervalued, <0 overvalued
    days_to_normalise = int(round(half_life_days * math.log2(5))) if abs(ratio) > 0.02 else 0
    likelihood = max(0.0, min(0.95, 0.5 + min(0.4, abs(ratio) * 0.5) - risk_likelihood * 0.3))

    if ratio < 0:
        status = "OVERVALUED"  # user rule: exit if overvalued even slightly
    elif ratio > 0.15:
        status = "UNDERVALUED"
    else:
        status = "FAIR"

    return {
        "undervalued_ratio": round(ratio, 3),
        "risk_likelihood": round(risk_likelihood, 3),
        "peer_median_multiple": round(peer_med, 2),
        "days_to_normalise": days_to_normalise,
        "likelihood_of_normalising": round(likelihood, 3),
        "status": status,
    }
