"""Parcel business rules. Pure Python: no web, database or cache imports."""

from enum import StrEnum


class ParcelStatus(StrEnum):
    PENDING = "PENDING"
    PACKED = "PACKED"
    SHIPPED = "SHIPPED"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"


# The whole status workflow. The API enforces it and the UI shows its buttons
# from it, so changing a rule here changes both.
TRANSITIONS: dict[ParcelStatus, tuple[ParcelStatus, ...]] = {
    ParcelStatus.PENDING: (ParcelStatus.PACKED, ParcelStatus.CANCELLED),
    ParcelStatus.PACKED: (ParcelStatus.SHIPPED, ParcelStatus.CANCELLED),
    ParcelStatus.SHIPPED: (ParcelStatus.DELIVERED,),
    ParcelStatus.DELIVERED: (),
    ParcelStatus.CANCELLED: (),
}


class ParcelNotFound(Exception):
    def __init__(self, parcel_id: int):
        super().__init__(f"Parcel {parcel_id} not found")


class DuplicateTrackingNumber(Exception):
    def __init__(self, tracking_number: str):
        super().__init__(f"Tracking number {tracking_number} already exists")


class InvalidStatusTransition(Exception):
    def __init__(self, current: ParcelStatus, requested: ParcelStatus):
        allowed = ", ".join(TRANSITIONS[current]) or f"none, {current} is final"
        super().__init__(
            f"Cannot change status from {current} to {requested}. Allowed: {allowed}"
        )


def check_transition(current: ParcelStatus, requested: ParcelStatus) -> None:
    if requested not in TRANSITIONS[current]:
        raise InvalidStatusTransition(current, requested)
