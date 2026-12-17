"""HTTP routes. Parse the request, call the service, return its result."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app import service
from app.cache import ParcelCache, get_cache
from app.domain import ParcelStatus
from app.repository import ParcelRepository, get_repository
from app.schemas import Parcel, ParcelCreate, ParcelPage, StatusUpdate

router = APIRouter(prefix="/parcels", tags=["parcels"])

Repo = Annotated[ParcelRepository, Depends(get_repository)]
Cache = Annotated[ParcelCache, Depends(get_cache)]


@router.post("", status_code=201)
def create_parcel(body: ParcelCreate, repo: Repo) -> Parcel:
    return service.create_parcel(repo, body)


@router.get("")
def list_parcels(
    repo: Repo,
    status: ParcelStatus | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
) -> ParcelPage:
    return service.list_parcels(repo, status, page, page_size)


@router.get("/{parcel_id}")
def get_parcel(parcel_id: int, repo: Repo, cache: Cache) -> Parcel:
    return service.get_parcel(repo, cache, parcel_id)


@router.patch("/{parcel_id}/status")
def update_status(
    parcel_id: int, body: StatusUpdate, repo: Repo, cache: Cache
) -> Parcel:
    return service.update_status(repo, cache, parcel_id, body.status)
