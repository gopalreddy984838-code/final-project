from app.evaluation.metrics import evaluate_travel_answer

def test_evaluator_flags_empty_answer():
    result = evaluate_travel_answer("Plan Tokyo trip", "")
    assert not result.passed

def test_evaluator_returns_bounded_scores():
    result = evaluate_travel_answer("Plan Tokyo trip", "Tokyo trip plan: visit museums")
    assert 0 <= result.relevance <= 1
    assert result.passed
