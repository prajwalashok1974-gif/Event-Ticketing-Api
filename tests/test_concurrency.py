import asyncio
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.core.security import create_access_token
from app.db.session import SessionFactory
from app.models import Event, TicketPool


@pytest.mark.asyncio
async def test_parallel_bookings_never_oversell(client):
    registered = await client.post(
        "/auth/register",
        json={"email": "buyer@example.com", "password": "valid-password-123"},
    )
    assert registered.status_code == 201
    user_id = uuid.UUID(registered.json()["id"])

    async with SessionFactory() as session:
        event = Event(
            title="Limited Tickets",
            location="Main Hall",
            starts_at=datetime.now(UTC) + timedelta(days=1),
            created_by_id=user_id,
        )
        session.add(event)
        await session.flush()
        pool = TicketPool(
            event_id=event.id,
            total_tickets=10,
            available_tickets=10,
        )
        session.add(pool)
        await session.commit()
        event_uuid = event.id
        event_id = str(event_uuid)

        headers = {"Authorization": f"Bearer {create_access_token(str(user_id))}"}
    responses = await asyncio.gather(
        *(
            client.post(
                "/bookings",
                headers=headers,
                json={"event_id": event_id, "quantity": 1},
            )
            for _ in range(50)
        )
    )

    assert sum(response.status_code == 201 for response in responses) == 10
    assert sum(response.status_code == 409 for response in responses) == 40
    assert all(response.status_code in {201, 409} for response in responses)

    async with SessionFactory() as session:
        available = await session.scalar(
            select(TicketPool.available_tickets).where(TicketPool.event_id == event_uuid)
        )
    assert available == 0


@pytest.mark.asyncio
async def test_cancellation_restores_inventory_once(client):
    registered = await client.post(
        "/auth/register",
        json={"email": "buyer@example.com", "password": "valid-password-123"},
    )
    user_id = uuid.UUID(registered.json()["id"])
    async with SessionFactory() as session:
        event = Event(
            title="Cancellation Test",
            location="Main Hall",
            starts_at=datetime.now(UTC) + timedelta(days=1),
            created_by_id=user_id,
        )
        session.add(event)
        await session.flush()
        session.add(
            TicketPool(event_id=event.id, total_tickets=2, available_tickets=2)
        )
        await session.commit()
        event_uuid = event.id
        event_id = str(event_uuid)

    headers = {"Authorization": f"Bearer {create_access_token(str(user_id))}"}
    booking = await client.post(
        "/bookings",
        headers=headers,
        json={"event_id": event_id, "quantity": 1},
    )
    assert booking.status_code == 201
    booking_id = booking.json()["id"]

    cancelled = await client.delete(f"/bookings/{booking_id}", headers=headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    duplicate_cancel = await client.delete(f"/bookings/{booking_id}", headers=headers)
    assert duplicate_cancel.status_code == 409

    async with SessionFactory() as session:
        available = await session.scalar(
            select(TicketPool.available_tickets).where(TicketPool.event_id == event_uuid)
        )
    assert available == 2