from typing import Dict, List, Any
import numpy as np

class PortfolioDiversifier:
    """
    Prevents category concentration risk (e.g. all-in Tech or all-in Energy).
    Applies cross-market sector exposure limits and calculates Herfindahl Concentration Index.
    """
    def __init__(self, max_sector_allocation: float = 0.25):
        self.max_sector_allocation = max_sector_allocation  # Max 25% in any single category

    def check_sector_allocation(self, current_positions: List[Dict[str, Any]], total_equity: float) -> Dict[str, float]:
        """Calculates current % weight by sector."""
        if total_equity <= 0:
            return {}

        sector_weights: Dict[str, float] = {}
        for pos in current_positions:
            sector = pos.get("sector", "General")
            val = pos.get("market_value", 0.0)
            sector_weights[sector] = sector_weights.get(sector, 0.0) + (val / total_equity)

        return {k: round(v, 3) for k, v in sector_weights.items()}

    def get_concentration_penalty(self, target_sector: str, current_sector_weights: Dict[str, float]) -> float:
        """
        Returns a discount multiplier (0.0 to 1.0) if a sector is approaching or exceeding limits.
        If sector is already at 25%, penalty = 0.0 (blocks purchase to force cross-market diversification).
        """
        current_weight = current_sector_weights.get(target_sector, 0.0)
        if current_weight >= self.max_sector_allocation:
            return 0.0 # Strict cap hit
        
        remaining_headroom = (self.max_sector_allocation - current_weight) / self.max_sector_allocation
        return max(0.1, min(1.0, remaining_headroom))

    def calculate_herfindahl_index(self, sector_weights: Dict[str, float]) -> Dict[str, Any]:
        """
        Calculates HHI concentration index:
        HHI = Σ (w_i * 100)^2
        < 1500 = Well Diversified
        1500 - 2500 = Moderately Concentrated
        > 2500 = Highly Concentrated (Dangerously exposed)
        """
        if not sector_weights:
            return {"hhi": 0, "status": "DIVERSIFIED", "risk_level": "LOW"}

        hhi = sum((w * 100.0) ** 2 for w in sector_weights.values())
        hhi = round(hhi, 1)

        if hhi > 2500:
            status = "🚨 HIGH CONCENTRATION RISK"
            risk = "CRITICAL"
        elif hhi > 1500:
            status = "⚠️ MODERATE CONCENTRATION"
            risk = "MEDIUM"
        else:
            status = "✅ HEALTHY DIVERSIFICATION"
            risk = "LOW"

        return {"hhi": hhi, "status": status, "risk_level": risk}
