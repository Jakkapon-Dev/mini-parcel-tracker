-- Runs once, when the postgres volume is empty. Reset with `docker compose down -v`.

CREATE TABLE parcels (
    id              BIGSERIAL PRIMARY KEY,
    tracking_number TEXT NOT NULL UNIQUE,
    sender_name     TEXT NOT NULL,
    receiver_name   TEXT NOT NULL,
    destination     TEXT NOT NULL,
    -- Allowed values and transitions live in backend/app/domain.py, so a new
    -- status needs no schema change.
    status          TEXT NOT NULL DEFAULT 'PENDING',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
-- Trade-off: no index on status; add one on (status, id) when the table grows.

-- Sample data so the list, filter and pagination have something to show.
INSERT INTO parcels (tracking_number, sender_name, receiver_name, destination, status)
SELECT
    'TH' || lpad(n::text, 10, '0'),
    'Sender ' || n,
    'Receiver ' || n,
    (ARRAY['Bangkok', 'Chiang Mai', 'Khon Kaen', 'Phuket', 'Hat Yai'])[1 + n % 5],
    (ARRAY['PENDING', 'PACKED', 'SHIPPED', 'DELIVERED', 'CANCELLED'])[1 + n % 5]
FROM generate_series(1, 25) AS n;
