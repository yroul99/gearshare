from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.api_client import api_client
from app.auth import Token
from app.templating import templates

router = APIRouter(prefix="/mon-espace")


def contexte_prets(token: str | None) -> dict[str, Any]:
    """Les prêts actifs d'abord, par date ; puis les autres, du plus récent au plus ancien."""
    prets = api_client.list_reservations(token, role="preteur")
    actifs = [p for p in prets if p["statut"] == "active"]
    passes = [p for p in prets if p["statut"] != "active"]
    return {"prets": actifs + passes[::-1]}


@router.get("", response_class=HTMLResponse)
def emprunts_page(request: Request, token: Token) -> HTMLResponse:
    emprunts = api_client.list_reservations(token, role="emprunteur")
    return templates.TemplateResponse(request, "espace/emprunts.html", {
        "en_cours": [e for e in emprunts if e["statut"] == "active"],
        "passes": [e for e in emprunts if e["statut"] != "active"][::-1],
    })


@router.get("/prets", response_class=HTMLResponse)
def prets_page(request: Request, token: Token) -> HTMLResponse:
    return templates.TemplateResponse(request, "espace/prets.html", contexte_prets(token))
