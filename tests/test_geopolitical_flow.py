import pytest
from stocky.factors.geopolitical_flow import GeopoliticalFlowEngine

def test_geopolitical_flow_calculation():
    engine = GeopoliticalFlowEngine()
    # Oil/Energy should benefit from Middle East conflict shock
    xom_score = engine.calculate("XOM", sector="Energy")
    assert xom_score > 0.0

    # Airlines should be hurt by fuel spike
    dal_score = engine.calculate("DAL", sector="Airlines")
    assert dal_score < 0.0

def test_flow_tree():
    engine = GeopoliticalFlowEngine()
    tree = engine.get_flow_tree("middle_east_conflict")
    assert "hop_1_commodity" in tree
    assert "hop_2_logistics" in tree
    assert "hop_3_monetary" in tree
    assert "hop_4_sector_divergence" in tree
