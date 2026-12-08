import pytest

@pytest.mark.api
def test_health_response_contract(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

@pytest.mark.api
@pytest.mark.parametrize("payload", [
    {"query":"Plan a trip to Tokyo", "user_id":""},
    {"query":"Plan a trip to Tokyo", "thread_id":""},
    {"query":"x" * 5001},
])
def test_invalid_plan_payloads_are_rejected(client, payload):
    assert client.post("/api/v1/travel/plan", json=payload).status_code == 422

@pytest.mark.api
def test_approval_payload_requires_boolean(client):
    response = client.post("/api/v1/travel/approve", json={"thread_id":"t-1","approved":"yes"})
    assert response.status_code == 422

@pytest.mark.api
def test_approval_feedback_max_length(client):
    response = client.post("/api/v1/travel/approve", json={
        "thread_id":"t-1","approved":False,"feedback":"x"*3001
    })
    assert response.status_code == 422
