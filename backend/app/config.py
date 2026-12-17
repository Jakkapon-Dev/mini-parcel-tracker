import os

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://parcel:parcel@localhost:5432/parcel"
)
