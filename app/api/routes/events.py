import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.routes.auth_dependencies import get_current_admin
from app.db.session import get_db
from app.models import Event, TicketPool, User
from app.schemas.event import EventCreate, EventRead
from app.services.event_service import create_event, get_event, list_events

router = APIRouter(prefix="/events", tags=["events"])


def _event_read(event: Event, ticket_pool: TicketPool) -> EventRead:
    return EventRead(
        id=event.id,
        title=event.title,
        description=event.description,
        location=event.location,
        starts_at=event.starts_at,
        created_at=event.created_at,
        total_tickets=ticket_pool.total_tickets,
        available_tickets=ticket_pool.available_tickets,
    )


@router.get("", response_model=list[EventRead])
async def browse_events(
    session: AsyncSession = Depends(get_db),
) -> list[EventRead]:
    return [_event_read(event, pool) for event, pool in await list_events(session)]


@router.get("/{event_id}", response_model=EventRead)
async def read_event(
    event_id: uuid.UUID,
    session: AsyncSession = Depends(get_db),
) -> EventRead:
    result = await get_event(session, event_id)
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")
    return _event_read(*result)


@router.post("", response_model=EventRead, status_code=status.HTTP_201_CREATED)
async def add_event(
    event_data: EventCreate,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(get_current_admin),
) -> EventRead:
    event, ticket_pool = await create_event(session, event_data, admin.id)
    return _event_read(event, ticket_pool)