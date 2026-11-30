import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Event, TicketPool
from app.schemas.event import EventCreate


async def list_events(session: AsyncSession) -> list[tuple[Event, TicketPool]]:
    result = await session.execute(
        select(Event, TicketPool)
        .join(TicketPool, TicketPool.event_id == Event.id)
        .order_by(Event.starts_at, Event.id)
    )
    return list(result.all())


async def get_event(
    session: AsyncSession,
    event_id: uuid.UUID,
) -> tuple[Event, TicketPool] | None:
    result = await session.execute(
        select(Event, TicketPool)
        .join(TicketPool, TicketPool.event_id == Event.id)
        .where(Event.id == event_id)
    )
    return result.one_or_none()


async def create_event(
    session: AsyncSession,
    event_data: EventCreate,
    creator_id: uuid.UUID,
) -> tuple[Event, TicketPool]:
    event = Event(
        title=event_data.title,
        description=event_data.description,
        location=event_data.location,
        starts_at=event_data.starts_at,
        created_by_id=creator_id,
    )
    session.add(event)
    await session.flush()
    ticket_pool = TicketPool(
        event_id=event.id,
        total_tickets=event_data.total_tickets,
        available_tickets=event_data.total_tickets,
    )
    session.add(ticket_pool)
    await session.commit()
    await session.refresh(event)
    await session.refresh(ticket_pool)
    return event, ticket_pool