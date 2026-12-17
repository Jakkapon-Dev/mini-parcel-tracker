"""Redis cache for parcel detail. The only module that talks to Redis.

Redis errors are logged and treated as a miss, so a cache outage makes
reads slower but never fails them.
"""

import logging

import redis

from app import config
from app.schemas import Parcel

log = logging.getLogger(__name__)

# Upper bound on staleness if an invalidation is ever missed.
TTL_SECONDS = 300


class ParcelCache:
    def __init__(self, client: redis.Redis):
        self.client = client

    @staticmethod
    def _key(parcel_id: int) -> str:
        return f"parcel:{parcel_id}"

    def get(self, parcel_id: int) -> Parcel | None:
        try:
            data = self.client.get(self._key(parcel_id))
        except redis.RedisError as exc:
            log.warning("Cache read failed for parcel %s: %s", parcel_id, exc)
            return None
        return Parcel.model_validate_json(data) if data else None

    def set(self, parcel: Parcel) -> None:
        try:
            self.client.set(
                self._key(parcel.id), parcel.model_dump_json(), ex=TTL_SECONDS
            )
        except redis.RedisError as exc:
            log.warning("Cache write failed for parcel %s: %s", parcel.id, exc)

    def delete(self, parcel_id: int) -> None:
        try:
            self.client.delete(self._key(parcel_id))
        except redis.RedisError as exc:
            log.warning("Cache delete failed for parcel %s: %s", parcel_id, exc)


# Connects lazily and keeps its own connection pool. Short timeouts so a dead
# Redis costs a request at most a second before falling back to Postgres.
_client = redis.Redis.from_url(
    config.REDIS_URL, socket_timeout=1, socket_connect_timeout=1
)


def get_cache() -> ParcelCache:
    """FastAPI dependency."""
    return ParcelCache(_client)
