from collections.abc import Iterable

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.avis import Avis
from app.models.item import Item
from app.models.reservation import Reservation


class AvisRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_reservation_id(self, reservation_id: int) -> Avis | None:
        return (
            self.db.query(Avis)
            .filter(Avis.reservation_id == reservation_id)
            .first()
        )

    def create(
        self,
        reservation_id: int,
        note: int,
        commentaire: str | None,
    ) -> Avis:
        avis = Avis(
            reservation_id=reservation_id,
            note=note,
            commentaire=commentaire,
        )
        self.db.add(avis)
        self.db.flush()
        return avis

    def get_reputations_by_owner_ids(
        self,
        owner_ids: Iterable[int],
    ) -> dict[int, tuple[float, int]]:
        owner_ids = set(owner_ids)
        if not owner_ids:
            return {}

        statement = (
            select(
                Item.owner_id,
                func.avg(Avis.note).label("moyenne"),
                func.count(Avis.id).label("nombre"),
            )
            .select_from(Avis)
            .join(Reservation, Avis.reservation_id == Reservation.id)
            .join(Item, Reservation.item_id == Item.id)
            .where(Item.owner_id.in_(owner_ids))
            .group_by(Item.owner_id)
        )
        return {
            owner_id: (float(moyenne), nombre)
            for owner_id, moyenne, nombre in self.db.execute(statement).all()
        }
