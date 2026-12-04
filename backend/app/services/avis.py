from app.core.exception import ConflictException, ForbiddenException, NotFoundException
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.avis import AvisCreate, ReputationRead


class AvisService:
    def __init__(
        self,
        avis_repo: AvisRepository,
        reservation_repo: ReservationRepository,
        item_repo: ItemRepository,
    ):
        self.avis_repo = avis_repo
        self.reservation_repo = reservation_repo
        self.item_repo = item_repo

    def get_reputations_by_owner_ids(
        self,
        owner_ids: set[int],
    ) -> dict[int, ReputationRead]:
        reputations = self.avis_repo.get_reputations_by_owner_ids(owner_ids)
        return {
            owner_id: ReputationRead(
                moyenne=round(moyenne, 1),
                nombre=nombre,
            )
            for owner_id, (moyenne, nombre) in reputations.items()
        }

    def get_item_reputation(self, item_id: int) -> ReputationRead:
        item = self.item_repo.get(item_id)
        if item is None:
            raise NotFoundException(f"L'objet avec l'id {item_id} n'existe pas.")

        return self.get_reputations_by_owner_ids({item.owner_id}).get(
            item.owner_id,
            ReputationRead(moyenne=None, nombre=0),
        )

    def create_avis(
        self,
        reservation_id: int,
        current_user_id: int,
        data: AvisCreate,
    ):
        reservation = self.reservation_repo.get(reservation_id)
        if reservation is None:
            raise NotFoundException("Réservation introuvable.")

        if reservation.statut != "terminee":
            raise ConflictException(
                "Un avis ne peut être déposé que pour un prêt terminé."
            )

        if reservation.borrower_id != current_user_id:
            raise ForbiddenException(
                "Seul l'emprunteur de la réservation peut déposer un avis."
            )

        if self.avis_repo.get_by_reservation_id(reservation_id) is not None:
            raise ConflictException(
                "Un avis a déjà été déposé pour cette réservation."
            )

        return self.avis_repo.create(
            reservation_id=reservation_id,
            note=data.note,
            commentaire=data.commentaire,
        )

    def get_reservation_avis(self, reservation_id: int, current_user_id: int):
        reservation = self.reservation_repo.get(reservation_id)
        if reservation is None:
            raise NotFoundException("Réservation introuvable.")

        if reservation.borrower_id != current_user_id:
            raise ForbiddenException(
                "Seul l'emprunteur de la réservation peut consulter son avis."
            )

        if reservation.statut != "terminee":
            raise ConflictException("Un avis n'est disponible que pour un prêt terminé.")

        avis = self.avis_repo.get_by_reservation_id(reservation_id)
        if avis is None:
            raise NotFoundException("Aucun avis n'a encore été déposé.")
        return avis
