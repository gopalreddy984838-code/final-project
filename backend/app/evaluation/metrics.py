"""Deterministic, inspectable travel-answer regression metrics."""
import logging
from dataclasses import dataclass
from app.core.observability import observe_span, record_event

logger = logging.getLogger(__name__)

@dataclass
class EvaluationResult:
    relevance: float
    completeness: float
    faithfulness_proxy: float
    passed: bool

def evaluate_travel_answer(question: str, answer: str, reference_facts: list[str] | None = None) -> EvaluationResult:
    with observe_span("evaluation.heuristic", metadata={"reference_fact_count": len(reference_facts or [])}):
        q_terms = {t.lower().strip(".,?!") for t in question.split() if len(t) > 3}
        a_terms = {t.lower().strip(".,?!") for t in answer.split() if len(t) > 3}
        relevance = len(q_terms & a_terms) / max(1, len(q_terms))
        expected = [x.lower() for x in (reference_facts or [])]
        completeness = sum(1 for fact in expected if fact in answer.lower()) / max(1, len(expected)) if expected else float(bool(answer.strip()))
        faithfulness = 1.0 if not any(marker in answer.lower() for marker in ("guaranteed booking", "confirmed reservation")) else 0.0
        result = EvaluationResult(round(relevance, 3), round(completeness, 3), faithfulness, bool(answer.strip()) and faithfulness == 1.0)
        record_event("evaluation.completed", relevance=result.relevance, completeness=result.completeness,
                     faithfulness_proxy=result.faithfulness_proxy, passed=result.passed)
        return result
