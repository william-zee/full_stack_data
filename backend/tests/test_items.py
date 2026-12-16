from datetime import date
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.orm import Session

from app.core.exception import ValidationException
from app.models.avis import Avis
from app.models.item import Item
from app.models.reservation import Reservation
from app.models.user import User
from app.services.item import ItemService


def test_creer_un_item_nominal(client_alice: TestClient) -> None:
    payload = {
        "titre": "Marteau",
        "description": "Un marteau standard",
        "tarif_jour": 5.0,
        "disponible": True,
    }

    response = client_alice.post("/items", json=payload)

    assert response.status_code == 201
    assert isinstance(response.json()["id"], int)
    assert response.json()["titre"] == "Marteau"
    assert isinstance(response.json()["owner_id"], int)
    assert isinstance(response.json()["owner"]["id"], int)


def test_ac_01_1_recherche_insensible_a_la_casse_dans_titre_et_description(
    client: TestClient,
    client_alice: TestClient,
    item_velo: dict[str, int],
) -> None:
    titre = client.get("/items", params={"q": "VÉLO"})
    description = client.get("/items", params={"q": "VITESSES"})
    authentifie = client_alice.get("/items", params={"q": "vélo"})

    assert titre.status_code == 200
    assert [item["id"] for item in titre.json()] == [item_velo["id"]]
    assert description.status_code == 200
    assert [item["id"] for item in description.json()] == [item_velo["id"]]
    assert authentifie.status_code == 200
    assert [item["id"] for item in authentifie.json()] == [item_velo["id"]]


@pytest.mark.parametrize("q", [None, "", " ", " \t\n "])
def test_ac_01_2_recherche_absente_vide_ou_blanc_sans_filtre(
    client: TestClient,
    item_velo: dict[str, int],
    q: str | None,
) -> None:
    params = {} if q is None else {"q": q}

    response = client.get("/items", params=params)

    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [item_velo["id"]]


def test_ac_01_3_recherche_sans_correspondance_retourne_liste_vide(
    client: TestClient,
    item_velo: dict[str, int],
) -> None:
    response = client.get("/items", params={"q": "introuvable"})

    assert response.status_code == 200
    assert response.json() == []


def test_ac_01_4_limite_de_recherche_apres_strip(
    client: TestClient,
    item_velo: dict[str, int],
) -> None:
    accepte = client.get("/items", params={"q": f" {'x' * 100} "})
    refuse = client.get("/items", params={"q": f" {'x' * 101} "})

    assert accepte.status_code == 200
    assert refuse.status_code == 422
    assert refuse.json()["detail"] == (
        "La recherche ne peut pas dépasser 100 caractères."
    )


def test_list_items_service_normalise_q_avant_repository() -> None:
    repository = Mock()
    repository.list.return_value = []
    avis_service = Mock()
    service = ItemService(repository, avis_service)

    service.list_items(q="  perceuse  ")

    repository.list.assert_called_once_with(
        limit=100,
        skip=0,
        q="perceuse",
        disponible=None,
        owner_id=None,
    )


def test_list_items_service_refuse_terme_nettoye_superieur_a_100_caracteres() -> None:
    repository = Mock()
    service = ItemService(repository, Mock())

    with pytest.raises(ValidationException):
        service.list_items(q=f" {'x' * 101} ")

    repository.list.assert_not_called()


def test_ac_03_1_reputation_publique_avec_plusieurs_avis(
    client: TestClient,
    item_velo: dict[str, int],
    reservation_active: dict[str, int],
    db_session: Session,
) -> None:
    reservation = db_session.get(Reservation, reservation_active["id"])
    assert reservation is not None
    second_reservation = Reservation(
        item_id=item_velo["id"],
        borrower_id=reservation.borrower_id,
        date_debut=date(2026, 12, 1),
        date_fin=date(2026, 12, 2),
        statut="terminee",
    )
    db_session.add(second_reservation)
    db_session.flush()
    db_session.add_all(
        [
            Avis(reservation_id=reservation_active["id"], note=4),
            Avis(reservation_id=second_reservation.id, note=5),
        ]
    )
    db_session.flush()

    response = client.get(f"/items/{item_velo['id']}/reputation")
    assert response.status_code == 200
    assert response.json() == {"moyenne": 4.5, "nombre": 2}

    detail = client.get(f"/items/{item_velo['id']}")
    assert detail.status_code == 200
    assert detail.json()["moyenne"] == 4.5
    assert detail.json()["nombre"] == 2

    listing = client.get("/items")
    assert listing.status_code == 200
    listed_item = next(
        item for item in listing.json() if item["id"] == item_velo["id"]
    )
    assert listed_item["moyenne"] == 4.5
    assert listed_item["nombre"] == 2


def test_ac_03_1_reputation_disponible_aux_visiteurs_et_utilisateurs(
    client: TestClient,
    client_alice: TestClient,
    item_velo: dict[str, int],
) -> None:
    url = f"/items/{item_velo['id']}/reputation"

    assert client.get(url).status_code == 200
    assert client_alice.get(url).status_code == 200


def test_ac_03_1_liste_annonces_agregee_sans_requete_n_plus_un(
    client: TestClient,
    item_velo: dict[str, int],
    alice: User,
    bob: User,
    charlie: User,
    db_session: Session,
) -> None:
    for index, owner in enumerate((alice, bob, charlie)):
        db_session.add(
            Item(
                owner_id=owner.id,
                titre=f"Objet {index}",
                tarif_jour=1,
                disponible=True,
            )
        )
    db_session.flush()

    aggregate_queries: list[str] = []
    select_queries: list[str] = []

    def record_aggregate(
        connection: object,
        cursor: object,
        statement: str,
        parameters: object,
        context: object,
        executemany: bool,
    ) -> None:
        if statement.lstrip().lower().startswith("select"):
            select_queries.append(statement)
        if "avg(" in statement.lower() and "count(" in statement.lower():
            aggregate_queries.append(statement)

    connection = db_session.get_bind()
    event.listen(connection, "before_cursor_execute", record_aggregate)
    try:
        response = client.get("/items")
    finally:
        event.remove(connection, "before_cursor_execute", record_aggregate)

    assert response.status_code == 200
    assert len(response.json()) >= 4
    assert len(select_queries) == 3
    assert len(aggregate_queries) == 1


def test_ac_03_2_preteur_sans_avis_retourne_aucune_moyenne(
    client: TestClient,
    item_velo: dict[str, int],
) -> None:
    reputation = client.get(f"/items/{item_velo['id']}/reputation")
    assert reputation.status_code == 200
    assert reputation.json() == {"moyenne": None, "nombre": 0}

    detail = client.get(f"/items/{item_velo['id']}")
    assert detail.json()["moyenne"] is None
    assert detail.json()["nombre"] == 0

    listing = client.get("/items")
    listed_item = next(
        item for item in listing.json() if item["id"] == item_velo["id"]
    )
    assert listed_item["moyenne"] is None
    assert listed_item["nombre"] == 0


def test_ac_03_3_annonce_inexistante_retourne_404(
    client: TestClient,
) -> None:
    response = client.get("/items/999999/reputation")

    assert response.status_code == 404


def test_ac_02_1_liste_items_mine_retourne_uniquement_les_annonces_du_proprietaire(
    client_alice: TestClient,
    client_bob: TestClient,
    item_velo: dict[str, int],
) -> None:
    bob_item = client_bob.post(
        "/items",
        json={"titre": "Pompe", "tarif_jour": 2.0},
    ).json()

    alice_items = client_alice.get("/items?mine=true").json()
    bob_items = client_bob.get("/items?mine=true").json()

    assert [item["id"] for item in alice_items] == [item_velo["id"]]
    assert [item["id"] for item in bob_items] == [bob_item["id"]]


def test_ac_02_3_liste_items_mine_exige_un_utilisateur_authentifie(
    client: TestClient,
) -> None:
    response = client.get("/items?mine=true")

    assert response.status_code == 401


def test_liste_items_publique_conserve_son_comportement(
    client: TestClient,
    item_velo: dict[str, int],
) -> None:
    response = client.get("/items")

    assert response.status_code == 200
    assert item_velo["id"] in {item["id"] for item in response.json()}
# def test_lister_avec_skip_saute_les_premiers(client: TestClient, storage: Storage) -> None:
#     # Given : cinquante items, insérés sans passer par cinquante requêtes HTTP.
#     for i in range(1, 51):
#         storage.items[i] = {"id": i, "titre": f"Item {i}", "description": None,
#                             "tarif_jour": 5.0, "disponible": True}

#     response = client.get("/items", params={"skip": 40, "limit": 20})

#     assert [item["id"] for item in response.json()] == list(range(41, 51))


# def test_item_update_sans_champ_est_vide() -> None:
#     assert ItemUpdate().model_dump(exclude_unset=True) == {}


@pytest.mark.parametrize("terme", ["%", "_", "\\"])
def test_ac_01_1_recherche_traite_les_jokers_comme_du_texte(
    client_alice: TestClient, terme: str
) -> None:
    for titre in ("Perceuse", f"Lot {terme} special"):
        client_alice.post("/items", json={"titre": titre, "tarif_jour": 5})

    response = client_alice.get("/items", params={"q": terme})

    assert [item["titre"] for item in response.json()] == [f"Lot {terme} special"]
