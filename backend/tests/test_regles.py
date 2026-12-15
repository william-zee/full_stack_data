from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient


@pytest.mark.parametrize(
    "champs",
    [{"tarif_jour": -1}, {"tarif_jour": 0}, {"titre": ""}, {"titre": "x" * 121}],
)
def test_creation_item_invalide_renvoie_422(
    client_alice: TestClient, champs: dict[str, Any]
) -> None:
    payload = {"titre": "Vélo", "tarif_jour": 5, **champs}
    assert client_alice.post("/items", json=payload).status_code == 422


@pytest.mark.parametrize("champ", ["titre", "tarif_jour", "disponible"])
def test_modification_item_avec_null_renvoie_422(
    client_alice: TestClient, item_velo: dict[str, Any], champ: str
) -> None:
    response = client_alice.patch(f"/items/{item_velo['id']}", json={champ: None})
    assert response.status_code == 422


def test_inscription_nom_trop_long_renvoie_422(client: TestClient) -> None:
    response = client.post(
        "/auth/register",
        json={
            "email": "long@esiee.fr",
            "password": "motdepasse-long",
            "display_name": "x" * 81,
        },
    )
    assert response.status_code == 422


def test_reserver_son_propre_objet_renvoie_409(
    client_alice: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client_alice.post(
        "/reservations",
        json={
            "item_id": item_velo["id"],
            "date_debut": "2027-06-01",
            "date_fin": "2027-06-05",
        },
    )
    assert response.status_code == 409


def test_cloturer_un_pret_non_commence_renvoie_409(
    client_alice: TestClient, client_bob: TestClient, item_velo: dict[str, Any]
) -> None:
    debut = date.today() + timedelta(days=30)
    reservation = client_bob.post(
        "/reservations",
        json={
            "item_id": item_velo["id"],
            "date_debut": debut.isoformat(),
            "date_fin": (debut + timedelta(days=2)).isoformat(),
        },
    ).json()
    response = client_alice.patch(f"/reservations/{reservation['id']}/cloturer")
    assert response.status_code == 409
