import logging
from typing import Any
from app.core.observability import observe_span, record_event

logger = logging.getLogger(__name__)

def validate_plan_output(text: str) -> dict[str, Any]:
    with observe_span("guardrail.output.validate", metadata={"output.length": len(text) if isinstance(text, str) else -1}):
        if not isinstance(text, str) or not text.strip():
            result = {"valid": False, "reason": "The generated plan is empty."}
        elif len(text) > 30000:
            result = {"valid": False, "reason": "The generated plan exceeds the output limit."}
        else:
            result = {"valid": True, "reason": "Output passed basic validation."}
        record_event("guardrail.output.result", valid=result["valid"], reason=result["reason"])
        return result
