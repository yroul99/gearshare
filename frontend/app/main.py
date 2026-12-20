from urllib.parse import urlencode

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from app.api_client import ApiError
from app.auth import COOKIE_JETON
from app.routers import auth, espace, items, reservations
from app.templating import BASE_DIR, templates

app = FastAPI(title="GearShare — frontend")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
app.include_router(auth.router)
app.include_router(espace.router)
app.include_router(items.router)
app.include_router(reservations.router)


@app.exception_handler(ApiError)
def api_error_page(request: Request, exc: ApiError) -> Response:
    if exc.status_code == 401:
        cible = "/connexion"
        if request.method == "GET":
            # Les filtres et les dates sont gardés, pas « avis=ok » : rien ne vient d'être fait.
            parametres = [(nom, v) for nom, v in request.query_params.multi_items() if v != "ok"]
            suivant = request.url.path + (f"?{urlencode(parametres)}" if parametres else "")
            cible += "?" + urlencode({"suivant": suivant})
        response = RedirectResponse(cible, status_code=303)
        response.delete_cookie(COOKIE_JETON)
        return response
    messages = {
        403: "Vous n'avez pas le droit de faire cette action.",
        404: "Cette page n'existe pas ou plus.",
        422: "Cette adresse n'est pas valide.",
        503: "Le service est momentanément indisponible. Réessayez dans un instant.",
    }
    message = messages.get(exc.status_code, "Une erreur est survenue.")
    return templates.TemplateResponse(
        request, "erreur.html", {"message": message}, status_code=exc.status_code
    )


@app.exception_handler(RequestValidationError)
def formulaire_illisible(request: Request, exc: RequestValidationError) -> Response:
    """Le navigateur bloque déjà ces envois ; sinon, une page plutôt que le JSON brut de FastAPI."""
    message = "Le formulaire est incomplet ou contient une valeur invalide. Revenez en arrière."
    return templates.TemplateResponse(request, "erreur.html", {"message": message}, status_code=422)


@app.exception_handler(HTTPException)
def adresse_inconnue(request: Request, exc: HTTPException) -> Response:
    """Adresse inexistante (404), ou action ouverte comme une page (405)."""
    message = "Cette page n'existe pas ou plus."
    return templates.TemplateResponse(
        request, "erreur.html", {"message": message}, status_code=exc.status_code
    )


@app.get("/", include_in_schema=False)
def accueil() -> RedirectResponse:
    return RedirectResponse("/items")
