import pytest
from app.llm.token_usage import UsageTotals
from app.evaluation.metrics import evaluate_travel_answer

@pytest.mark.unit
def test_usage_totals_accumulate_and_clamp_negative_values():
    usage = UsageTotals()
    usage.record(10, 5)
    usage.record(-2, 3)
    assert usage.requests == 2
    assert usage.prompt_tokens == 10
    assert usage.completion_tokens == 8
    assert usage.total_tokens == 18

@pytest.mark.evaluation
def test_evaluation_checks_reference_fact_completeness():
    result = evaluate_travel_answer("Plan a Tokyo trip", "Tokyo trip: visit Shibuya", ["Shibuya", "Kyoto"])
    assert result.completeness == 0.5
    assert result.passed is True

@pytest.mark.evaluation
def test_evaluation_flags_unsupported_booking_guarantees():
    result = evaluate_travel_answer("Plan a trip", "Your hotel has a guaranteed booking.")
    assert result.faithfulness_proxy == 0.0
    assert result.passed is False

@pytest.mark.evaluation
def test_evaluation_empty_answer_fails_and_scores_are_bounded():
    result = evaluate_travel_answer("Plan a trip to Tokyo", "")
    assert not result.passed
    assert all(0.0 <= score <= 1.0 for score in (result.relevance, result.completeness, result.faithfulness_proxy))

@pytest.mark.evaluation
def test_evaluation_empty_reference_facts_uses_nonempty_answer_signal():
    assert evaluate_travel_answer("travel", "some answer", []).completeness == 1.0
