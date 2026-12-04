import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.avis import Avis
from app.models.reservation import Reservation


def test_ac_02_1_creation_persiste_un_avis_unique(
    db_session: Session,
    reservation_active: dict[str, int],
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None

    avis = Avis(
        reservation_id=reservation.id,
        note=5,
        commentaire="Excellent loan",
    )
    db_session.add(avis)
    db_session.flush()

    persisted_avis = db_session.scalar(
        select(Avis).where(Avis.reservation_id == reservation.id)
    )
    assert persisted_avis is not None
    assert persisted_avis.id == avis.id
    assert avis.reservation_id == reservation.id

    with pytest.raises(IntegrityError) as exc_info:
        with db_session.begin_nested():
            db_session.add(Avis(reservation_id=reservation.id, note=4))
            db_session.flush()

    assert exc_info.value.orig.diag.constraint_name == "uq_avis_reservation_id"


@pytest.mark.parametrize("note", [0, 6])
def test_ac_02_4_contrainte_sql_note_hors_limite_refusee(
    db_session: Session,
    reservation_active: dict[str, int],
    note: int,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None

    db_session.add(Avis(reservation_id=reservation.id, note=note))

    with pytest.raises(IntegrityError) as exc_info:
        db_session.flush()

    assert exc_info.value.orig.diag.constraint_name == "ck_avis_note_range"
