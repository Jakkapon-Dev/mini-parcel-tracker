"""Request and response shapes of the API."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, computed_field

from app.domain import TRANSITIONS, ParcelStatus

# Trimmed first, so "   " is rejected as empty.
NonBlankStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class ParcelCreate(BaseModel):
    """No status field: every new parcel starts as PENDING (the column default)."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "tracking_number": "TH0000000101",
                    "sender_name": "Somchai Jaidee",
                    "receiver_name": "Somsri Rakdee",
                    "destination": "Bangkok",
                }
            ]
        }
    )

    tracking_number: NonBlankStr = Field(max_length=50)
    sender_name: NonBlankStr = Field(max_length=100)
    receiver_name: NonBlankStr = Field(max_length=100)
    destination: NonBlankStr = Field(max_length=255)


class StatusUpdate(BaseModel):
    status: ParcelStatus


class Parcel(BaseModel):
    id: int
    tracking_number: str
    sender_name: str
    receiver_name: str
    destination: str
    status: ParcelStatus
    created_at: datetime
    updated_at: datetime

    @computed_field
    @property
    def allowed_next_statuses(self) -> list[ParcelStatus]:
        return list(TRANSITIONS[self.status])


class ParcelPage(BaseModel):
    items: list[Parcel]
    total: int
    page: int
    page_size: int
