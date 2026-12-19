from fastapi import APIRouter, Depends, Path, status
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_current_user, get_db
from app.repositories.avis_emprunteur import AvisEmprunteurRepository
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.avis_emprunteur import (
    AvisEmprunteurCreate,
    AvisEmprunteurOwnerRead,
    AvisEmprunteurRead,
)
from app.services.avis_emprunteur import AvisEmprunteurService

router = APIRouter()

reservations_router = APIRouter(
    prefix="/reservations",
    tags=["avis-emprunteur"],
    dependencies=[Depends(get_current_user)],
)

mon_espace_router = APIRouter(
    prefix="/mon-espace",
    tags=["avis-emprunteur"],
    dependencies=[Depends(get_current_user)],
)


def get_avis_emprunteur_service(
    db: Session = Depends(get_db),
) -> AvisEmprunteurService:
    return AvisEmprunteurService(
        AvisEmprunteurRepository(db),
        ReservationRepository(db),
        ItemRepository(db),
    )


@reservations_router.post(
    "/{reservation_id}/avis-emprunteur",
    response_model=AvisEmprunteurRead,
    status_code=status.HTTP_201_CREATED,
)
def create_avis_emprunteur(
    payload: AvisEmprunteurCreate,
    current_user: CurrentUser,
    reservation_id: int = Path(ge=1),
    service: AvisEmprunteurService = Depends(get_avis_emprunteur_service),
):
    return service.create_avis_emprunteur(
        reservation_id=reservation_id,
        current_user_id=current_user.id,
        data=payload,
    )


@mon_espace_router.get(
    "/avis-emprunteurs",
    response_model=AvisEmprunteurOwnerRead,
    status_code=status.HTTP_200_OK,
)
def get_avis_emprunteurs_pour_preteur(
    current_user: CurrentUser,
    service: AvisEmprunteurService = Depends(get_avis_emprunteur_service),
):
    return service.get_avis_emprunteurs_pour_preteur(
        current_user_id=current_user.id,
    )


router.include_router(reservations_router)
router.include_router(mon_espace_router)
