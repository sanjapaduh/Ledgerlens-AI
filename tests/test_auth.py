async def test_register_and_login(client):
    r = await client.post(
        "/auth/register",
        json={
            "email": "user@example.com", "password": "password123"
        })
    assert r.status_code == 201
    assert "password" not in r.json()

    r = await client.post(
        "/auth/login",
        data={
            "username": "user@example.com", "password": "password123"
        })
    assert r.status_code == 200


async def test_duplicate_email_401(client):
    body = {
            "email": "user@example.com", "password": "password123"
        }
    await client.post(
        "/auth/register", json=body
       )
    r = await client.post(
        "/auth/register", json=body
       )
    print(r)
    assert r.status_code == 409


async def test_wrong_password_401(client):
    await client.post("/auth/register", json={
        "email": "user@example.com", "password": "password123"
    })
    r = await client.post("/auth/login", data={
        "username": "user@example.com", "password": "password1234"
    })
    assert r.status_code == 401

async def test_return_current_user(client, make_user):
    user = await make_user("user@example.com")
    r = await client.get("/auth/me", headers=user)
    assert r.status_code == 200
