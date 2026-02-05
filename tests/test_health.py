def test_health_endpoint_returns_connected(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"database": "connected"}
