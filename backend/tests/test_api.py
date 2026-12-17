"""API tests with Postgres replaced by an in-memory fake and Redis by fakeredis,
so they run without Docker. The real SQL is exercised through docker compose."""

from contextlib import nullcontext
from datetime import UTC, datetime

import fakeredis
import pytest
from fastapi.testclient import TestClient

from app.cache import ParcelCache, get_cache
from app.domain import DuplicateTrackingNumber, ParcelStatus
from app.main import app
from app.repository import get_repository
from app.schemas import Parcel, ParcelCreate

NEW_PARCEL = {
    "tracking_number": "TH0000000101",
    "sender_name": "Somchai",
    "receiver_name": "Somsri",
    "destination": "Bangkok",
}


class FakeRepository:
    """Same methods as ParcelRepository, backed by a dict. Counts reads so the
    tests can tell a cache hit from a database read."""

    def __init__(self):
        self.parcels: dict[int, Parcel] = {}
        self.reads = 0

    def transaction(self):
        return nullcontext()

    def create(self, data: ParcelCreate) -> Parcel:
        if any(
            p.tracking_number == data.tracking_number for p in self.parcels.values()
        ):
            raise DuplicateTrackingNumber(data.tracking_number)
        now = datetime.now(UTC)
        parcel = Parcel(
            id=len(self.parcels) + 1,
            status=ParcelStatus.PENDING,
            created_at=now,
            updated_at=now,
            **data.model_dump(),
        )
        self.parcels[parcel.id] = parcel
        return parcel

    def get(self, parcel_id: int) -> Parcel | None:
        self.reads += 1
        return self.parcels.get(parcel_id)

    get_for_update = get

    def update_status(self, parcel_id: int, status: ParcelStatus) -> Parcel:
        parcel = self.parcels[parcel_id].model_copy(update={"status": status})
        self.parcels[parcel_id] = parcel
        return parcel


@pytest.fixture
def repo():
    return FakeRepository()


@pytest.fixture
def redis_server():
    return fakeredis.FakeServer()


@pytest.fixture
def client(repo, redis_server):
    redis_client = fakeredis.FakeRedis(server=redis_server)
    app.dependency_overrides[get_repository] = lambda: repo
    app.dependency_overrides[get_cache] = lambda: ParcelCache(redis_client)
    yield TestClient(app)
    app.dependency_overrides.clear()


def create_parcel(client: TestClient) -> int:
    response = client.post("/parcels", json=NEW_PARCEL)
    assert response.status_code == 201
    return response.json()["id"]


def test_new_parcel_starts_pending_even_if_client_sends_a_status(client):
    response = client.post("/parcels", json={**NEW_PARCEL, "status": "DELIVERED"})

    assert response.status_code == 201
    assert response.json()["status"] == "PENDING"
    assert response.json()["allowed_next_statuses"] == ["PACKED", "CANCELLED"]


@pytest.mark.parametrize(
    "field", ["tracking_number", "sender_name", "receiver_name", "destination"]
)
def test_blank_field_is_rejected(client, field):
    response = client.post("/parcels", json={**NEW_PARCEL, field: "   "})

    assert response.status_code == 422


def test_duplicate_tracking_number_returns_409(client):
    create_parcel(client)

    response = client.post("/parcels", json=NEW_PARCEL)

    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


def test_missing_parcel_returns_404(client):
    assert client.get("/parcels/999").status_code == 404
    assert (
        client.patch("/parcels/999/status", json={"status": "PACKED"}).status_code
        == 404
    )


def test_invalid_transition_returns_409_with_allowed_statuses(client):
    parcel_id = create_parcel(client)

    response = client.patch(f"/parcels/{parcel_id}/status", json={"status": "SHIPPED"})

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Cannot change status from PENDING to SHIPPED. Allowed: PACKED, CANCELLED"
    )


def test_second_read_is_served_from_cache(client, repo):
    parcel_id = create_parcel(client)

    first = client.get(f"/parcels/{parcel_id}")
    second = client.get(f"/parcels/{parcel_id}")

    assert first.json() == second.json()
    assert repo.reads == 1


def test_status_update_invalidates_the_cached_parcel(client):
    parcel_id = create_parcel(client)
    client.get(f"/parcels/{parcel_id}")  # now cached as PENDING

    client.patch(f"/parcels/{parcel_id}/status", json={"status": "PACKED"})

    assert client.get(f"/parcels/{parcel_id}").json()["status"] == "PACKED"


def test_reads_fall_back_to_database_when_redis_is_down(client, repo, redis_server):
    parcel_id = create_parcel(client)
    redis_server.connected = False

    response = client.get(f"/parcels/{parcel_id}")

    assert response.status_code == 200
    assert repo.reads == 1
