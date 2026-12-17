"""SQL access to the parcels table. The only module that talks to Postgres."""

from collections.abc import Iterator

import psycopg
from psycopg.errors import UniqueViolation
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app import config
from app.domain import DuplicateTrackingNumber, ParcelStatus
from app.schemas import Parcel, ParcelCreate


class ParcelRepository:
    def __init__(self, conn: psycopg.Connection):
        self.conn = conn

    def transaction(self) -> psycopg.Transaction:
        return self.conn.transaction()

    def create(self, data: ParcelCreate) -> Parcel:
        try:
            row = self.conn.execute(
                """
                INSERT INTO parcels (tracking_number, sender_name, receiver_name, destination)
                VALUES (%(tracking_number)s, %(sender_name)s, %(receiver_name)s, %(destination)s)
                RETURNING *
                """,
                data.model_dump(),
            ).fetchone()
        except UniqueViolation:
            raise DuplicateTrackingNumber(data.tracking_number) from None
        return Parcel.model_validate(row)

    def list_page(
        self, status: ParcelStatus | None, limit: int, offset: int
    ) -> tuple[list[Parcel], int]:
        # "%(status)s IS NULL OR ..." turns the filter off when no status is given.
        params = {"status": status, "limit": limit, "offset": offset}
        total = self.conn.execute(
            "SELECT count(*) AS total FROM parcels"
            " WHERE %(status)s::text IS NULL OR status = %(status)s",
            params,
        ).fetchone()["total"]
        rows = self.conn.execute(
            """
            SELECT * FROM parcels
            WHERE %(status)s::text IS NULL OR status = %(status)s
            ORDER BY id DESC
            LIMIT %(limit)s OFFSET %(offset)s
            """,
            params,
        ).fetchall()
        return [Parcel.model_validate(row) for row in rows], total

    def get(self, parcel_id: int) -> Parcel | None:
        row = self.conn.execute(
            "SELECT * FROM parcels WHERE id = %s", (parcel_id,)
        ).fetchone()
        return Parcel.model_validate(row) if row else None

    def get_for_update(self, parcel_id: int) -> Parcel | None:
        """Lock the row until the surrounding transaction ends, so two concurrent
        status changes can't both pass the transition check."""
        row = self.conn.execute(
            "SELECT * FROM parcels WHERE id = %s FOR UPDATE", (parcel_id,)
        ).fetchone()
        return Parcel.model_validate(row) if row else None

    def update_status(self, parcel_id: int, status: ParcelStatus) -> Parcel:
        row = self.conn.execute(
            "UPDATE parcels SET status = %s, updated_at = now() WHERE id = %s RETURNING *",
            (status, parcel_id),
        ).fetchone()
        return Parcel.model_validate(row)


# Opened and closed by the app lifespan in main.py.
pool = ConnectionPool(
    config.DATABASE_URL,
    kwargs={"autocommit": True, "row_factory": dict_row},
    open=False,
)


def get_repository() -> Iterator[ParcelRepository]:
    """FastAPI dependency. Autocommit: each statement commits on its own unless
    wrapped in `transaction()`."""
    with pool.connection() as conn:
        yield ParcelRepository(conn)
