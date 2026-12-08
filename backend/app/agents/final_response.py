from app.agents.common import generate
from app.guardrails.output_guardrail import validate_plan_output

def final_response_agent(state: dict) -> dict:
    prompt = f"Human approved: {state.get('approved')}. Human feedback: {state.get('human_feedback','')}. Draft: {state.get('itinerary','')}. Budget: {state.get('budget_results','')}. If rejected, revise according to feedback. Produce final travel plan."
    result = generate("You produce a user-ready travel plan. Never invent bookings.", prompt)
    validation = validate_plan_output(result)
    if not validation["valid"]: raise ValueError(validation["reason"])
    return {"final_response": result}
