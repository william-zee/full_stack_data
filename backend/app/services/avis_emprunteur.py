from typing import TypedDict

from app.core.exception import ConflictException, ForbiddenException, NotFoundException
from app.repositories.avis_emprunteur import AvisEmprunteurRepository
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.avis_emprunteur import (
    AvisEmprunteurCreate,
    AvisEmprunteurRead,
    CommentaireAvisEmprunteurRead,
    ReputationEmprunteurRead,
)


class AvisEmprunteurOwnerData(TypedDict):
    avis_par_reservation: dict[int, AvisEmprunteurRead]
    reputations_par_emprunteur: dict[int, ReputationEmprunteurRead]


class AvisEmprunteurService:
    def __init__(
        self,
        avis_emprunteur_repo: AvisEmprunteurRepository,
        reservation_repo: ReservationRepository,
        item_repo: ItemRepository,
    ):
        self.avis_emprunteur_repo = avis_emprunteur_repo
        self.reservation_repo = reservation_repo
        self.item_repo = item_repo

    def create_avis_emprunteur(
        self,
        reservation_id: int,
        current_user_id: int,
        data: AvisEmprunteurCreate,
    ):
        reservation = self.reservation_repo.get(reservation_id)
        if reservation is None:
            raise NotFoundException("Réservation introuvable.")

        if reservation.statut != "terminee":
            raise ConflictException(
                "Un avis ne peut être déposé que pour un prêt terminé."
            )

        item = self.item_repo.get(reservation.item_id)
        if item is None:
            raise NotFoundException("L'objet associé à la réservation est introuvable.")

        if item.owner_id != current_user_id:
            raise ForbiddenException(
                "Seul le propriétaire de l'objet peut déposer un avis emprunteur."
            )

        if (
            self.avis_emprunteur_repo.get_by_reservation_id(reservation_id)
            is not None
        ):
            raise ConflictException(
                "Un avis a déjà été déposé pour cette réservation."
            )

        return self.avis_emprunteur_repo.create(
            reservation_id=reservation_id,
            note=data.note,
            commentaire=data.commentaire,
        )

    def get_avis_emprunteurs_pour_preteur(
        self,
        current_user_id: int,
    ) -> AvisEmprunteurOwnerData:
        reservations = (
            self.reservation_repo.list_active_or_completed_for_item_owner(
                current_user_id
            )
        )
        borrower_ids = {reservation.borrower_id for reservation in reservations}
        completed_reservation_ids = {
            reservation.id
            for reservation in reservations
            if reservation.statut == "terminee"
        }

        avis_par_reservation = {
            avis.reservation_id: AvisEmprunteurRead.model_validate(avis)
            for avis in self.avis_emprunteur_repo.get_by_reservation_ids(
                completed_reservation_ids
            )
        }
        reputation_agregee = (
            self.avis_emprunteur_repo.get_reputations_by_borrower_ids(borrower_ids)
        )
        commentaires = self.avis_emprunteur_repo.get_comments_by_borrower_ids(
            borrower_ids
        )

        reputations_par_emprunteur: dict[int, ReputationEmprunteurRead] = {}
        for borrower_id in borrower_ids:
            moyenne, nombre = reputation_agregee.get(
                borrower_id,
                (None, 0),
            )
            reputations_par_emprunteur[borrower_id] = ReputationEmprunteurRead(
                moyenne=round(moyenne, 1) if moyenne is not None else None,
                nombre=nombre,
                commentaires=[
                    CommentaireAvisEmprunteurRead(
                        note=note,
                        commentaire=commentaire,
                        created_at=created_at,
                    )
                    for note, commentaire, created_at in commentaires.get(
                        borrower_id,
                        [],
                    )
                ],
            )

        return {
            "avis_par_reservation": avis_par_reservation,
            "reputations_par_emprunteur": reputations_par_emprunteur,
        }
