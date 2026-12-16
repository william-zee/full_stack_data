from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload
from typing import Optional, List
from app.models.item import Item

class ItemRepository:
    def __init__(self, session: Session):
        self.session = session

    def get(self, item_id: int) -> Optional[Item]:
        return self.session.get(Item, item_id)

    # Remplacement de 'search' par 'q' et de 'offset' par 'skip'
    def list(
        self,
        limit: int = 100,
        skip: int = 0,
        q: Optional[str] = None,
        disponible: Optional[bool] = None,
        owner_id: int | None = None,
    ) -> List[Item]:
        stmt = select(Item).options(selectinload(Item.owner))
        if q:
            # % et _ saisis par l'utilisateur sont cherchés littéralement.
            echappe = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            terme = f"%{echappe}%"
            stmt = stmt.where(
                or_(
                    Item.titre.ilike(terme, escape="\\"),
                    Item.description.ilike(terme, escape="\\"),
                )
            )
        if disponible is not None:
            stmt = stmt.where(Item.disponible == disponible)
        if owner_id is not None:
            stmt = stmt.where(Item.owner_id == owner_id)

        # SQLAchemy utilise bien limit() et offset(), on lui passe nos variables limit et skip
        stmt = stmt.order_by(Item.id).limit(limit).offset(skip)
        
        return list(self.session.execute(stmt).scalars().all())

    def add(self, item: Item) -> Item:
        self.session.add(item)
        self.session.flush() 
        return item

    def delete(self, item: Item) -> None:
        self.session.delete(item)
    def update(self, item: Item) -> Item:
        self.session.commit()
        self.session.refresh(item)
        return item