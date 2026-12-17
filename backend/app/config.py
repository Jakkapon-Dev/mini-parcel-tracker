import os

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://parcel:parcel@localhost:5432/parcel"
)
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
