# from fastapi import FastAPI, Request
# from fastapi.responses import JSONResponse


# from app.core.exception import NotFoundException, ConflictException, ForbiddenException
# from app.routers import items, reservations
# app = FastAPI()

# app.include_router(items.router)
# app.include_router(reservations.router)
# # Traduction automatique Métier -> HTTP
# @app.exception_handler(NotFoundException)
# async def not_found_handler(request: Request, exc: NotFoundException):
#   return JSONResponse(status_code=404, content={"detail": exc.message})

# @app.exception_handler(ConflictException)
# async def conflict_handler(request: Request, exc: ConflictException):
#   return JSONResponse(status_code=409, content={"detail": exc.message})

# @app.exception_handler(ForbiddenException)
# async def forbidden_handler(request: Request, exc: ForbiddenException):
#   return JSONResponse(status_code=403, content={"detail": exc.message})

# @app.get("/health")
# def health():
#   return {"status": "ok"}
# from app.core.exception import EmailAlreadyUsedError

# # Dans ta table de correspondance (ex. EXCEPTION_STATUS_MAP / STATUS_CODES) :
# EmailAlreadyUsedError: 409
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
from app.routers import avis, auth, items, reservations

app = FastAPI()

app.include_router(auth.router)
app.include_router(items.router)
app.include_router(reservations.router)
app.include_router(avis.router)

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