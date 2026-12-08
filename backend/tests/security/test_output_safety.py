import pytest
from app.guardrails.output_guardrail import validate_plan_output

@pytest.mark.security
def test_output_guard_does_not_accept_empty_generated_plan():
    assert not validate_plan_output("\n  ")["valid"]

@pytest.mark.security
def test_output_guard_enforces_maximum_response_size():
    assert not validate_plan_output("A" * 30001)["valid"]

@pytest.mark.security
def test_output_guard_does_not_mutate_input():
    original = "Day 1: Tokyo"
    validate_plan_output(original)
    assert original == "Day 1: Tokyo"
