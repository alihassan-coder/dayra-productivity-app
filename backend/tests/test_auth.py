async def test_registration_normalizes_username_and_authenticates(client):
    response = await client.post(
        "/api/auth/register",
        json={"name": "  Ali   Hassan ", "username": " Ali.User ", "password": "strong-password"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["user"]["username"] == "ali.user"
    assert body["user"]["name"] == "Ali Hassan"
    assert body["access_token"] and body["refresh_token"]

    me = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    assert "password_hash" not in me.json()


async def test_duplicate_username_is_case_insensitive(client):
    payload = {"name": "Ali", "username": "DayraUser", "password": "strong-password"}
    assert (await client.post("/api/auth/register", json=payload)).status_code == 201
    payload["username"] = "DAYRAUSER"
    response = await client.post("/api/auth/register", json=payload)
    assert response.status_code == 409


async def test_login_errors_and_protected_endpoint(client):
    payload = {"name": "Ali", "username": "ali", "password": "strong-password"}
    await client.post("/api/auth/register", json=payload)
    wrong = await client.post("/api/auth/login", json={"username": "ali", "password": "wrong"})
    assert wrong.status_code == 401
    assert wrong.json()["detail"] == "Username or password is incorrect."
    assert (await client.get("/api/tasks")).status_code == 401


async def test_refresh_token_rotates_and_reuse_revokes_family(client):
    registered = (
        await client.post(
            "/api/auth/register",
            json={"name": "Ali", "username": "ali", "password": "strong-password"},
        )
    ).json()
    old_refresh = registered["refresh_token"]
    rotated = await client.post("/api/auth/refresh", json={"refresh_token": old_refresh})
    assert rotated.status_code == 200
    new_refresh = rotated.json()["refresh_token"]
    replay = await client.post("/api/auth/refresh", json={"refresh_token": old_refresh})
    assert replay.status_code == 401
    assert (await client.post("/api/auth/refresh", json={"refresh_token": new_refresh})).status_code == 401


async def test_preferences_accept_a_saved_theme_preset(client, auth):
    headers, _ = auth
    response = await client.patch(
        "/api/preferences",
        headers=headers,
        json={"theme": "paper", "ai_tone": "calm"},
    )

    assert response.status_code == 200
    assert response.json()["theme"] == "paper"
    assert response.json()["ai_tone"] == "calm"
