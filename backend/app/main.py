from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api import router
from app.domain import (
    DuplicateTrackingNumber,
    InvalidStatusTransition,
    ParcelNotFound,
)

app = FastAPI(title="Mini Parcel & Status Tracker API")
app.include_router(router)

# The only place domain errors meet HTTP status codes.
ERROR_STATUS_CODES: dict[type[Exception], int] = {
    ParcelNotFound: 404,
    DuplicateTrackingNumber: 409,
    InvalidStatusTransition: 409,
}


def domain_error_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=ERROR_STATUS_CODES[type(exc)], content={"detail": str(exc)}
    )


for error in ERROR_STATUS_CODES:
    app.add_exception_handler(error, domain_error_handler)
