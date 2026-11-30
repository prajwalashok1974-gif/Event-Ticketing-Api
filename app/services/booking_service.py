import uuid
from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Booking, Event, TicketPool
from app.schemas.booking import BookingCreate


class EventNotFoundError(Exception):
    pass


class InsufficientTicketsError(Exception):
    pass


class BookingNotFoundError(Exception):
    pass


class BookingAlreadyCancelledError(Exception):
    pass


async def reserve_tickets(
    session: AsyncSession,
    user_id: uuid.UUID,
    booking_data: BookingCreate,
) -> Booking:
    try:
        result = await session.execute(
            update(TicketPool)
            .where(
                TicketPool.event_id == booking_data.event_id,
                TicketPool.available_tickets >= booking_data.quantity,
            )
            .values(
                available_tickets=TicketPool.available_tickets - booking_data.quantity,
                version=TicketPool.version + 1,
            )
            .returning(TicketPool.event_id)
        )
        reserved_event_id = result.scalar_one_or_none()
        if reserved_event_id is None:
            event_exists = await session.scalar(
                select(Event.id).where(Event.id == booking_data.event_id)
            )
            if event_exists is None:
                raise EventNotFoundError
            raise InsufficientTicketsError

        booking = Booking(
            user_id=user_id,
            event_id=reserved_event_id,
            quantity=booking_data.quantity,
        )
        session.add(booking)
        await session.flush()
        await session.commit()
        await session.refresh(booking)
        return booking
    except Exception:
        await session.rollback()
        raise


async def get_booking(
    session: AsyncSession,
    booking_id: uuid.UUID,
    user_id: uuid.UUID,
) -> Booking | None:
    return await session.scalar(
        select(Booking).where(
            Booking.id == booking_id,
            Booking.user_id == user_id,
        )
    )


async def cancel_booking(
    session: AsyncSession,
    booking_id: uuid.UUID,
    user_id: uuid.UUID,
) -> Booking:
    try:
        result = await session.execute(
            update(Booking)
            .where(
                Booking.id == booking_id,
                Booking.user_id == user_id,
                Booking.status == "confirmed",
            )
            .values(status="cancelled", cancelled_at=datetime.now(UTC))
            .returning(Booking.event_id, Booking.quantity)
        )
        cancelled = result.one_or_none()
        if cancelled is None:
            existing = await session.scalar(
                select(Booking).where(
                    Booking.id == booking_id,
                    Booking.user_id == user_id,
                )
            )
            if existing is None:
                raise BookingNotFoundError
            raise BookingAlreadyCancelledError

        await session.execute(
            update(TicketPool)
            .where(TicketPool.event_id == cancelled.event_id)
            .values(
                available_tickets=TicketPool.available_tickets + cancelled.quantity,
                version=TicketPool.version + 1,
            )
        )
        booking = await session.scalar(select(Booking).where(Booking.id == booking_id))
        if booking is None:
            raise BookingNotFoundError
        await session.commit()
        await session.refresh(booking)
        return booking
    except Exception:
        await session.rollback()
        raise