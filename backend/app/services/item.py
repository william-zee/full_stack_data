from typing import Optional, List
from sqlalchemy.orm import Session
from app.repositories.item import ItemRepository
from app.schemas.item import ItemCreate, ItemUpdate
from app.models.item import Item
from app.core.exception import ForbiddenException, NotFoundException

class ItemService:
    # L'init prend bien le repo et non la session directement, 
    # car c'est le routeur qui crée le repo et te le passe !
    def __init__(self, repo: ItemRepository):
        self.repo = repo

    def get_item(self, item_id: int) -> Item:
        item = self.repo.get(item_id)
        if not item:
            raise NotFoundException(f"L'objet avec l'id {item_id} n'existe pas.")
        return item

    # On renomme search en q et offset en skip pour correspondre à ton routeur
    def list_items(self, limit: int = 100, skip: int = 0, q: Optional[str] = None, disponible: Optional[bool] = None) -> List[Item]:
        return self.repo.list(limit=limit, skip=skip, q=q, disponible=disponible)


    def create_item(self, item_in: ItemCreate, owner_id: int) -> Item:
        # Plus besoin du TODO : get_current_user a déjà vérifié que l'utilisateur existe en base
        item = Item(**item_in.model_dump(), owner_id=owner_id)
        return self.repo.add(item)

    def update_item(self, item_id: int, item_in: ItemUpdate, current_user_id: int) -> Item:
        item = self.get_item(item_id)
        if item.owner_id != current_user_id:
            raise ForbiddenException("Vous n'êtes pas propriétaire de cet objet")
        update_data = item_in.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(item, key, value)
        return self.repo.update(item)

    def delete_item(self, item_id: int, current_user_id: int) -> None:
        item = self.get_item(item_id)
        if item.owner_id != current_user_id:
            raise ForbiddenException("Vous n'êtes pas propriétaire de cet objet")
        self.repo.delete(item)