from fastapi import APIRouter, Depends, Query, Path, status
from sqlalchemy.orm import Session

# Import de la connexion à la base et de l'authentification
from app.api.deps import get_db, get_current_user, CurrentUser

# Imports de tes nouvelles couches
from app.schemas.reservation import ReservationCreate, ReservationRead, ReservationUpdate
from app.services.reservation import ReservationService
from app.repositories.reservation import ReservationRepository
from app.repositories.item import ItemRepository

router = APIRouter(
    prefix="/reservations",
    tags=["reservations"],
    dependencies=[Depends(get_current_user)],  # Toutes les routes exigent un JWT valide
)

# ---------------------------------------------------------
# Injection de dépendance : on prépare le Service
# ---------------------------------------------------------
def get_reservation_service(db: Session = Depends(get_db)) -> ReservationService:
    res_repo = ReservationRepository(db)
    item_repo = ItemRepository(db)
    return ReservationService(res_repo, item_repo)

# ---------------------------------------------------------
# Les 4 routes du contrat (qui appellent juste le Service)
# ---------------------------------------------------------

@router.post("", response_model=ReservationRead, status_code=status.HTTP_201_CREATED)
def create_reservation(
    payload: ReservationCreate,
    current_user: CurrentUser,
    service: ReservationService = Depends(get_reservation_service),
):
    return service.create_reservation(payload, borrower_id=current_user.id)


@router.get("", response_model=list[ReservationRead], status_code=status.HTTP_200_OK)
def list_reservations(
    current_user: CurrentUser,
    item_id: int | None = Query(default=None, description="Filtrer par item_id", ge=1),
    mine: bool = Query(default=False, description="Limiter aux réservations liées à l'utilisateur connecté"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    service: ReservationService = Depends(get_reservation_service),
):
    return service.list_reservations(
        item_id=item_id,
        skip=skip,
        limit=limit,
        current_user_id=current_user.id if mine else None,
    )


@router.get("/{id}", response_model=ReservationRead, status_code=status.HTTP_200_OK)
def get_reservation(
    id: int = Path(ge=1),
    service: ReservationService = Depends(get_reservation_service),
):
    return service.get_reservation(id)


@router.patch("/{id}", response_model=ReservationRead, status_code=status.HTTP_200_OK)
def update_reservation(
    payload: ReservationUpdate,
    current_user: CurrentUser,
    id: int = Path(ge=1),
    service: ReservationService = Depends(get_reservation_service),
):
    return service.cancel_reservation(
        reservation_id=id,
        payload=payload,
        current_user_id=current_user.id,
    )


@router.patch(
    "/{reservation_id}/cloturer",
    response_model=ReservationRead,
    status_code=status.HTTP_200_OK,
)
def close_reservation(
    current_user: CurrentUser,
    reservation_id: int = Path(ge=1),
    service: ReservationService = Depends(get_reservation_service),
):
    return service.close_reservation(
        reservation_id=reservation_id,
        current_user_id=current_user.id,
    )