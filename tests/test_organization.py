async def test_create_organization(make_user, client):
    user = await make_user("user@example.com")
    r = await client.post("/organizations", json={"name": "Test Organization"}, headers=user)
    assert r.status_code == 201


async def test_list_for_user(make_user, client):
    user = await make_user("user@example.com")
    await client.post("/organizations", json={"name": "Test Organization"}, headers=user)
    r = await client.get("/organizations", headers=user)
    assert r.status_code == 200


async def test_get_organization_by_id(client, make_user):
    user = await make_user("user@example.com")
    await client.post("/organizations", json={"name": "Test Organization"}, headers=user)
    r = await client.get("/organizations", headers=user)
    organization_id = r.json()[0]["id"]
    r = await client.get(f"/organizations/{organization_id}", headers=user)
    assert r.status_code == 200

