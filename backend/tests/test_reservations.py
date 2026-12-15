from typing import Any
from fastapi.testclient import TestClient

from datetime import date
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.reservation import Reservation
from app.models.user import User


def test_annuler_une_reservation_deja_annulee_renvoie_409(
    client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    reservation_id = reservation_active["id"]

    # Given : Bob annule une première fois sa réservation.
    first = client_bob.patch(
        f"/reservations/{reservation_id}", json={"statut": "annulee"}
    )
    assert first.status_code == 200

    # When : Bob tente d'annuler une seconde fois.
    response = client_bob.patch(
        f"/reservations/{reservation_id}", json={"statut": "annulee"}
    )

    # Then : l'API refuse avec 409 Conflict.
    assert response.status_code == 409


def test_ac_01_1_proprietaire_cloture_reservation_active(
    client_alice: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client_alice.patch(
        f"/reservations/{reservation_active['id']}/cloturer"
    )

    assert response.status_code == 200
    assert response.json()["statut"] == "terminee"


def test_ac_01_2_cloture_reservation_inexistante_inactive_terminee_refusee(
    client_alice: TestClient,
    reservation_active: dict[str, Any],
    db_session,
) -> None:
    assert client_alice.patch("/reservations/999999/cloturer").status_code == 404

    reservation = db_session.query(Reservation).filter_by(
        id=reservation_active["id"]
    ).one()
    reservation.statut = "terminee"
    db_session.flush()
    assert (
        client_alice.patch(
            f"/reservations/{reservation_active['id']}/cloturer"
        ).status_code
        == 409
    )

    reservation.statut = "annulee"
    db_session.flush()
    assert (
        client_alice.patch(
            f"/reservations/{reservation_active['id']}/cloturer"
        ).status_code
        == 409
    )


def test_ac_01_2_cloture_reservation_par_anonyme_emprunteur_ou_tiers_refusee(
    client: TestClient,
    client_bob: TestClient,
    client_charlie: TestClient,
    reservation_active: dict[str, Any],
) -> None:
    url = f"/reservations/{reservation_active['id']}/cloturer"

    assert client.patch(url).status_code == 401
    assert client_bob.patch(url).status_code == 403
    assert client_charlie.patch(url).status_code == 403


def test_ac_01_2_cloture_deja_effectuee_ne_change_pas_reservation(
    client_alice: TestClient, reservation_active: dict[str, Any]
) -> None:
    url = f"/reservations/{reservation_active['id']}/cloturer"

    assert client_alice.patch(url).status_code == 200
    assert client_alice.patch(url).status_code == 409
    assert (
        client_alice.get(f"/reservations/{reservation_active['id']}").json()[
            "statut"
        ]
        == "terminee"
    )


def test_ac_03_1_liste_reservations_mine_retourne_celles_de_l_emprunteur(
    client_bob: TestClient,
    reservation_active: dict[str, Any],
) -> None:
    response = client_bob.get("/reservations?mine=true")

    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [reservation_active["id"]]
    assert response.json()[0]["borrower_id"] == reservation_active["borrower_id"]


def test_ac_02_1_liste_reservations_mine_inclut_les_reservations_des_annonces_du_proprietaire(
    client_alice: TestClient,
    reservation_active: dict[str, Any],
) -> None:
    response = client_alice.get("/reservations?mine=true")

    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [reservation_active["id"]]
    assert response.json()[0]["borrower_id"] == reservation_active["borrower_id"]


def test_ac_02_3_et_03_4_liste_reservations_mine_exclut_les_tiers(
    client_charlie: TestClient,
    reservation_active: dict[str, Any],
) -> None:
    response = client_charlie.get("/reservations?mine=true")

    assert response.status_code == 200
    assert response.json() == []


def test_reservation_mine_ne_duplique_pas_une_reservation_avec_deux_roles(
    client_alice: TestClient,
    db_session: Session,
    alice: User,
    item_velo: dict[str, int],
) -> None:
    # Insertion directe : l'API interdit désormais de réserver son propre objet,
    # mais des réservations de ce type peuvent déjà exister en base.
    reservation = Reservation(
        item_id=item_velo["id"],
        borrower_id=alice.id,
        date_debut=date(2027, 1, 1),
        date_fin=date(2027, 1, 2),
    )
    db_session.add(reservation)
    db_session.flush()

    response = client_alice.get("/reservations?mine=true")

    assert response.status_code == 200
    matches = [item for item in response.json() if item["id"] == reservation.id]
    assert len(matches) == 1
    assert matches[0]["borrower_id"] == alice.id


# from datetime import date
# from typing import Any
# import pytest
# from fastapi.testclient import TestClient

# from app.routers import reservations


# def test_reservation_dans_le_passe_est_refusee(
#     client: TestClient, item_velo: dict[str, Any], monkeypatch: pytest.MonkeyPatch
# ) -> None:
#     # Given : "aujourd'hui" est fixé, quel que soit le jour où la suite tourne.
#     monkeypatch.setattr(reservations, "aujourd_hui", lambda: date(2026, 9, 10))

#     response = client.post("/reservations", json={
#         "item_id": item_velo["id"], "date_debut": "2026-09-01", "date_fin": "2026-09-05",
#     })

#     assert response.status_code == 422 
# # from typing import Any
# from unittest.mock import Mock

# import pytest
# from fastapi.testclient import TestClient

# from app.routers import reservations


# def test_annulation_envoie_une_notification(
#     client: TestClient, monkeypatch: pytest.MonkeyPatch, reservation_active: dict[str, Any]
# ) -> None:
#     notifier = Mock()
#     monkeypatch.setattr(reservations, "envoyer_notification_annulation", notifier)

#     response = client.post(f"/reservations/{reservation_active['id']}/annuler")

#     assert response.status_code == 200
#     notifier.assert_called_once_with(reservation_id=reservation_active["id"])
# def test_annulation_reussit_meme_si_la_notification_echoue(
#     client: TestClient, monkeypatch: pytest.MonkeyPatch, reservation_active: dict[str, Any]
# ) -> None:
#     notifier = Mock(side_effect=ConnectionError("serveur mail injoignable"))
#     monkeypatch.setattr(reservations, "envoyer_notification_annulation", notifier)

#     response = client.post(f"/reservations/{reservation_active['id']}/annuler")

#     assert response.status_code == 200