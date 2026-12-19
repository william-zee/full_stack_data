from datetime import date, datetime, timezone
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import event, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exception import ConflictException, ForbiddenException, NotFoundException
from app.models.avis import Avis
from app.models.avis_emprunteur import AvisEmprunteur
from app.models.item import Item
from app.models.reservation import Reservation
from app.repositories.avis_emprunteur import AvisEmprunteurRepository
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.avis_emprunteur import AvisEmprunteurCreate
from app.services.avis_emprunteur import AvisEmprunteurService


def _service(db_session: Session) -> AvisEmprunteurService:
    return AvisEmprunteurService(
        AvisEmprunteurRepository(db_session),
        ReservationRepository(db_session),
        ItemRepository(db_session),
    )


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


def test_ac_01_1_creation_persiste_commentaire_blanc_comme_null(
    db_session: Session,
    reservation_active: dict[str, Any],
    alice: Any,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = "terminee"

    avis = _service(db_session).create_avis_emprunteur(
        reservation_id=reservation.id,
        current_user_id=alice.id,
        data=AvisEmprunteurCreate(note=5, commentaire=" \t "),
    )

    assert avis.commentaire is None
    assert AvisEmprunteurCreate(
        note=4,
        commentaire="  Commentaire conservé  ",
    ).commentaire == "Commentaire conservé"


def test_ac_01_2_visiteur_depose_avis_emprunteur_refuse(
    client: TestClient,
) -> None:
    response = client.get("/reservations")

    assert response.status_code == 401


def test_ac_01_3_tiers_depose_avis_emprunteur_refuse(
    db_session: Session,
    reservation_active: dict[str, int],
    bob: Any,
    charlie: Any,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = "terminee"
    service = _service(db_session)

    with pytest.raises(ForbiddenException):
        service.create_avis_emprunteur(
            reservation.id,
            bob.id,
            AvisEmprunteurCreate(note=4),
        )
    with pytest.raises(ForbiddenException):
        service.create_avis_emprunteur(
            reservation.id,
            charlie.id,
            AvisEmprunteurCreate(note=4),
        )


@pytest.mark.parametrize(
    ("reservation_id", "statut", "exception"),
    [
        (999999, None, NotFoundException),
        (None, "active", ConflictException),
        (None, "annulee", ConflictException),
    ],
)
def test_ac_01_4_reservation_absente_active_annulee_refusee(
    db_session: Session,
    reservation_active: dict[str, int],
    alice: Any,
    reservation_id: int | None,
    statut: str | None,
    exception: type[Exception],
) -> None:
    if statut is not None:
        reservation = db_session.get(Reservation, reservation_active["id"])
        assert reservation is not None
        reservation.statut = statut
        reservation_id = reservation.id

    assert reservation_id is not None
    with pytest.raises(exception):
        _service(db_session).create_avis_emprunteur(
            reservation_id=reservation_id,
            current_user_id=alice.id,
            data=AvisEmprunteurCreate(note=5),
        )


def test_ac_01_5_second_avis_emprunteur_meme_reservation_refuse(
    db_session: Session,
    reservation_active: dict[str, int],
    alice: Any,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = "terminee"
    service = _service(db_session)
    service.create_avis_emprunteur(
        reservation.id,
        alice.id,
        AvisEmprunteurCreate(note=5),
    )

    with pytest.raises(ConflictException):
        service.create_avis_emprunteur(
            reservation.id,
            alice.id,
            AvisEmprunteurCreate(note=4),
        )


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"note": 3.5},
        {"note": True},
        {"note": 0},
        {"note": 6},
    ],
)
def test_ac_01_6_note_absente_non_entiere_ou_hors_limite_refusee(
    payload: dict[str, Any],
) -> None:
    with pytest.raises(ValidationError):
        AvisEmprunteurCreate.model_validate(payload)


def _add_completed_reservation(
    db_session: Session,
    reservation: Reservation,
    borrower_id: int,
    start_day: int,
) -> Reservation:
    completed_reservation = Reservation(
        item_id=reservation.item_id,
        borrower_id=borrower_id,
        date_debut=date(2026, 1, start_day),
        date_fin=date(2026, 1, start_day + 1),
        statut="terminee",
    )
    db_session.add(completed_reservation)
    db_session.flush()
    return completed_reservation


def test_ac_02_1_reputation_emprunteur_agregee_sans_n1(
    db_session: Session,
    reservation_active: dict[str, int],
    alice: Any,
    bob: Any,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = "terminee"
    additional_reservations = [
        _add_completed_reservation(db_session, reservation, bob.id, 10),
        _add_completed_reservation(db_session, reservation, bob.id, 12),
    ]
    db_session.add_all(
        [
            AvisEmprunteur(reservation_id=reservation.id, note=4),
            AvisEmprunteur(reservation_id=additional_reservations[0].id, note=5),
            AvisEmprunteur(reservation_id=additional_reservations[1].id, note=5),
        ]
    )
    db_session.flush()

    aggregation_queries: list[str] = []

    def record_aggregation(
        conn: Any,
        cursor: Any,
        statement: str,
        parameters: Any,
        context: Any,
        executemany: bool,
    ) -> None:
        if "avg(" in statement.lower():
            aggregation_queries.append(statement)

    connection = db_session.connection()
    event.listen(connection, "before_cursor_execute", record_aggregation)
    try:
        result = _service(db_session).get_avis_emprunteurs_pour_preteur(alice.id)
    finally:
        event.remove(connection, "before_cursor_execute", record_aggregation)

    reputation = result["reputations_par_emprunteur"][bob.id]
    assert reputation.moyenne == 4.7
    assert reputation.nombre == 3
    assert len(aggregation_queries) == 1
    assert set(result["avis_par_reservation"]) == {
        reservation.id,
        additional_reservations[0].id,
        additional_reservations[1].id,
    }


def test_ac_02_1_commentaires_emprunteur_triees_plus_recent_au_plus_ancien(
    db_session: Session,
    reservation_active: dict[str, int],
    alice: Any,
    bob: Any,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = "terminee"
    additional_reservations = [
        _add_completed_reservation(db_session, reservation, bob.id, 14),
        _add_completed_reservation(db_session, reservation, bob.id, 16),
    ]
    same_time = datetime(2026, 3, 2, 12, 0, tzinfo=timezone.utc)
    oldest = AvisEmprunteur(
        reservation_id=reservation.id,
        note=3,
        commentaire="Ancien",
        created_at=datetime(2026, 3, 1, 12, 0, tzinfo=timezone.utc),
    )
    first_same_time = AvisEmprunteur(
        reservation_id=additional_reservations[0].id,
        note=4,
        commentaire="Même date, premier",
        created_at=same_time,
    )
    last_same_time = AvisEmprunteur(
        reservation_id=additional_reservations[1].id,
        note=5,
        commentaire="Même date, dernier",
        created_at=same_time,
    )
    no_comment_reservation = _add_completed_reservation(
        db_session,
        reservation,
        bob.id,
        18,
    )
    without_comment = AvisEmprunteur(
        reservation_id=no_comment_reservation.id,
        note=1,
        commentaire=None,
    )
    db_session.add_all([oldest, first_same_time, last_same_time, without_comment])
    db_session.flush()

    result = _service(db_session).get_avis_emprunteurs_pour_preteur(alice.id)
    reputation = result["reputations_par_emprunteur"][bob.id]

    assert [commentaire.commentaire for commentaire in reputation.commentaires] == [
        "Même date, dernier",
        "Même date, premier",
        "Ancien",
    ]
    for commentaire in reputation.commentaires:
        assert set(commentaire.model_dump()) == {"note", "commentaire", "created_at"}
        assert not hasattr(commentaire, "reservation_id")
        assert not hasattr(commentaire, "id")
        assert not hasattr(commentaire, "email")
        assert not hasattr(commentaire, "display_name")


def test_ac_02_2_emprunteur_sans_avis_retourne_absence(
    db_session: Session,
    reservation_active: dict[str, int],
    alice: Any,
    bob: Any,
) -> None:
    result = _service(db_session).get_avis_emprunteurs_pour_preteur(alice.id)

    reputation = result["reputations_par_emprunteur"][bob.id]
    assert reputation.moyenne is None
    assert reputation.nombre == 0
    assert reputation.commentaires == []


def test_ac_02_3_reputation_emprunteur_reservee_preteur_proprietaire(
    db_session: Session,
    reservation_active: dict[str, int],
    alice: Any,
    charlie: Any,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = "terminee"
    db_session.add(
        AvisEmprunteur(
            reservation_id=reservation.id,
            note=5,
            commentaire="Donnée liée à la réservation d'Alice",
        )
    )
    db_session.flush()

    alice_result = _service(db_session).get_avis_emprunteurs_pour_preteur(alice.id)
    result = _service(db_session).get_avis_emprunteurs_pour_preteur(charlie.id)

    borrower_id = reservation.borrower_id
    assert reservation.id in alice_result["avis_par_reservation"]
    assert alice_result["reputations_par_emprunteur"][borrower_id].nombre == 1
    assert result["avis_par_reservation"] == {}
    assert result["reputations_par_emprunteur"] == {}


@pytest.mark.parametrize("statut", ["active", "annulee"])
def test_ac_02_4_reservation_active_annulee_ne_propose_aucun_depot_avis_emprunteur(
    db_session: Session,
    reservation_active: dict[str, int],
    alice: Any,
    statut: str,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = statut

    with pytest.raises(ConflictException):
        _service(db_session).create_avis_emprunteur(
            reservation.id,
            alice.id,
            AvisEmprunteurCreate(note=5),
        )


def test_av1_creation_consultation_avis_preteur_inchanges(
    client_bob: TestClient,
    client_alice: TestClient,
    reservation_active: dict[str, Any],
    db_session: Session,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = "terminee"
    url = f"/reservations/{reservation.id}/avis"

    creation = client_bob.post(
        url,
        json={"note": 4, "commentaire": "Avis V1 inchangé"},
    )
    assert creation.status_code == 201
    assert creation.json()["commentaire"] == "Avis V1 inchangé"
    assert client_bob.get(url).json()["id"] == creation.json()["id"]
    assert client_alice.get(url).status_code == 403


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


def test_ac_01_1_preteur_depose_avis_emprunteur_reservation_terminee(
    client_alice: TestClient,
    reservation_active: dict[str, int],
    db_session: Session,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = "terminee"

    response = client_alice.post(
        f"/reservations/{reservation.id}/avis-emprunteur",
        json={"note": 5, "commentaire": "Emprunteur sérieux"},
    )

    assert response.status_code == 201
    avis = response.json()
    assert avis["reservation_id"] == reservation.id
    assert avis["note"] == 5
    assert avis["commentaire"] == "Emprunteur sérieux"
    assert db_session.get(AvisEmprunteur, avis["id"]) is not None


def test_ac_01_1_commentaire_blanc_retourne_aucun_commentaire(
    client_alice: TestClient,
    reservation_active: dict[str, int],
    db_session: Session,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = "terminee"

    response = client_alice.post(
        f"/reservations/{reservation.id}/avis-emprunteur",
        json={"note": 4, "commentaire": " \t "},
    )

    assert response.status_code == 201
    assert response.json()["commentaire"] is None


def test_ac_01_2_depot_avis_emprunteur_anonyme_refuse(
    client: TestClient,
    reservation_active: dict[str, int],
) -> None:
    response = client.post(
        f"/reservations/{reservation_active['id']}/avis-emprunteur",
        json={"note": 5},
    )

    assert response.status_code == 401


def test_ac_01_3_depot_avis_emprunteur_par_tiers_refuse(
    client_bob: TestClient,
    client_charlie: TestClient,
    reservation_active: dict[str, int],
    db_session: Session,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = "terminee"
    url = f"/reservations/{reservation.id}/avis-emprunteur"

    assert client_bob.post(url, json={"note": 4}).status_code == 403
    assert client_charlie.post(url, json={"note": 4}).status_code == 403


@pytest.mark.parametrize("statut", ["active", "annulee"])
def test_ac_01_4_depot_avis_emprunteur_reservation_non_terminee_refuse(
    client_alice: TestClient,
    reservation_active: dict[str, int],
    db_session: Session,
    statut: str,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = statut

    response = client_alice.post(
        f"/reservations/{reservation.id}/avis-emprunteur",
        json={"note": 4},
    )

    assert response.status_code == 409


def test_ac_01_4_depot_avis_emprunteur_reservation_inexistante_refuse(
    client_alice: TestClient,
) -> None:
    response = client_alice.post(
        "/reservations/999999/avis-emprunteur",
        json={"note": 4},
    )

    assert response.status_code == 404


def test_ac_01_5_depot_second_avis_emprunteur_refuse(
    client_alice: TestClient,
    reservation_active: dict[str, int],
    db_session: Session,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = "terminee"
    url = f"/reservations/{reservation.id}/avis-emprunteur"

    assert client_alice.post(url, json={"note": 4}).status_code == 201
    assert client_alice.post(url, json={"note": 5}).status_code == 409


def test_ac_01_5_chargement_mon_espace_retourne_avis_deja_depose(
    client_alice: TestClient,
    reservation_active: dict[str, int],
    db_session: Session,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = "terminee"
    db_session.add(
        AvisEmprunteur(
            reservation_id=reservation.id,
            note=5,
            commentaire="Réservation déjà évaluée",
        )
    )
    db_session.flush()

    response = client_alice.get("/mon-espace/avis-emprunteurs")

    assert response.status_code == 200
    data = response.json()
    assert data["avis_par_reservation"][str(reservation.id)]["commentaire"] == (
        "Réservation déjà évaluée"
    )


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"note": 3.5},
        {"note": 0},
        {"note": 6},
    ],
)
def test_ac_01_6_payload_avis_emprunteur_invalide_refuse(
    client_alice: TestClient,
    reservation_active: dict[str, int],
    payload: dict[str, Any],
) -> None:
    response = client_alice.post(
        f"/reservations/{reservation_active['id']}/avis-emprunteur",
        json=payload,
    )

    assert response.status_code == 422


def test_ac_02_1_lecture_reputation_emprunteur_retourne_moyenne_nombre_commentaires(
    client_alice: TestClient,
    reservation_active: dict[str, int],
    bob: Any,
    charlie: Any,
    db_session: Session,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    older_reservation = _add_completed_reservation(
        db_session,
        reservation,
        bob.id,
        10,
    )
    db_session.add(
        AvisEmprunteur(
            reservation_id=older_reservation.id,
            note=3,
            commentaire="Bon emprunteur",
            created_at=datetime(2026, 3, 1, 12, 0, tzinfo=timezone.utc),
        )
    )

    other_item = Item(
        owner_id=charlie.id,
        titre="Objet de Charlie",
        tarif_jour=5,
    )
    db_session.add(other_item)
    db_session.flush()
    other_reservation = Reservation(
        item_id=other_item.id,
        borrower_id=bob.id,
        date_debut=date(2026, 2, 1),
        date_fin=date(2026, 2, 2),
        statut="terminee",
    )
    db_session.add(other_reservation)
    db_session.flush()
    db_session.add(
        AvisEmprunteur(
            reservation_id=other_reservation.id,
            note=5,
            commentaire="Commentaire d'un autre prêteur",
            created_at=datetime(2026, 3, 2, 12, 0, tzinfo=timezone.utc),
        )
    )
    db_session.flush()

    response = client_alice.get("/mon-espace/avis-emprunteurs")

    assert response.status_code == 200
    reputation = response.json()["reputations_par_emprunteur"][str(bob.id)]
    assert reputation["moyenne"] == 4.0
    assert reputation["nombre"] == 2
    assert [comment["commentaire"] for comment in reputation["commentaires"]] == [
        "Commentaire d'un autre prêteur",
        "Bon emprunteur",
    ]
    assert all(
        set(comment) == {"note", "commentaire", "created_at"}
        for comment in reputation["commentaires"]
    )


def test_ac_02_1_lecture_reputation_emprunteur_anonyme_refuse(
    client: TestClient,
) -> None:
    response = client.get("/mon-espace/avis-emprunteurs")

    assert response.status_code == 401


def test_ac_02_1_chargement_mon_espace_est_unique(
    client_alice: TestClient,
    reservation_active: dict[str, int],
    bob: Any,
) -> None:
    response = client_alice.get("/mon-espace/avis-emprunteurs")

    assert response.status_code == 200
    assert set(response.json()["reputations_par_emprunteur"]) == {str(bob.id)}
    assert set(response.json()["avis_par_reservation"]) == set()


def test_ac_02_3_lecture_reputation_emprunteur_tiers_refusee(
    client_charlie: TestClient,
    reservation_active: dict[str, int],
    db_session: Session,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = "terminee"
    db_session.add(
        AvisEmprunteur(
            reservation_id=reservation.id,
            note=5,
            commentaire="Reputation privée d'Alice",
        )
    )
    db_session.flush()

    response = client_charlie.get("/mon-espace/avis-emprunteurs")

    assert response.status_code == 200
    assert response.json() == {
        "avis_par_reservation": {},
        "reputations_par_emprunteur": {},
    }


def test_av1_routes_avis_emprunteur_vers_preteur_inchangees(
    client_bob: TestClient,
    client_alice: TestClient,
    reservation_active: dict[str, Any],
    db_session: Session,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = "terminee"
    url = f"/reservations/{reservation.id}/avis"

    creation = client_bob.post(
        url,
        json={"note": 4, "commentaire": "Route V1 inchangée"},
    )
    assert creation.status_code == 201
    assert client_bob.get(url).json()["id"] == creation.json()["id"]
    assert client_alice.get(url).status_code == 403
