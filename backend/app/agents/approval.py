from langgraph.types import interrupt

def human_approval_agent(state: dict) -> dict:
    decision = interrupt({"question":"Do you approve this itinerary?", "draft_itinerary":state.get("itinerary", ""), "expected_response":{"approved":True,"feedback":"Optional feedback"}})
    if not isinstance(decision, dict) or "approved" not in decision:
        raise ValueError("Approval must include an approved boolean")
    return {"approved": bool(decision["approved"]), "human_feedback": str(decision.get("feedback", ""))}
