from typing import Optional, List

from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.avis import ReputationRead
from app.schemas.item import ItemCreate, ItemRead, ItemUpdate
from app.models.item import Item
from app.core.exception import (
    ForbiddenException,
    NotFoundException,
    ValidationException,
)
from app.services.avis import AvisService

class ItemService:
    # L'init prend bien le repo et non la session directement, 
    # car c'est le routeur qui crée le repo et te le passe !
    def __init__(
        self,
        repo: ItemRepository,
        avis_service: AvisService | None = None,
    ):
        self.repo = repo
        self.avis_service = (
            avis_service
            if avis_service is not None
            else AvisService(
                AvisRepository(repo.session),
                ReservationRepository(repo.session),
                repo,
            )
        )

    def _get_item(self, item_id: int) -> Item:
        item = self.repo.get(item_id)
        if not item:
            raise NotFoundException(f"L'objet avec l'id {item_id} n'existe pas.")
        return item

    def _with_reputation(
        self,
        item: Item,
        reputation: ReputationRead | None = None,
    ) -> ItemRead:
        if reputation is None:
            reputation = self.avis_service.get_reputations_by_owner_ids(
                {item.owner_id}
            ).get(item.owner_id, ReputationRead(moyenne=None, nombre=0))
        return ItemRead.model_validate(item).model_copy(
            update={
                "moyenne": reputation.moyenne,
                "nombre": reputation.nombre,
            }
        )

    def get_item(self, item_id: int) -> ItemRead:
        return self._with_reputation(self._get_item(item_id))

    # On renomme search en q et offset en skip pour correspondre à ton routeur
    def list_items(
        self,
        limit: int = 100,
        skip: int = 0,
        q: Optional[str] = None,
        disponible: Optional[bool] = None,
        owner_id: int | None = None,
    ) -> List[ItemRead]:
        terme = q.strip() if q is not None else ""
        if len(terme) > 100:
            raise ValidationException(
                "La recherche ne peut pas dépasser 100 caractères."
            )
        items = self.repo.list(
            limit=limit,
            skip=skip,
            q=terme or None,
            disponible=disponible,
            owner_id=owner_id,
        )
        reputations = self.avis_service.get_reputations_by_owner_ids(
            {item.owner_id for item in items}
        )
        return [
            self._with_reputation(
                item,
                reputations.get(item.owner_id, ReputationRead(moyenne=None, nombre=0)),
            )
            for item in items
        ]


    def create_item(self, item_in: ItemCreate, owner_id: int) -> ItemRead:
        # Plus besoin du TODO : get_current_user a déjà vérifié que l'utilisateur existe en base
        item = Item(**item_in.model_dump(), owner_id=owner_id)
        return self._with_reputation(self.repo.add(item))

    def update_item(self, item_id: int, item_in: ItemUpdate, current_user_id: int) -> ItemRead:
        item = self._get_item(item_id)
        if item.owner_id != current_user_id:
            raise ForbiddenException("Vous n'êtes pas propriétaire de cet objet")
        update_data = item_in.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(item, key, value)
        return self._with_reputation(self.repo.update(item))

    def delete_item(self, item_id: int, current_user_id: int) -> None:
        item = self._get_item(item_id)
        if item.owner_id != current_user_id:
            raise ForbiddenException("Vous n'êtes pas propriétaire de cet objet")
        self.repo.delete(item)