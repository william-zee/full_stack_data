from app.core.exception import ConflictException, ForbiddenException, NotFoundException
from app.repositories.avis import AvisRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.avis import AvisCreate


class AvisService:
    def __init__(
        self,
        avis_repo: AvisRepository,
        reservation_repo: ReservationRepository,
    ):
        self.avis_repo = avis_repo
        self.reservation_repo = reservation_repo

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
