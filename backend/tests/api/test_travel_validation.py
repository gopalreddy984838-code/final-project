def test_plan_rejects_short_query(client):
    response = client.post("/api/v1/travel/plan", json={"query":"trip"})
    assert response.status_code == 422

def test_plan_rejects_missing_query(client):
    response = client.post("/api/v1/travel/plan", json={})
    assert response.status_code == 422
