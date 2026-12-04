from typing import Any

import pytest
from fastapi.testclient import TestClient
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


def test_ac_02_1_emprunteur_depose_avis_apres_cloture(
    client_bob: TestClient,
    reservation_active: dict[str, Any],
    db_session: Session,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = "terminee"

    response = client_bob.post(
        f"/reservations/{reservation.id}/avis",
        json={"note": 5, "commentaire": "Très bon emprunt"},
    )

    assert response.status_code == 201
    avis = response.json()
    assert avis["reservation_id"] == reservation.id
    assert avis["note"] == 5
    assert avis["commentaire"] == "Très bon emprunt"
    assert db_session.get(Avis, avis["id"]) is not None


def test_avis_existant_est_lisible_uniquement_par_emprunteur(
    client_bob: TestClient,
    client_alice: TestClient,
    reservation_active: dict[str, Any],
    db_session: Session,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = "terminee"
    url = f"/reservations/{reservation.id}/avis"

    assert client_bob.get(url).status_code == 404
    assert client_alice.get(url).status_code == 403

    creation = client_bob.post(url, json={"note": 4, "commentaire": "Très bien"})
    assert creation.status_code == 201

    lecture = client_bob.get(url)
    assert lecture.status_code == 200
    assert lecture.json()["id"] == creation.json()["id"]
    assert lecture.json()["commentaire"] == "Très bien"
    assert client_alice.get(url).status_code == 403


def test_ac_02_1_avis_ne_peut_pas_etre_modifie_ou_supprime(
    client_bob: TestClient,
    reservation_active: dict[str, Any],
    db_session: Session,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = "terminee"
    url = f"/reservations/{reservation.id}/avis"
    assert client_bob.post(url, json={"note": 4}).status_code == 201

    assert client_bob.put(url, json={"note": 1}).status_code in {404, 405}
    assert client_bob.patch(url, json={"note": 1}).status_code in {404, 405}
    assert client_bob.delete(url).status_code in {404, 405}


def test_ac_02_2_avis_sur_reservation_inexistante_refuse(
    client_bob: TestClient,
) -> None:
    response = client_bob.post(
        "/reservations/999999/avis",
        json={"note": 5},
    )

    assert response.status_code == 404


@pytest.mark.parametrize("statut", ["active", "annulee"])
def test_ac_02_2_avis_sur_reservation_non_terminee_annulee_refuse(
    client_bob: TestClient,
    reservation_active: dict[str, Any],
    db_session: Session,
    statut: str,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = statut

    response = client_bob.post(
        f"/reservations/{reservation.id}/avis",
        json={"note": 5},
    )

    assert response.status_code == 409


def test_ac_02_2_second_avis_refuse(
    client_bob: TestClient,
    reservation_active: dict[str, Any],
    db_session: Session,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = "terminee"
    url = f"/reservations/{reservation.id}/avis"

    assert client_bob.post(url, json={"note": 5}).status_code == 201
    assert client_bob.post(url, json={"note": 3}).status_code == 409


def test_ac_02_3_avis_anonyme_refuse(
    client: TestClient,
    reservation_active: dict[str, Any],
) -> None:
    response = client.post(
        f"/reservations/{reservation_active['id']}/avis",
        json={"note": 5},
    )

    assert response.status_code == 401


def test_ac_02_3_avis_par_proprietaire_ou_tiers_refuse(
    client_alice: TestClient,
    client_charlie: TestClient,
    reservation_active: dict[str, Any],
    db_session: Session,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = "terminee"
    url = f"/reservations/{reservation.id}/avis"
    payload = {"note": 5}

    assert client_alice.post(url, json=payload).status_code == 403
    assert client_charlie.post(url, json=payload).status_code == 403


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"note": 3.5},
        {"note": 0},
        {"note": 6},
    ],
)
def test_ac_02_4_note_absente_non_entiere_ou_hors_intervalle_refusee(
    client_bob: TestClient,
    reservation_active: dict[str, Any],
    payload: dict[str, Any],
) -> None:
    response = client_bob.post(
        f"/reservations/{reservation_active['id']}/avis",
        json=payload,
    )

    assert response.status_code == 422


def test_ac_02_1_commentaire_blanc_est_enregistre_comme_null(
    client_bob: TestClient,
    reservation_active: dict[str, Any],
    db_session: Session,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = "terminee"

    response = client_bob.post(
        f"/reservations/{reservation.id}/avis",
        json={"note": 4, "commentaire": " \t "},
    )

    assert response.status_code == 201
    assert response.json()["commentaire"] is None
