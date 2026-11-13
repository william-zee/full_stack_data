from app.repositories.reservation import ReservationRepository
from app.repositories.item import ItemRepository
from app.schemas.reservation import ReservationCreate, ReservationUpdate
from app.core.exception import NotFoundException, ConflictException

class ReservationService:
    def __init__(self, reservation_repo: ReservationRepository, item_repo: ItemRepository):
        self.reservation_repo = reservation_repo
        self.item_repo = item_repo

    def get_reservation(self, reservation_id: int):
        reservation = self.reservation_repo.get(reservation_id)
        if not reservation:
            raise NotFoundException("Réservation introuvable.")
        return reservation

    def list_reservations(self, item_id: int | None, skip: int, limit: int):
        return self.reservation_repo.list(item_id, skip, limit)

    def create_reservation(self, payload: ReservationCreate):
        # Règle 1 : L'item doit exister
        item = self.item_repo.get(payload.item_id)
        if not item:
            raise NotFoundException("L'objet demandé n'existe pas.")

        # Règle 2 : L'item doit être disponible
        if not item.disponible:
            raise ConflictException("Cet objet n'est pas disponible à la location.")

        # Règle 3 : Pas de chevauchement avec une autre réservation active
        if self.reservation_repo.check_overlap(payload.item_id, payload.date_debut, payload.date_fin):
            raise ConflictException("Une réservation existe déjà pour ces dates.")

        # Création (statut 'active' par défaut)
        # Création (statut 'active' par défaut et emprunteur temporaire)
        return self.reservation_repo.create(
            item_id=payload.item_id,
            date_debut=payload.date_debut,
            date_fin=payload.date_fin,
            statut="active",
            borrower_id=1  
        )

    def cancel_reservation(self, reservation_id: int, payload: ReservationUpdate):
        reservation = self.get_reservation(reservation_id)

        if payload.statut != "annulee":
            raise ConflictException("Le seul statut modifiable via cette route est 'annulee'.")

        # Règle 4 : On ne peut annuler qu'une réservation active
        if reservation.statut != "active":
            raise ConflictException("Impossible d'annuler une réservation qui n'est plus active.")

        reservation.statut = payload.statut
        return reservation