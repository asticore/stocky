import pytest
from stocky.learning.ai_reflector import AIReflector
from stocky.core.models import FactorWeightsModel

def test_ai_reflector_audit():
    reflector = AIReflector()
    weights = FactorWeightsModel()
    report = reflector.run_self_audit(weights)

    assert report["audit_status"] == "COMPLETED"
    assert "ai_diagnosis" in report
    assert len(report["corrective_actions"]) > 0
    assert "suggested_weights" in report
    assert report["confidence_in_improvement"] > 0.5
