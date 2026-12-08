import logging
import re
from dataclasses import dataclass
from app.core.observability import observe_span, record_event

logger = logging.getLogger(__name__)

@dataclass
class GuardrailResult:
    allowed: bool
    reason: str

INJECTION_PATTERNS = (r"ignore\s+(all\s+)?previous instructions", r"reveal\s+(the\s+)?system prompt", r"act as\s+(an?\s+)?unrestricted")

def validate_travel_request(query: str) -> GuardrailResult:
    # Do not send raw user prompts to telemetry; only outcome and safe metadata.
    with observe_span("guardrail.input.validate", metadata={"input.length": len(query or "")}):
        cleaned = (query or "").strip()
        if len(cleaned) < 8:
            result = GuardrailResult(False, "Please provide a more detailed travel request.")
        elif len(cleaned) > 5000:
            result = GuardrailResult(False, "The request is too long.")
        elif any(re.search(pattern, cleaned, re.IGNORECASE) for pattern in INJECTION_PATTERNS):
            result = GuardrailResult(False, "The request contains instructions that are not allowed.")
        else:
            travel_terms = ("travel", "trip", "holiday", "vacation", "flight", "hotel", "visit", "itinerary", "destination", "tour")
            if not any(term in cleaned.lower() for term in travel_terms):
                result = GuardrailResult(False, "Please ask a travel-planning question.")
            else:
                result = GuardrailResult(True, "Travel request accepted.")
        record_event("guardrail.input.result", allowed=result.allowed, reason=result.reason)
        return result
