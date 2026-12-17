"""Use cases of the API. Applies the domain rules; knows nothing about HTTP."""

from app.domain import ParcelNotFound, ParcelStatus, check_transition
from app.repository import ParcelRepository
from app.schemas import Parcel, ParcelCreate, ParcelPage


def create_parcel(repo: ParcelRepository, data: ParcelCreate) -> Parcel:
    return repo.create(data)


def list_parcels(
    repo: ParcelRepository, status: ParcelStatus | None, page: int, page_size: int
) -> ParcelPage:
    items, total = repo.list_page(
        status, limit=page_size, offset=(page - 1) * page_size
    )
    return ParcelPage(items=items, total=total, page=page, page_size=page_size)


def get_parcel(repo: ParcelRepository, parcel_id: int) -> Parcel:
    parcel = repo.get(parcel_id)
    if parcel is None:
        raise ParcelNotFound(parcel_id)
    return parcel


def update_status(
    repo: ParcelRepository, parcel_id: int, new_status: ParcelStatus
) -> Parcel:
    with repo.transaction():
        parcel = repo.get_for_update(parcel_id)
        if parcel is None:
            raise ParcelNotFound(parcel_id)
        check_transition(parcel.status, new_status)
        return repo.update_status(parcel_id, new_status)
