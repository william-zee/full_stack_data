from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.avis import Avis
from app.models.avis_emprunteur import AvisEmprunteur
from app.models.reservation import Reservation


def test_ac_01_1_creation_persiste_un_avis_emprunteur_unique(
    db_session: Session,
    reservation_active: dict[str, int],
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None

    avis = AvisEmprunteur(
        reservation_id=reservation.id,
        note=5,
        commentaire="Excellent emprunt",
    )
    db_session.add(avis)
    db_session.flush()

    persisted_avis = db_session.scalar(
        select(AvisEmprunteur).where(
            AvisEmprunteur.reservation_id == reservation.id
        )
    )
    assert persisted_avis is not None
    assert persisted_avis.id == avis.id
    assert persisted_avis.reservation_id == reservation.id
    assert persisted_avis.commentaire == "Excellent emprunt"
    assert persisted_avis.created_at is not None

    with pytest.raises(IntegrityError) as exc_info:
        with db_session.begin_nested():
            db_session.add(
                AvisEmprunteur(reservation_id=reservation.id, note=4)
            )
            db_session.flush()

    assert (
        exc_info.value.orig.diag.constraint_name
        == "uq_avis_emprunteur_reservation_id"
    )


@pytest.mark.parametrize("note", [0, 6])
def test_ac_01_6_contrainte_sql_note_avis_emprunteur_hors_limite(
    db_session: Session,
    reservation_active: dict[str, int],
    note: int,
) -> None:
    db_session.add(
        AvisEmprunteur(
            reservation_id=reservation_active["id"],
            note=note,
        )
    )

    with pytest.raises(IntegrityError) as exc_info:
        db_session.flush()

    assert (
        exc_info.value.orig.diag.constraint_name
        == "ck_avis_emprunteur_note_range"
    )


@pytest.mark.skip(
    reason="La normalisation du commentaire blanc sera ajoutée au schéma/service à l'étape 2."
)
def test_ac_01_1_creation_persiste_commentaire_blanc_comme_null(
    db_session: Session,
    reservation_active: dict[str, Any],
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None

    avis = AvisEmprunteur(
        reservation_id=reservation.id,
        note=5,
        commentaire=" \t ",
    )
    db_session.add(avis)
    db_session.flush()

    assert avis.commentaire is None


def test_av1_table_avis_emprunteur_ne_modifie_pas_avis_v1(
    db_session: Session,
    reservation_active: dict[str, int],
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None

    avis_v1 = Avis(
        reservation_id=reservation.id,
        note=3,
        commentaire="Avis V1",
    )
    avis_emprunteur = AvisEmprunteur(
        reservation_id=reservation.id,
        note=5,
        commentaire="Avis emprunteur",
    )
    db_session.add_all([avis_v1, avis_emprunteur])
    db_session.flush()

    assert db_session.get(Avis, avis_v1.id) is avis_v1
    assert db_session.get(AvisEmprunteur, avis_emprunteur.id) is avis_emprunteur
    assert avis_v1.commentaire == "Avis V1"
    assert avis_emprunteur.commentaire == "Avis emprunteur"
