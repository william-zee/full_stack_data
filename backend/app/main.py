from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.exception import (
    ConflictException,
    EmailAlreadyUsedError,
    ForbiddenException,
    GearShareException,
    NotFoundException,
    ValidationException,
)
from app.routers import avis, avis_emprunteur, auth, items, reservations

app = FastAPI()

app.include_router(auth.router)
app.include_router(items.router)
app.include_router(reservations.router)
app.include_router(avis.router)
app.include_router(avis_emprunteur.router)

STATUS_MAP = {
    NotFoundException: 404,
    ConflictException: 409,
    ForbiddenException: 403,
    EmailAlreadyUsedError: 409,
    ValidationException: 422,
    
}


@app.exception_handler(GearShareException)
async def gearshare_exception_handler(request: Request, exc: GearShareException):
    status_code = STATUS_MAP.get(type(exc), 400)
    return JSONResponse(status_code=status_code, content={"detail": exc.message})


@app.get("/health")
def health():
    return {"status": "ok"}