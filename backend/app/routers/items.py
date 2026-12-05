from fastapi import APIRouter, Depends, Path, Query, Response, status
from sqlalchemy.orm import Session
from app.schemas.item import ItemCreate, ItemRead, ItemUpdate

# ATTENTION: Adapte l'import de get_db selon ton projet (ex: app.core.database ou app.api.dependencies)
from app.api.deps import CREDENTIALS_EXCEPTION, OptionalCurrentUser, get_db
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.avis import ReputationRead
from app.services.avis import AvisService
from app.services.item import ItemService

router = APIRouter(prefix="/items", tags=["items"])


def get_avis_service(db: Session = Depends(get_db)) -> AvisService:
    return AvisService(
        AvisRepository(db),
        ReservationRepository(db),
        ItemRepository(db),
    )


def get_item_service(
    db: Session = Depends(get_db),
    avis_service: AvisService = Depends(get_avis_service),
) -> ItemService:
    return ItemService(ItemRepository(db), avis_service)
    

@router.get("", response_model=list[ItemRead], status_code=status.HTTP_200_OK)
def list_items(
    current_user: OptionalCurrentUser,
    q: str | None = Query(
        default=None,
        description="Recherche textuelle insensible à la casse dans le titre et la description",
    ),
    disponible: bool | None = Query(default=None, description="Filtrer par disponibilité"),
    mine: bool = Query(default=False, description="Limiter aux annonces de l'utilisateur connecté"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    service: ItemService = Depends(get_item_service)
):
    if mine and current_user is None:
        raise CREDENTIALS_EXCEPTION

    return service.list_items(
        q=q,
        disponible=disponible,
        skip=skip,
        limit=limit,
        owner_id=current_user.id if mine and current_user is not None else None,
    )

# @router.post("", response_model=ItemRead, status_code=status.HTTP_201_CREATED)
# def create_item(payload: ItemCreate, service: ItemService = Depends(get_item_service)):
#     return service.create_item(payload)

@router.get("/{item_id}", response_model=ItemRead, status_code=status.HTTP_200_OK)
def get_item(item_id: int = Path(ge=1), service: ItemService = Depends(get_item_service)):
    return service.get_item(item_id)


@router.get(
    "/{item_id}/reputation",
    response_model=ReputationRead,
    status_code=status.HTTP_200_OK,
)
def get_item_reputation(
    item_id: int = Path(ge=1),
    service: AvisService = Depends(get_avis_service),
):
    return service.get_item_reputation(item_id)

# @router.patch("/{item_id}", response_model=ItemRead, status_code=status.HTTP_200_OK)
# def update_item(payload: ItemUpdate, item_id: int = Path(ge=1), service: ItemService = Depends(get_item_service)):
#     return service.update_item(item_id, payload)

# @router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
# def delete_item(item_id: int = Path(ge=1), service: ItemService = Depends(get_item_service)):
#     service.delete_item(item_id)
#     return Response(status_code=status.HTTP_204_NO_CONTENT)
from app.api.deps import CurrentUser

# GET /items et GET /items/{item_id} restent inchangés (publics)

@router.post("", response_model=ItemRead, status_code=201)
def create_item(
    data: ItemCreate,
    current_user: CurrentUser,
    service: ItemService = Depends(get_item_service),
):
    return service.create_item(item_in=data, owner_id=current_user.id)

@router.patch("/{item_id}", response_model=ItemRead)  
def update_item(
    item_id: int,
    data: ItemUpdate,
    current_user: CurrentUser,
    service: ItemService = Depends(get_item_service),
):
    return service.update_item(item_id=item_id, item_in=data, current_user_id=current_user.id)

@router.delete("/{item_id}", status_code=204)
def delete_item(
    item_id: int,
    current_user: CurrentUser,
    service: ItemService = Depends(get_item_service),
):
    service.delete_item(item_id=item_id, current_user_id=current_user.id)