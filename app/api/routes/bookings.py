import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.routes.auth_dependencies import get_current_user
from app.db.session import get_db
from app.models import User
from app.schemas.booking import BookingCreate, BookingRead
from app.services.booking_service import (
    BookingAlreadyCancelledError,
    BookingNotFoundError,
    EventNotFoundError,
    InsufficientTicketsError,
    cancel_booking,
    get_booking,
    reserve_tickets,
)

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.post("", response_model=BookingRead, status_code=status.HTTP_201_CREATED)
async def create_booking(
    booking_data: BookingCreate,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> BookingRead:
    try:
        return await reserve_tickets(session, user.id, booking_data)
    except EventNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found.",
        ) from exc
    except InsufficientTicketsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Insufficient tickets are available.",
        ) from exc


@router.get("/{booking_id}", response_model=BookingRead)
async def read_booking(
    booking_id: uuid.UUID,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> BookingRead:
    booking = await get_booking(session, booking_id, user.id)
    if booking is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booking not found.",
        )
    return booking


@router.delete("/{booking_id}", response_model=BookingRead)
async def delete_booking(
    booking_id: uuid.UUID,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> BookingRead:
    try:
        return await cancel_booking(session, booking_id, user.id)
    except BookingNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booking not found.",
        ) from exc
    except BookingAlreadyCancelledError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Booking has already been cancelled.",
        ) from exc