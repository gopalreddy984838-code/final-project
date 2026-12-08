import uuid
from fastapi import APIRouter, HTTPException
from langchain_core.messages import HumanMessage
from langgraph.types import Command
from app.schemas.travel import PlanRequest, ApprovalRequest
from app.graph.workflow import app as travel_graph

router = APIRouter(prefix="/travel", tags=["travel"])

@router.post("/plan")
def create_plan(payload: PlanRequest):
    thread_id = payload.thread_id or uuid.uuid4().hex
    config = {"configurable":{"thread_id":thread_id}}
    state = {"messages":[HumanMessage(content=payload.query)], "user_id":payload.user_id, "user_query":payload.query, "flight_results":"", "hotel_results":"", "weather_results":"", "budget_results":"", "itinerary":"", "final_response":""}
    try:
        result = travel_graph.invoke(state, config=config)
        status = "awaiting_approval" if "__interrupt__" in result else "completed"
        return {"thread_id":thread_id,"status":status,"result":_public_result(result)}
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Travel planning workflow failed") from exc

@router.post("/approve")
def approve_plan(payload: ApprovalRequest):
    config = {"configurable":{"thread_id":payload.thread_id}}
    try:
        result = travel_graph.invoke(Command(resume={"approved":payload.approved,"feedback":payload.feedback}), config=config)
        status = "awaiting_approval" if "__interrupt__" in result else "completed"
        return {"thread_id":payload.thread_id,"status":status,"result":_public_result(result)}
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Could not resume travel planning workflow") from exc

def _public_result(result: dict) -> dict:
    allowed = ("selected_agents","supervisor_reasoning","trip_constraints","flight_results","hotel_results","weather_results","budget_results","itinerary","final_response","approved","human_feedback")
    data = {key:result[key] for key in allowed if key in result}
    if "__interrupt__" in result:
        interrupt_obj = result["__interrupt__"][0]
        data["approval"] = getattr(interrupt_obj, "value", {})
    return data
