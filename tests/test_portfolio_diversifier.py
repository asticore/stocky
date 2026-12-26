import pytest
from stocky.simulation.portfolio_optimizer import PortfolioDiversifier

def test_herfindahl_diversification():
    diversifier = PortfolioDiversifier(max_sector_allocation=0.25)

    # 4 sectors equally distributed (25% each) -> HHI = 4 * (25^2) = 2500
    weights = {"Technology": 0.25, "Healthcare": 0.25, "Energy": 0.25, "Financials": 0.25}
    hhi = diversifier.calculate_herfindahl_index(weights)
    assert hhi["hhi"] == 2500.0

    # 100% in Technology -> HHI = 10000 (extreme danger)
    concentrated_weights = {"Technology": 1.0}
    conc_hhi = diversifier.calculate_herfindahl_index(concentrated_weights)
    assert conc_hhi["hhi"] == 10000.0
    assert "HIGH CONCENTRATION" in conc_hhi["status"]

def test_sector_cap_penalty():
    diversifier = PortfolioDiversifier(max_sector_allocation=0.25)
    # Already 25% in Tech -> penalty is 0.0 (blocks more buying)
    weights = {"Technology": 0.25}
    penalty = diversifier.get_concentration_penalty("Technology", weights)
    assert penalty == 0.0
