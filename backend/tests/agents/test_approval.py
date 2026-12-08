from unittest.mock import patch
from app.agents.approval import human_approval_agent

def test_human_approval_returns_approved_decision():
    with patch("app.agents.approval.interrupt", return_value={"approved": True, "feedback": "Looks good"}):
        result = human_approval_agent({"itinerary": "Day 1: Tokyo"})
    assert result["approved"] is True
    assert result["human_feedback"] == "Looks good"

def test_human_approval_requires_decision_shape():
    with patch("app.agents.approval.interrupt", return_value="yes"):
        try:
            human_approval_agent({"itinerary": "Day 1: Tokyo"})
        except ValueError as exc:
            assert "Approval must include" in str(exc)
        else:
            raise AssertionError("Expected invalid approval payload to fail")
