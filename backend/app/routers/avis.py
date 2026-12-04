from fastapi import APIRouter, Depends, Path, status
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_current_user, get_db
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.avis import AvisCreate, AvisRead
from app.services.avis import AvisService

router = APIRouter(
    prefix="/reservations/{reservation_id}/avis",
    tags=["avis"],
    dependencies=[Depends(get_current_user)],
)


def get_avis_service(db: Session = Depends(get_db)) -> AvisService:
    return AvisService(
        AvisRepository(db),
        ReservationRepository(db),
        ItemRepository(db),
    )


@router.post("", response_model=AvisRead, status_code=status.HTTP_201_CREATED)
def create_avis(
    payload: AvisCreate,
    current_user: CurrentUser,
    reservation_id: int = Path(ge=1),
    service: AvisService = Depends(get_avis_service),
):
    return service.create_avis(
        reservation_id=reservation_id,
        current_user_id=current_user.id,
        data=payload,
    )


@router.get("", response_model=AvisRead, status_code=status.HTTP_200_OK)
def get_reservation_avis(
    current_user: CurrentUser,
    reservation_id: int = Path(ge=1),
    service: AvisService = Depends(get_avis_service),
):
    return service.get_reservation_avis(
        reservation_id=reservation_id,
        current_user_id=current_user.id,
    )
