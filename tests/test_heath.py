async def test_health_check(client):
    response = await client.get("/health/db")
    assert response.status_code == 200
    assert response.json() == {"db": "ok"}
