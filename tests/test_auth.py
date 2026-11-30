import pytest


@pytest.mark.asyncio
async def test_register_login_and_duplicate_email(client):
    payload = {"email": "buyer@example.com", "password": "valid-password-123"}
    registered = await client.post("/auth/register", json=payload)
    assert registered.status_code == 201
    assert registered.json()["email"] == payload["email"]
    assert "hashed_password" not in registered.json()

    login = await client.post("/auth/login", json=payload)
    assert login.status_code == 200
    assert login.json()["token_type"] == "bearer"
    assert login.json()["access_token"]

    duplicate = await client.post("/auth/register", json=payload)
    assert duplicate.status_code == 409


@pytest.mark.asyncio
async def test_login_rejects_invalid_password(client):
    await client.post(
        "/auth/register",
        json={"email": "buyer@example.com", "password": "valid-password-123"},
    )
    response = await client.post(
        "/auth/login",
        json={"email": "buyer@example.com", "password": "incorrect-password"},
    )
    assert response.status_code == 401