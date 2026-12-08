import logging
import time
from langgraph.graph import END, START, StateGraph
from langgraph.checkpoint.memory import MemorySaver
from app.agents.supervisor import supervisor_agent
from app.agents.flight import flight_agent
from app.agents.hotel import hotel_agent
from app.agents.weather import weather_agent
from app.agents.budget import budget_agent
from app.agents.itinerary import itinerary_agent
from app.agents.approval import human_approval_agent
from app.agents.final_response import final_response_agent
from app.graph.state import TravelState
from app.graph.routing import route_from_supervisor, route_after_agent
from app.core.observability import observe_span, record_event

logger = logging.getLogger(__name__)

def _traced_node(name, fn):
    """Trace every LangGraph node boundary and log duration/outcome without state contents."""
    def run(state):
        started = time.perf_counter()
        with observe_span(f"langgraph.node.{name}", metadata={"graph.node": name}):
            try:
                result = fn(state)
                record_event("graph.node.completed", node=name,
                             duration_ms=round((time.perf_counter()-started)*1000),
                             output_keys=sorted(result.keys()) if isinstance(result, dict) else [])
                return result
            except Exception:
                logger.exception("LangGraph node failed: %s", name)
                record_event("graph.node.failed", node=name)
                raise
    run.__name__ = f"traced_{name}"
    return run

def build_graph(checkpointer=None):
    graph = StateGraph(TravelState)
    nodes = {
        "supervisor":supervisor_agent, "flight_agent":flight_agent,
        "hotel_agent":hotel_agent, "weather_agent":weather_agent,
        "budget_agent":budget_agent, "itinerary_agent":itinerary_agent,
        "human_approval":human_approval_agent, "final_response":final_response_agent,
    }
    for name, fn in nodes.items():
        graph.add_node(name, _traced_node(name, fn))
    graph.add_node("blocked", _traced_node("blocked", lambda state: {"final_response":state.get("final_response", "Request blocked by guardrails.")}))
    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges("supervisor", route_from_supervisor, {**{n:n for n in nodes if n != "supervisor"}, "blocked":"blocked"})
    for name in ("flight_agent", "hotel_agent", "weather_agent", "budget_agent"):
        graph.add_conditional_edges(name, route_after_agent(name), {n:n for n in ("flight_agent","hotel_agent","weather_agent","budget_agent","itinerary_agent")})
    graph.add_edge("itinerary_agent", "human_approval")
    graph.add_edge("human_approval", "final_response")
    graph.add_edge("final_response", END)
    graph.add_edge("blocked", END)
    return graph.compile(checkpointer=checkpointer or MemorySaver())

app = build_graph()
