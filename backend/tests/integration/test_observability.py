from unittest.mock import Mock
import pytest
import app.core.observability as obs

@pytest.mark.integration
def test_observe_span_is_safe_when_integrations_are_disabled(monkeypatch):
    monkeypatch.setattr(obs, "_initialized", True)
    monkeypatch.setattr(obs, "_logfire", None)
    monkeypatch.setattr(obs, "_langfuse", None)
    with obs.observe_span("test.span", metadata={"component":"unit"}):
        pass

@pytest.mark.integration
def test_record_event_does_not_fail_without_telemetry(monkeypatch):
    monkeypatch.setattr(obs, "_initialized", True)
    monkeypatch.setattr(obs, "_logfire", None)
    obs.record_event("test.event", count=2)

@pytest.mark.integration
def test_traced_graph_node_returns_original_result(monkeypatch):
    from app.graph.workflow import _traced_node
    monkeypatch.setattr(obs, "observe_span", lambda *args, **kwargs: _null_context())
    monkeypatch.setattr(obs, "record_event", lambda *args, **kwargs: None)
    fn = _traced_node("fake_agent", lambda state: {"answer": state["query"]})
    assert fn({"query":"Tokyo"}) == {"answer":"Tokyo"}

@pytest.mark.integration
def test_traced_graph_node_propagates_agent_errors(monkeypatch):
    from app.graph.workflow import _traced_node
    monkeypatch.setattr(obs, "observe_span", lambda *args, **kwargs: _null_context())
    monkeypatch.setattr(obs, "record_event", lambda *args, **kwargs: None)
    def fail(_):
        raise RuntimeError("node failure")
    with pytest.raises(RuntimeError, match="node failure"):
        _traced_node("failing", fail)({})

class _null_context:
    def __enter__(self): return self
    def __exit__(self, *args): return False
