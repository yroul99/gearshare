from datetime import date
from typing import Annotated, Any
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import Token
from app.calendrier import Creneau, est_libre, marques, occupes, prochains_mois
from app.routers.espace import contexte_annonces
from app.templating import templates

router = APIRouter()


MESSAGES_CRENEAU = {
    "creneau_incomplet": "Indiquez les deux dates, ou aucune.",
    "creneau_inverse": "La date de fin doit être après la date de début.",
    "creneau_passe": "La date de début est déjà passée.",
}


def lire_creneau(date_debut: str, date_fin: str) -> tuple[Creneau | None, str | None]:
    """Les dates de l'adresse, ou la raison de leur refus. Illisibles : comme si rien n'était saisi."""
    try:
        debut, fin = date.fromisoformat(date_debut), date.fromisoformat(date_fin)
    except ValueError:
        return None, None
    if fin <= debut:
        return None, MESSAGES_CRENEAU["creneau_inverse"]
    if debut < date.today():
        return None, MESSAGES_CRENEAU["creneau_passe"]
    return (debut, fin), None


def contexte_detail(
    token: str | None, item_id: int, date_debut: str = "", date_fin: str = ""
) -> dict[str, Any]:
    """Ce qu'affiche la page d'un item. Les créneaux pris sont publics ; `reservations` ne contient
    que celles de l'utilisateur connecté (comme emprunteur ou comme prêteur)."""
    item = api_client.get_item(item_id)
    creneaux = api_client.list_creneaux(item_id)
    pris = occupes(creneaux)
    saisie = {"date_debut": date_debut, "date_fin": date_fin}
    creneau, refus = lire_creneau(date_debut, date_fin)
    est_preteur = bool(token) and api_client.get_me(token)["id"] == item["owner"]["id"]
    if est_preteur or not item["disponible"]:
        creneau, refus = None, None   # rien à réserver ici : ni total, ni message sur les dates
    creneau_pris = creneau is not None and not est_libre(pris, creneau)
    calendrier = prochains_mois(pris, date.today(), creneau)
    return {
        "item": item,
        "saisie": saisie,
        "suffixe_dates": "?" + urlencode(saisie) if creneau else "",
        "creneau": creneau,
        "creneau_pris": creneau_pris,
        "erreur_reservation": "Ce créneau est déjà réservé" if creneau_pris else refus,
        "est_preteur": est_preteur,
        "creneaux": creneaux,
        "calendrier": calendrier,
        "legende": marques(calendrier),
        "avis": api_client.list_avis(item_id),
        "reservations": api_client.list_reservations(token, item_id=item_id) if token else [],
    }


DATES_INVALIDES = "Les dates saisies ne sont pas valides."
MESSAGES_RECHERCHE = {
    "q": "Le texte cherché est trop long ou contient un caractère non autorisé.",
    "date_debut": DATES_INVALIDES,
    "date_fin": DATES_INVALIDES,
    "tarif_max": (
        "Le tarif maximum doit être un nombre supérieur à 0 et inférieur à 1 000 000, "
        "avec deux décimales au plus."
    ),
}


def messages_recherche(exc: ApiError) -> list[str]:
    """Un message par cause de refus, sans doublon et dans l'ordre reçu."""
    messages = [
        MESSAGES_CRENEAU.get(erreur["type"]) or MESSAGES_RECHERCHE.get(erreur["loc"][-1], erreur["msg"])
        for erreur in exc.detail
    ]
    return list(dict.fromkeys(messages))


PAR_PAGE = 20


@router.get("/items", response_class=HTMLResponse)
def list_items_page(
    request: Request,
    q: str = "",
    date_debut: str = "",
    date_fin: str = "",
    tarif_max: str = "",
    page: str = "1",
) -> HTMLResponse:
    """Les champs sont lus comme du texte, pour pouvoir réafficher une saisie que l'API refuse."""
    filtres = {
        "q": q.strip(), "date_debut": date_debut, "date_fin": date_fin, "tarif_max": tarif_max.strip(),
    }
    remplis = {nom: valeur for nom, valeur in filtres.items() if valeur}
    dates = {nom: valeur for nom, valeur in remplis.items() if nom.startswith("date_")}
    contexte: dict[str, Any] = {
        "filtres": filtres,
        "a_des_filtres": bool(remplis),
        "adresse_page": lambda numero: "/items?" + urlencode({**remplis, "page": numero}),
        "suffixe_dates": "?" + urlencode(dates) if dates else "",
        "creneau": lire_creneau(date_debut, date_fin)[0],
    }

    # 6 chiffres au plus : une page plus lointaine n'existe pas, inutile de la demander
    numero = int(page) if page.isascii() and page.isdigit() and len(page) <= 6 else 0
    demande = {
        nom: valeur.replace(",", ".") if nom == "tarif_max" else valeur for nom, valeur in remplis.items()
    }
    try:
        items, total = api_client.chercher_items(
            demande, skip=max(numero - 1, 0) * PAR_PAGE, limit=PAR_PAGE
        )
    except ApiError as exc:
        if exc.status_code != 422:
            raise
        contexte["erreurs"] = messages_recherche(exc)
        return templates.TemplateResponse(request, "items/list.html", contexte, status_code=422)

    nombre_pages = max(1, -(-total // PAR_PAGE))   # division arrondie au-dessus
    page_inconnue = not 1 <= numero <= nombre_pages
    contexte |= {
        "items": items, "total": total, "page": numero, "nombre_pages": nombre_pages,
        "page_inconnue": page_inconnue,
    }
    return templates.TemplateResponse(
        request, "items/list.html", contexte, status_code=404 if page_inconnue else 200
    )


@router.get("/items/new", response_class=HTMLResponse)
def new_item_page(request: Request, token: Token) -> HTMLResponse:
    api_client.get_me(token)   # sans compte, la connexion d'abord : sinon la saisie serait perdue à l'envoi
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
def item_detail_page(
    request: Request,
    item_id: int,
    token: Token,
    date_debut: str = "",
    date_fin: str = "",
    reservation: str = "",
) -> HTMLResponse:
    """Les dates viennent de la recherche ou de « Voir le total » : elles préremplissent le formulaire.
    `reservation` est celle qui vient d'être faite : on la confirme si elle est bien à l'utilisateur, et
    tant que le prêt n'a pas commencé."""
    contexte = contexte_detail(token, item_id, date_debut, date_fin)
    if not contexte["est_preteur"]:
        a_venir = [
            r for r in contexte["reservations"]
            if r["statut"] == "active" and r["date_debut"] >= date.today().isoformat()
        ]
        contexte["confirmee"] = next((r for r in a_venir if str(r["id"]) == reservation), None)
    return templates.TemplateResponse(request, "items/detail.html", contexte)
