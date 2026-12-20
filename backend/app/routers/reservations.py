from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import CurrentUser, get_avis_service, get_reservation_service
from app.models.avis import Avis
from app.models.reservation import Reservation
from app.repositories.reservation import Role
from app.schemas.avis import AvisCreate, AvisRead
from app.schemas.identifiant import Identifiant
from app.schemas.reservation import ReservationCreate, ReservationRead, ReservationUpdate
from app.services.avis import AvisService
from app.services.reservation import ReservationService

router = APIRouter(prefix="/reservations", tags=["reservations"])

NOT_FOUND = {404: {"description": "Réservation inexistante"}}

ReservationServiceDep = Annotated[ReservationService, Depends(get_reservation_service)]
AvisServiceDep = Annotated[AvisService, Depends(get_avis_service)]


@router.get(
    "",
    response_model=list[ReservationRead],
    summary="Lister ses réservations",
    description=(
        "Les réservations dont l'utilisateur connecté est l'emprunteur ou le prêteur. "
        "Filtrable par `role` (`emprunteur` ou `preteur`) et par `item_id`, "
        "paginé par `skip` et `limit` (plafonné à 100)."
    ),
)
def list_reservations(
    current_user: CurrentUser,
    service: ReservationServiceDep,
    role: Role | None = None,
    item_id: Identifiant | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
) -> list[Reservation]:
    return service.list_reservations(
        current_user_id=current_user.id, role=role, item_id=item_id, skip=skip, limit=limit
    )


@router.post(
    "",
    response_model=ReservationRead,
    status_code=201,
    summary="Réserver un item",
    description=(
        "Crée une réservation au statut `active`. "
        "`date_fin` doit être strictement postérieure à `date_debut`, qui ne peut pas être passée."
    ),
    responses={
        404: {"description": "Item ou emprunteur inexistant"},
        409: {"description": "Item indisponible ou créneau déjà réservé"},
        422: {"description": "Dates incohérentes ou passées, ou champ invalide"},
    },
)
def create_reservation(
    payload: ReservationCreate, current_user: CurrentUser, service: ReservationServiceDep
) -> Reservation:
    return service.creer(
        item_id=payload.item_id,
        borrower_id=current_user.id,
        debut=payload.date_debut,
        fin=payload.date_fin,
    )


@router.get(
    "/{reservation_id}",
    response_model=ReservationRead,
    summary="Consulter une réservation",
    responses={**NOT_FOUND, 403: {"description": "Ni emprunteur, ni prêteur"}},
)
def get_reservation(
    current_user: CurrentUser, service: ReservationServiceDep, reservation_id: Identifiant
) -> Reservation:
    return service.consulter(reservation_id, current_user_id=current_user.id)


@router.patch(
    "/{reservation_id}",
    response_model=ReservationRead,
    summary="Annuler ou clôturer une réservation",
    description=(
        "Sur une réservation active uniquement. `annulee` : par l'emprunteur ou le prêteur, jusqu'au "
        "dernier jour du prêt. `terminee` : par le prêteur, dès le premier jour, quand le matériel est rendu."
    ),
    responses={
        **NOT_FOUND,
        403: {"description": "L'utilisateur n'a pas le droit de faire ce changement"},
        409: {"description": "Réservation déjà annulée ou terminée, prêt pas encore commencé ou déjà fini"},
    },
)
def update_reservation(
    payload: ReservationUpdate,
    current_user: CurrentUser,
    service: ReservationServiceDep,
    reservation_id: Identifiant,
) -> Reservation:
    return service.changer_statut(reservation_id, payload.statut, current_user_id=current_user.id)


@router.post(
    "/{reservation_id}/avis",
    response_model=AvisRead,
    status_code=201,
    summary="Donner son avis sur un prêt terminé",
    description="Par l'emprunteur, une seule fois par prêt. Un avis ne se modifie pas.",
    responses={
        **NOT_FOUND,
        403: {"description": "L'utilisateur n'est pas l'emprunteur"},
        409: {"description": "Prêt non terminé, ou avis déjà donné"},
    },
)
def create_avis(
    payload: AvisCreate,
    current_user: CurrentUser,
    service: AvisServiceDep,
    reservation_id: Identifiant,
) -> Avis:
    return service.noter(
        reservation_id,
        note=payload.note,
        commentaire=payload.commentaire,
        current_user_id=current_user.id,
    )
