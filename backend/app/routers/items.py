from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from app.api.deps import CurrentUser, get_avis_service, get_item_service, get_reservation_service
from app.models.avis import Avis
from app.models.item import Item
from app.models.reservation import Reservation
from app.repositories.item import FiltresItems
from app.schemas.avis import AvisRead
from app.schemas.identifiant import Identifiant
from app.schemas.item import ItemCreate, ItemRead, ItemRecherche, ItemUpdate
from app.schemas.reservation import CreneauRead
from app.schemas.texte import Texte
from app.services.avis import AvisService
from app.services.item import ItemService
from app.services.reservation import ReservationService

router = APIRouter(prefix="/items", tags=["items"])

NOT_FOUND = {404: {"description": "Item inexistant"}}

AvisServiceDep = Annotated[AvisService, Depends(get_avis_service)]
ItemServiceDep = Annotated[ItemService, Depends(get_item_service)]
ReservationServiceDep = Annotated[ReservationService, Depends(get_reservation_service)]


@router.get(
    "",
    response_model=list[ItemRead],
    summary="Lister le matériel",
    description=(
        "Du plus récent au plus ancien. `q` : chaque mot doit être dans le titre ou la "
        "description. Avec `date_debut` et `date_fin`, seulement le matériel que l'on "
        "pourrait réserver sur ce créneau."
    ),
    responses={200: {"headers": {"X-Total-Count": {
        "description": "Nombre total de résultats, toutes pages confondues", "schema": {"type": "integer"},
    }}}},
)
def list_items(
    service: ItemServiceDep, recherche: Annotated[ItemRecherche, Query()], response: Response
) -> list[Item]:
    filtres = FiltresItems(**recherche.model_dump(exclude={"skip", "limit"}))
    response.headers["X-Total-Count"] = str(service.compter(filtres))
    return service.list_items(filtres, skip=recherche.skip, limit=recherche.limit)


# ATTENTION : cette route littérale doit rester AVANT "/{item_id}".
# Déclarée après, "/items/search" serait capturé par "/items/{item_id}",
# qui tenterait de convertir "search" en entier et renverrait 422.
@router.get(
    "/search",
    response_model=list[ItemRead],
    summary="Rechercher du matériel par mot",
    description="Dans le titre ou la description, sans tenir compte de la casse. `q` est obligatoire.",
)
def search_items(
    service: ItemServiceDep, q: Annotated[Texte, Query(min_length=1, max_length=120)]
) -> list[Item]:
    return service.list_items(FiltresItems(q=q))


@router.get(
    "/{item_id}",
    response_model=ItemRead,
    summary="Consulter un item",
    responses=NOT_FOUND,
)
def get_item(service: ItemServiceDep, item_id: Identifiant) -> Item:
    return service.get(item_id)


@router.get(
    "/{item_id}/creneaux",
    response_model=list[CreneauRead],
    summary="Lister les créneaux déjà réservés",
    description="Public : uniquement les dates en cours ou à venir, jamais l'emprunteur.",
    responses=NOT_FOUND,
)
def list_creneaux(service: ReservationServiceDep, item_id: Identifiant) -> list[Reservation]:
    return service.creneaux_occupes(item_id)


@router.get(
    "/{item_id}/avis",
    response_model=list[AvisRead],
    summary="Lister les avis sur un item",
    description="Public, du plus récent au plus ancien. L'auteur n'est connu que par son nom affiché.",
    responses=NOT_FOUND,
)
def list_avis(
    service: AvisServiceDep,
    item_id: Identifiant,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
) -> list[Avis]:
    return service.list_avis(item_id, skip=skip, limit=limit)


@router.post(
    "",
    response_model=ItemRead,
    status_code=201,
    summary="Publier un item",
    description="Crée un item et lui attribue un identifiant. Les champs inconnus sont refusés.",
)
def create_item(payload: ItemCreate, current_user: CurrentUser, service: ItemServiceDep) -> Item:
    return service.create(payload.model_dump(), owner_id=current_user.id)


@router.put(
    "/{item_id}",
    response_model=ItemRead,
    summary="Remplacer un item",
    description="Remplace **tous** les champs. Un champ omis reprend sa valeur par défaut.",
    responses=NOT_FOUND,
)
def replace_item(
    payload: ItemCreate, current_user: CurrentUser, service: ItemServiceDep, item_id: Identifiant
) -> Item:
    return service.update(item_id, payload.model_dump(), current_user_id=current_user.id)


@router.patch(
    "/{item_id}",
    response_model=ItemRead,
    summary="Modifier partiellement un item",
    description="Ne modifie que les champs réellement transmis ; les autres sont laissés intacts.",
    responses=NOT_FOUND,
)
def update_item(
    payload: ItemUpdate, current_user: CurrentUser, service: ItemServiceDep, item_id: Identifiant
) -> Item:
    return service.update(
        item_id, payload.model_dump(exclude_unset=True), current_user_id=current_user.id
    )


@router.delete(
    "/{item_id}",
    status_code=204,
    response_class=Response,
    summary="Supprimer un item",
    description="Supprime un item qui n'a jamais été réservé. Réponse sans corps.",
    responses={
        204: {"description": "Item supprimé"},
        409: {"description": "Item déjà réservé, même si la réservation est annulée ou terminée"},
        **NOT_FOUND,
    },
)
def delete_item(current_user: CurrentUser, service: ItemServiceDep, item_id: Identifiant) -> None:
    service.delete(item_id, current_user_id=current_user.id)
