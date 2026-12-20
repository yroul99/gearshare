from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.exceptions import (
    AccesRefuse,
    ConflitAvis,
    ConflitItem,
    ConflitReservation,
    DomainError,
    EmailDejaUtilise,
    RessourceIntrouvable,
)
from app.routers import auth, items, reservations

app = FastAPI(title="GearShare API", version="0.1.0")
app.include_router(auth.router)
app.include_router(items.router)
app.include_router(reservations.router)


STATUS_PAR_EXCEPTION: dict[type[DomainError], int] = {
    RessourceIntrouvable: 404,
    ConflitReservation: 409,
    ConflitAvis: 409,
    ConflitItem: 409,
    EmailDejaUtilise: 409,
    AccesRefuse: 403,
}


@app.exception_handler(DomainError)
def handle_domain_error(request: Request, exc: DomainError) -> JSONResponse:
    status: int = STATUS_PAR_EXCEPTION.get(type(exc), 400)
    return JSONResponse(status_code=status, content={"detail": exc.message})


@app.exception_handler(RequestValidationError)
def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Le 422 habituel de FastAPI, sans la valeur reçue : elle peut être un mot de passe refusé, ou un texte
    impossible à encoder dans la réponse."""
    detail = [{cle: erreur[cle] for cle in ("type", "loc", "msg")} for erreur in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": detail})


@app.get(
    "/health",
    tags=["monitoring"],
    summary="Vérifier que l'API répond",
    description="Sonde de vivacité : ne consulte ni la base ni les services externes.",
)
def health() -> dict[str, str]:
    return {"status": "ok", "message": "GearShare est en forme"}
