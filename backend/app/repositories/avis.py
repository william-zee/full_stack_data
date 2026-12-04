from sqlalchemy.orm import Session

from app.models.avis import Avis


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
