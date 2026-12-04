import pytest

from app.core.exception import ForbiddenException
from app.models.item import Item
from app.repositories.item import ItemRepository
from app.services.item import ItemService


# ---------------------------------------------------------
# Helpers locaux pour créer un item / une réservation d'Alice
# ---------------------------------------------------------
@pytest.fixture()
def item_alice(client_alice):
    resp = client_alice.post("/items", json={"titre": "Vélo", "tarif_jour": 8.5})
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture()
def reservation_bob_sur_item_alice(client_bob, item_alice):
    resp = client_bob.post(
        "/reservations",
        json={
            "item_id": item_alice["id"],
            "date_debut": "2026-12-20",
            "date_fin": "2026-12-22",
        },
    )
    assert resp.status_code == 201
    return resp.json()


# ---------------------------------------------------------
# 1. GET /auth/me
# ---------------------------------------------------------
def test_auth_me_anonymous(client):
    resp = client.get("/auth/me")
    assert resp.status_code == 401
    assert resp.headers.get("www-authenticate") == "Bearer"


def test_auth_me_authenticated(client_alice, alice):
    resp = client_alice.get("/auth/me")
    assert resp.status_code == 200
    body = resp.json()
    assert body["email"] == alice.email
    assert "password_hash" not in body


# ---------------------------------------------------------
# 2. Matrice /items (GET public, POST auth, PATCH/DELETE proprio)
# ---------------------------------------------------------
def test_get_items_public(client, client_alice, client_bob, item_alice):
    for c in (client, client_alice, client_bob):
        assert c.get("/items").status_code == 200
        assert c.get(f"/items/{item_alice['id']}").status_code == 200


def test_post_item_matrix(client, client_alice, client_bob):
    payload = {"titre": "Tente", "tarif_jour": 12.0}
    assert client.post("/items", json=payload).status_code == 401
    assert client_alice.post("/items", json=payload).status_code == 201
    assert client_bob.post("/items", json=payload).status_code == 201


def test_patch_item_matrix(client, client_alice, client_bob, item_alice):
    item_id = item_alice["id"]
    payload = {"titre": "Vélo modifié"}

    assert client.patch(f"/items/{item_id}", json=payload).status_code == 401
    assert client_bob.patch(f"/items/{item_id}", json=payload).status_code == 403
    assert client_alice.patch(f"/items/{item_id}", json=payload).status_code == 200


def test_delete_item_matrix(client, client_alice, client_bob, item_alice):
    item_id = item_alice["id"]

    assert client.delete(f"/items/{item_id}").status_code == 401
    assert client_bob.delete(f"/items/{item_id}").status_code == 403
    assert client_alice.delete(f"/items/{item_id}").status_code == 204


# ---------------------------------------------------------
# 3. Usurpation d'owner_id ignorée
# ---------------------------------------------------------
def test_create_item_ignores_spoofed_owner_id(client_alice, alice, bob):
    resp = client_alice.post(
        "/items",
        json={"titre": "Perceuse", "tarif_jour": 5.0, "owner_id": bob.id},
    )
    assert resp.status_code == 201
    # L'item doit appartenir à Alice (et jamais à Bob)
    data = resp.json()
    if "owner_id" in data:
        assert data["owner_id"] == alice.id
    elif "owner" in data:
        assert data["owner"]["id"] == alice.id


# ---------------------------------------------------------
# 4. Matrice /reservations
# ---------------------------------------------------------
def test_reservations_list_and_create_auth(client, client_alice, client_bob, item_alice):
    payload = {
        "item_id": item_alice["id"],
        "date_debut": "2026-12-25",
        "date_fin": "2026-12-26",
    }
    assert client.get("/reservations").status_code == 401
    assert client.post("/reservations", json=payload).status_code == 401

    assert client_alice.get("/reservations").status_code == 200
    assert client_bob.post("/reservations", json=payload).status_code == 201


def test_cancel_reservation_anonymous_and_third_party(
    client, client_charlie, reservation_bob_sur_item_alice
):
    resa_id = reservation_bob_sur_item_alice["id"]
    payload = {"statut": "annulee"}

    # Anonyme -> 401
    assert client.patch(f"/reservations/{resa_id}", json=payload).status_code == 401
    # Tiers (ni emprunteur, ni propriétaire de l'item) -> 403
    assert client_charlie.patch(f"/reservations/{resa_id}", json=payload).status_code == 403


def test_cancel_reservation_by_borrower(client_bob, reservation_bob_sur_item_alice):
    resa_id = reservation_bob_sur_item_alice["id"]
    resp = client_bob.patch(f"/reservations/{resa_id}", json={"statut": "annulee"})
    assert resp.status_code == 200
    assert resp.json()["statut"] == "annulee"


def test_cancel_reservation_by_item_owner(client_alice, reservation_bob_sur_item_alice):
    resa_id = reservation_bob_sur_item_alice["id"]
    resp = client_alice.patch(f"/reservations/{resa_id}", json={"statut": "annulee"})
    assert resp.status_code == 200
    assert resp.json()["statut"] == "annulee"


# ---------------------------------------------------------
# 5. Login : mauvais mot de passe vs email inexistant -> même 401 et même corps
# ---------------------------------------------------------
@pytest.mark.parametrize(
    "username,password",
    [
        ("alice@esiee.fr", "mauvais-mot-de-passe"),
        ("inconnu@esiee.fr", "motdepasse-alice"),
    ],
)
def test_login_invalid_credentials_return_401(client, alice, username, password):
    resp = client.post("/auth/login", data={"username": username, "password": password})
    assert resp.status_code == 401
    assert resp.headers.get("www-authenticate") == "Bearer"


def test_login_error_body_identical(client, alice):
    resp_wrong_pwd = client.post(
        "/auth/login",
        data={"username": "alice@esiee.fr", "password": "mauvais-mot-de-passe"},
    )
    resp_unknown_email = client.post(
        "/auth/login",
        data={"username": "inconnu@esiee.fr", "password": "motdepasse-alice"},
    )
    assert resp_wrong_pwd.status_code == 401
    assert resp_unknown_email.status_code == 401
    assert resp_wrong_pwd.json() == resp_unknown_email.json()


# ---------------------------------------------------------
# 6. Test unitaire du service (sans HTTP)
# ---------------------------------------------------------
def test_service_delete_item_of_another_user_raises_forbidden(db_session, alice, bob):
    item = Item(titre="Kajak", tarif_jour=20.0, owner_id=alice.id)
    db_session.add(item)
    db_session.flush()

    service = ItemService(ItemRepository(db_session))
    with pytest.raises(ForbiddenException):
        service.delete_item(item_id=item.id, current_user_id=bob.id)