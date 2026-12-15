from datetime import date

from app.repositories.reservation import ReservationRepository
from app.repositories.item import ItemRepository
from app.schemas.reservation import ReservationCreate, ReservationUpdate
from app.core.exception import NotFoundException, ConflictException, ForbiddenException


class ReservationService:
    def __init__(self, reservation_repo: ReservationRepository, item_repo: ItemRepository):
        self.reservation_repo = reservation_repo
        self.item_repo = item_repo

    def get_reservation(self, reservation_id: int):
        reservation = self.reservation_repo.get(reservation_id)
        if not reservation:
            raise NotFoundException("Réservation introuvable.")
        return reservation

    def list_reservations(
        self,
        item_id: int | None,
        skip: int,
        limit: int,
        current_user_id: int | None = None,
    ):
        return self.reservation_repo.list(
            item_id=item_id,
            skip=skip,
            limit=limit,
            user_id=current_user_id,
        )

    def create_reservation(self, payload: ReservationCreate, borrower_id: int):
        # Règle 1 : L'item doit exister
        item = self.item_repo.get(payload.item_id)
        if not item:
            raise NotFoundException("L'objet demandé n'existe pas.")

        if item.owner_id == borrower_id:
            raise ConflictException("Vous ne pouvez pas réserver votre propre objet.")

        # Règle 2 : L'item doit être disponible
        if not item.disponible:
            raise ConflictException("Cet objet n'est pas disponible à la location.")

        # Règle 3 : Pas de chevauchement avec une autre réservation active
        if self.reservation_repo.check_overlap(payload.item_id, payload.date_debut, payload.date_fin):
            raise ConflictException("Une réservation existe déjà pour ces dates.")

        # Création avec l'emprunteur issu du JWT
        return self.reservation_repo.create(
            item_id=payload.item_id,
            date_debut=payload.date_debut,
            date_fin=payload.date_fin,
            statut="active",
            borrower_id=borrower_id,
        )

    def cancel_reservation(
        self,
        reservation_id: int,
        payload: ReservationUpdate,
        current_user_id: int,
    ):
        reservation = self.get_reservation(reservation_id)
        item = self.item_repo.get(reservation.item_id)

        is_borrower = reservation.borrower_id == current_user_id
        is_item_owner = item is not None and item.owner_id == current_user_id

        if not (is_borrower or is_item_owner):
            raise ForbiddenException(
                "Seul l'emprunteur ou le propriétaire de l'objet peut annuler cette réservation."
            )

        if payload.statut != "annulee":
            raise ConflictException("Le seul statut modifiable via cette route est 'annulee'.")

        if reservation.statut != "active":
            raise ConflictException("Impossible d'annuler une réservation qui n'est plus active.")

        reservation.statut = payload.statut
        return reservation

    def close_reservation(self, reservation_id: int, current_user_id: int):
        reservation = self.get_reservation(reservation_id)
        item = self.item_repo.get(reservation.item_id)

        if item is None or item.owner_id != current_user_id:
            raise ForbiddenException(
                "Seul le propriétaire de l'objet peut clôturer cette réservation."
            )

        if reservation.statut != "active":
            raise ConflictException(
                "Impossible de clôturer une réservation qui n'est plus active."
            )

        if reservation.date_debut > date.today():
            raise ConflictException("Impossible de clôturer un prêt qui n'a pas commencé.")

        reservation.statut = "terminee"
        return reservation