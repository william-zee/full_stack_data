from datetime import date
from typing import List
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.models.item import Item
from app.models.reservation import Reservation

class ReservationRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, reservation_id: int):
        return self.db.query(Reservation).filter(Reservation.id == reservation_id).first()

    def list(
        self,
        item_id: int | None = None,
        skip: int = 0,
        limit: int = 10,
        user_id: int | None = None,
    ):
        query = self.db.query(Reservation)
        if item_id is not None:
            query = query.filter(Reservation.item_id == item_id)
        if user_id is not None:
            query = query.join(Reservation.item).filter(
                or_(
                    Reservation.borrower_id == user_id,
                    Item.owner_id == user_id,
                )
            )
        return query.order_by(Reservation.id).offset(skip).limit(limit).all()

    def list_active_or_completed_for_item_owner(
        self,
        owner_id: int,
    ) -> List[Reservation]:
        return (
            self.db.query(Reservation)
            .join(Reservation.item)
            .filter(
                Item.owner_id == owner_id,
                Reservation.statut.in_(("active", "terminee")),
            )
            .order_by(Reservation.id)
            .all()
        )

    def check_overlap(self, item_id: int, date_debut: date, date_fin: date) -> bool:
        overlap = self.db.query(Reservation).filter(
            Reservation.item_id == item_id,
            Reservation.statut == 'active',  # Seules les réservations actives comptent
            Reservation.date_debut < date_fin,
            Reservation.date_fin > date_debut
        ).first()
        return overlap is not None

    def create(self, **kwargs):
        reservation = Reservation(**kwargs)
        self.db.add(reservation)
        self.db.flush()  # Assigne un ID sans faire de commit
        return reservation