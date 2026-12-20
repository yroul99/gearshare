from typing import Annotated, Any

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import Token
from app.routers.espace import contexte_annonces
from app.templating import templates

router = APIRouter()


def contexte_detail(token: str | None, item_id: int) -> dict[str, Any]:
    """Ce qu'affiche la page d'un item. Les créneaux pris sont publics ; `reservations` ne contient
    que celles de l'utilisateur connecté (comme emprunteur ou comme prêteur)."""
    item = api_client.get_item(item_id)
    return {
        "item": item,
        "est_preteur": bool(token) and api_client.get_me(token)["id"] == item["owner"]["id"],
        "creneaux": api_client.list_creneaux(item_id),
        "avis": api_client.list_avis(item_id),
        "reservations": api_client.list_reservations(token, item_id=item_id) if token else [],
    }


@router.get("/items", response_class=HTMLResponse)
def list_items_page(request: Request) -> HTMLResponse:
    items = api_client.list_items()
    return templates.TemplateResponse(request, "items/list.html", {"items": items})


@router.get("/items/new", response_class=HTMLResponse)
def new_item_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "items/form.html", {})


def formulaire_item(
    titre: Annotated[str, Form()] = "",
    tarif_jour: Annotated[str, Form()] = "",
    description: Annotated[str, Form()] = "",
    disponible: Annotated[bool, Form()] = False,
) -> dict[str, Any]:
    """Les champs tels que saisis : c'est l'API qui valide, pour n'avoir qu'une seule règle."""
    return {
        "titre": titre.strip(),
        # un formulaire envoie chaque retour à la ligne sous la forme de deux caractères
        "description": description.replace("\r\n", "\n").strip() or None,
        "tarif_jour": tarif_jour.strip().replace(",", "."),
        "disponible": disponible,
    }


FormulaireItem = Annotated[dict[str, Any], Depends(formulaire_item)]

MESSAGES_ITEM = {
    "titre": "Le titre doit faire entre 3 et 120 caractères.",
    "description": "La description ne doit pas dépasser 1000 caractères.",
    "tarif_jour": "Le tarif doit être un nombre supérieur à 0, avec deux décimales au plus.",
}


def formulaire_refuse(
    request: Request, exc: ApiError, saisie: dict[str, Any], item_id: int | None = None
) -> Response:
    if exc.status_code != 422:
        raise exc  # 401, 403, 503... : le gestionnaire global s'en charge
    champs = {erreur["loc"][-1] for erreur in exc.detail}
    return templates.TemplateResponse(
        request,
        "items/form.html",
        {
            "erreurs": [msg for champ, msg in MESSAGES_ITEM.items() if champ in champs] or exc.messages(),
            "saisie": saisie,
            "item_id": item_id,
        },
        status_code=422,
    )


@router.post("/items")
def create_item(request: Request, token: Token, saisie: FormulaireItem) -> Response:
    try:
        item = api_client.create_item(token, saisie)
    except ApiError as exc:
        return formulaire_refuse(request, exc, saisie)
    return RedirectResponse(f"/items/{item['id']}", status_code=303)


def mon_item(token: str | None, item_id: int) -> dict[str, Any]:
    moi = api_client.get_me(token)
    item = api_client.get_item(item_id)
    if item["owner"]["id"] != moi["id"]:
        raise ApiError(403, "Vous n'êtes pas le propriétaire de ce matériel")
    return item


@router.get("/items/{item_id}/modifier", response_class=HTMLResponse)
def edit_item_page(request: Request, item_id: int, token: Token) -> HTMLResponse:
    item = mon_item(token, item_id)
    return templates.TemplateResponse(request, "items/form.html", {"saisie": item, "item_id": item_id})


@router.post("/items/{item_id}/modifier")
def edit_item(request: Request, item_id: int, token: Token, saisie: FormulaireItem) -> Response:
    try:
        api_client.replace_item(token, item_id, saisie)
    except ApiError as exc:
        mon_item(token, item_id)   # l'API valide les champs avant le droit : pas de formulaire à un tiers
        return formulaire_refuse(request, exc, saisie, item_id)
    return RedirectResponse(f"/items/{item_id}?modification=ok", status_code=303)


@router.post("/items/{item_id}/indisponible")
def rendre_indisponible(item_id: int, token: Token) -> Response:
    api_client.rendre_indisponible(token, item_id)
    return RedirectResponse("/mon-espace/annonces", status_code=303)


@router.post("/items/{item_id}/supprimer")
def supprimer(request: Request, item_id: int, token: Token) -> Response:
    try:
        api_client.delete_item(token, item_id)
    except ApiError as exc:
        if exc.status_code != 409:
            raise  # 401, 403, 404... : le gestionnaire global s'en charge
        return templates.TemplateResponse(
            request,
            "espace/annonces.html",
            {**contexte_annonces(token), "erreur": exc.detail, "item_refuse": item_id},
            status_code=409,
        )
    return RedirectResponse("/mon-espace/annonces?suppression=ok", status_code=303)


@router.get("/items/{item_id}", response_class=HTMLResponse)
def item_detail_page(request: Request, item_id: int, token: Token) -> HTMLResponse:
    return templates.TemplateResponse(request, "items/detail.html", contexte_detail(token, item_id))
