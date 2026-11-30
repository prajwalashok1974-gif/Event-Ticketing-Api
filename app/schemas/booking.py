import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class BookingCreate(BaseModel):
    event_id: uuid.UUID
    quantity: int = Field(gt=0)


class BookingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    event_id: uuid.UUID
    quantity: int
    status: Literal["confirmed", "cancelled"]
    created_at: datetime
    cancelled_at: datetime | None