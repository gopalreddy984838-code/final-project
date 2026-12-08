"""Optional model-as-judge evaluation; uses the same gateway as production agents."""
import json
from app.llm.gateway import get_llm_gateway

def evaluate_with_llm(question: str, answer: str, reference: str = "") -> dict:
    prompt = f"Score this travel-planning answer from 1 to 5 for correctness, relevance, groundedness and completeness. Return JSON only with numeric keys correctness, relevance, groundedness, completeness and a short rationale. User: {question}\nReference: {reference}\nAnswer: {answer}"
    raw = get_llm_gateway().generate("You are a strict LLM evaluator. Do not reward unsupported claims.", prompt, temperature=0)
    return json.loads(raw[raw.find("{"):raw.rfind("}")+1])
