"""Use cases of the API. Applies the domain rules; knows nothing about HTTP."""

from app.cache import ParcelCache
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
    return ParcelPage(items=items, total=total)


def get_parcel(repo: ParcelRepository, cache: ParcelCache, parcel_id: int) -> Parcel:
    """Cache-aside: Redis first, then Postgres, then fill Redis."""
    cached = cache.get(parcel_id)
    if cached is not None:
        return cached
    parcel = repo.get(parcel_id)
    if parcel is None:
        raise ParcelNotFound(parcel_id)
    cache.set(parcel)
    return parcel


def update_status(
    repo: ParcelRepository, cache: ParcelCache, parcel_id: int, new_status: ParcelStatus
) -> Parcel:
    with repo.transaction():
        parcel = repo.get_for_update(parcel_id)
        if parcel is None:
            raise ParcelNotFound(parcel_id)
        check_transition(parcel.status, new_status)
        updated = repo.update_status(parcel_id, new_status)
    # Invalidate after the commit: before it, a concurrent read could cache the
    # old row again. Trade-off: a read already in flight still can; TTL bounds it.
    cache.delete(parcel_id)
    return updated
