from datetime import UTC, datetime, timedelta

import pytest

from app.core.security import create_access_token, hash_password
from app.db.session import SessionFactory
from app.models import User


@pytest.mark.asyncio
async def test_browse_and_create_event(client):
    admin = User(
        email="admin@example.com",
        hashed_password=hash_password("valid-password-123"),
        is_admin=True,
    )
    async with SessionFactory() as session:
        session.add(admin)
        await session.commit()
        await session.refresh(admin)

    token = create_access_token(str(admin.id))
    headers = {"Authorization": f"Bearer {token}"}
    starts_at = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    created = await client.post(
        "/events",
        headers=headers,
        json={
            "title": "Community Concert",
            "description": "An evening event.",
            "location": "Main Hall",
            "starts_at": starts_at,
            "total_tickets": 25,
        },
    )
    assert created.status_code == 201
    event = created.json()
    assert event["available_tickets"] == 25
    assert event["total_tickets"] == 25

    listed = await client.get("/events")
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [event["id"]]

    fetched = await client.get(f"/events/{event['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["title"] == "Community Concert"


@pytest.mark.asyncio
async def test_event_creation_requires_admin(client):
    registered = await client.post(
        "/auth/register",
        json={"email": "buyer@example.com", "password": "valid-password-123"},
    )
    token = create_access_token(registered.json()["id"])
    response = await client.post(
        "/events",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Community Concert",
            "location": "Main Hall",
            "starts_at": (datetime.now(UTC) + timedelta(days=1)).isoformat(),
            "total_tickets": 10,
        },
    )
    assert response.status_code == 403