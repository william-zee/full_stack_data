from collections.abc import Iterable
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.avis_emprunteur import AvisEmprunteur
from app.models.reservation import Reservation


class AvisEmprunteurRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        reservation_id: int,
        note: int,
        commentaire: str | None,
    ) -> AvisEmprunteur:
        avis = AvisEmprunteur(
            reservation_id=reservation_id,
            note=note,
            commentaire=commentaire,
        )
        self.db.add(avis)
        self.db.flush()
        return avis

    def get_by_reservation_id(self, reservation_id: int) -> AvisEmprunteur | None:
        return self.db.scalar(
            select(AvisEmprunteur).where(
                AvisEmprunteur.reservation_id == reservation_id
            )
        )

    def get_by_reservation_ids(
        self,
        reservation_ids: Iterable[int],
    ) -> list[AvisEmprunteur]:
        reservation_ids = set(reservation_ids)
        if not reservation_ids:
            return []

        statement = (
            select(AvisEmprunteur)
            .where(AvisEmprunteur.reservation_id.in_(reservation_ids))
            .order_by(AvisEmprunteur.reservation_id)
        )
        return list(self.db.scalars(statement).all())

    def get_reputations_by_borrower_ids(
        self,
        borrower_ids: Iterable[int],
    ) -> dict[int, tuple[float, int]]:
        borrower_ids = set(borrower_ids)
        if not borrower_ids:
            return {}

        statement = (
            select(
                Reservation.borrower_id,
                func.avg(AvisEmprunteur.note).label("moyenne"),
                func.count(AvisEmprunteur.id).label("nombre"),
            )
            .select_from(AvisEmprunteur)
            .join(
                Reservation,
                AvisEmprunteur.reservation_id == Reservation.id,
            )
            .where(Reservation.borrower_id.in_(borrower_ids))
            .group_by(Reservation.borrower_id)
        )
        return {
            borrower_id: (float(moyenne), nombre)
            for borrower_id, moyenne, nombre in self.db.execute(statement).all()
        }

    def get_comments_by_borrower_ids(
        self,
        borrower_ids: Iterable[int],
    ) -> dict[int, list[tuple[int, str, datetime]]]:
        borrower_ids = set(borrower_ids)
        if not borrower_ids:
            return {}

        statement = (
            select(
                Reservation.borrower_id,
                AvisEmprunteur.note,
                AvisEmprunteur.commentaire,
                AvisEmprunteur.created_at,
            )
            .select_from(AvisEmprunteur)
            .join(
                Reservation,
                AvisEmprunteur.reservation_id == Reservation.id,
            )
            .where(
                Reservation.borrower_id.in_(borrower_ids),
                AvisEmprunteur.commentaire.is_not(None),
            )
            .order_by(
                Reservation.borrower_id,
                AvisEmprunteur.created_at.desc(),
                AvisEmprunteur.id.desc(),
            )
        )

        comments: dict[int, list[tuple[int, str, datetime]]] = {}
        for borrower_id, note, commentaire, created_at in self.db.execute(statement):
            if commentaire is not None:
                comments.setdefault(borrower_id, []).append((note, commentaire, created_at))
        return comments
