from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import Token
from app.routers.espace import contexte_prets
from app.routers.items import contexte_detail, messages_recherche
from app.templating import templates

router = APIRouter()

NOTES = ("1", "2", "3", "4", "5")
MESSAGE_AVIS_INVALIDE = "Choisissez une note de 1 à 5 et limitez le commentaire à 1000 caractères."


@router.post("/items/{item_id}/reservations")
def reserver(
    request: Request,
    item_id: int,
    token: Token,
    date_debut: Annotated[date, Form()],
    date_fin: Annotated[date, Form()],
) -> Response:
    try:
        reservation = api_client.create_reservation(token, item_id, date_debut, date_fin)
    except ApiError as exc:
        if exc.status_code not in (409, 422):
            raise  # 401, 404, 503... : le gestionnaire global s'en charge
        # 409 : le backend dit pourquoi (créneau pris, item indisponible, son propre matériel).
        # 422 : les mêmes messages que la recherche, pour les mêmes règles de dates.
        erreur = exc.detail if exc.status_code == 409 else " ".join(messages_recherche(exc))
        return templates.TemplateResponse(
            request,
            "items/detail.html",
            {
                **contexte_detail(token, item_id, date_debut.isoformat(), date_fin.isoformat()),
                "erreur_reservation": erreur,
            },
            status_code=exc.status_code,
        )
    # L'identifiant, et non « ok » : la page ne confirme que si la réservation existe vraiment.
    return RedirectResponse(f"/items/{item_id}?reservation={reservation['id']}", status_code=303)


@router.post("/reservations/{reservation_id}")
def changer_statut(
    request: Request,
    reservation_id: int,
    token: Token,
    statut: Annotated[str, Form()],
    item_id: Annotated[int, Form()],
    retour: Annotated[Literal["prets"] | None, Form()] = None,   # jamais une adresse libre
) -> Response:
    try:
        api_client.update_reservation(token, reservation_id, statut)
    except ApiError as exc:
        if exc.status_code != 409:
            raise  # 401, 403, 404... : le gestionnaire global s'en charge
        page, contexte = (
            ("espace/prets.html", contexte_prets(token)) if retour
            else ("items/detail.html", contexte_detail(token, item_id))
        )
        # le détail dit pourquoi : déjà annulée ou terminée, pas encore commencée, déjà finie
        return templates.TemplateResponse(
            request, page, {**contexte, "erreur": exc.detail}, status_code=409
        )
    fait = "cloture" if statut == "terminee" else "annulation"
    page = "/mon-espace/prets" if retour else f"/items/{item_id}"
    return RedirectResponse(f"{page}?{fait}=ok", status_code=303)


@router.post("/reservations/{reservation_id}/avis")
def donner_avis(
    request: Request,
    reservation_id: int,
    token: Token,
    item_id: Annotated[int, Form()],
    note: Annotated[str, Form()] = "",
    commentaire: Annotated[str, Form()] = "",
) -> Response:
    # Un formulaire envoie chaque retour à la ligne sous la forme de deux caractères, alors que la limite
    # affichée par le navigateur n'en compte qu'un.
    commentaire = commentaire.replace("\r\n", "\n").strip()
    try:
        if note not in NOTES:   # vide ou bricolée : même message que si l'API la refusait
            raise ApiError(422, MESSAGE_AVIS_INVALIDE)
        api_client.create_avis(token, reservation_id, int(note), commentaire or None)
    except ApiError as exc:
        if exc.status_code not in (409, 422):
            raise  # 401, 403, 404... : le gestionnaire global s'en charge
        return templates.TemplateResponse(
            request,
            "items/detail.html",
            {
                **contexte_detail(token, item_id),
                "erreur": exc.detail if exc.status_code == 409 else MESSAGE_AVIS_INVALIDE,
                "saisie_avis": {
                    "reservation_id": reservation_id, "note": note, "commentaire": commentaire,
                },
            },
            status_code=exc.status_code,
        )
    return RedirectResponse(f"/items/{item_id}?avis=ok", status_code=303)
