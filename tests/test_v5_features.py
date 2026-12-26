from pathlib import Path
from stocky.factors.structural_weakness import BigShortAnomalyDetector
from stocky.factors.economy_collapse import EconomicCollapseAnalyzer
from stocky.simulation.capital_tiers import CapitalProgressionEngine
from stocky.core.extensions import ExtensionRegistry

def test_big_short_capital_gating():
    detector = BigShortAnomalyDetector()
    low_cap = detector.scan_anomalies(available_capital=1000.0)
    assert len(low_cap) >= 3
    assert all("NEED" in row["capital_status"] for row in low_cap)

    high_cap = detector.scan_anomalies(available_capital=50000.0)
    assert all("UNLOCKED" in row["capital_status"] for row in high_cap)
    assert detector.calculate("KRE") < 0.0

def test_economy_collapse_ussr_baseline():
    analyzer = EconomicCollapseAnalyzer()
    report = analyzer.analyze_economies()
    ussr = next(r for r in report if "USSR" in r["economy"])
    assert ussr["fragility_score"] >= 80.0
    assert "COLLAPSE" in ussr["regime"]
    assert len(analyzer.get_historical_templates()) >= 4

def test_capital_progression_tiers():
    engine = CapitalProgressionEngine()
    t1 = engine.evaluate_progression(1000.0)
    assert t1["tier_number"] == 1
    assert t1["can_buy_insurance"] is False
    assert t1["can_short_directly"] is False

    t2 = engine.evaluate_progression(5000.0)
    assert t2["tier_number"] == 2
    assert t2["can_buy_insurance"] is True
    assert t2["can_pdt_day_trade"] is False

    t4 = engine.evaluate_progression(150000.0)
    assert t4["tier_number"] == 4
    assert t4["can_short_directly"] is True
    assert t4["progress_pct"] == 100.0

def test_extension_registry(tmp_path: Path):
    reg = ExtensionRegistry(config_path=tmp_path / "ext.json")
    reg.add_llm("test-llm", "DeepSeek", "ollama", "http://localhost:11434", "deepseek-r1:14b")
    reg.add_mcp("test-mcp", "Polygon MCP", "stdio", "npx polygon-mcp", ["options"])
    reg.add_skill("test-skill", "Bubble Radar", "defaults > 6%")

    all_ext = reg.list_all()
    assert len(all_ext["llms"]) == 1
    assert len(all_ext["mcps"]) == 1
    assert len(all_ext["skills"]) == 1
    assert reg.toggle("llms", "test-llm", False) is True
    assert reg.list_all()["llms"][0]["enabled"] is False
