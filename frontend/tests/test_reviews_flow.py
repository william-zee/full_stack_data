import base64
import html
import json
import os
import unittest
from unittest.mock import patch

os.environ.setdefault("API_BASE_URL", "http://backend")

from fastapi.testclient import TestClient

from app.api_client import ApiError, api_client
from app.main import app


def display_token(user_id: int) -> str:
    payload = base64.urlsafe_b64encode(
        json.dumps({"sub": str(user_id)}).encode()
    ).decode().rstrip("=")
    return f"header.{payload}.signature"


class ReviewsFlowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)
        self.item = {
            "id": 7,
            "owner_id": 10,
            "titre": "Perceuse",
            "description": None,
            "tarif_jour": 5,
            "disponible": True,
        }
        self.reservation = {
            "id": 23,
            "item_id": 7,
            "statut": "terminee",
            "date_debut": "2026-11-01",
            "date_fin": "2026-11-02",
        }
        self.patches = [
            patch.object(api_client, "get_item", return_value=self.item),
            patch.object(
                api_client,
                "get_item_reputation",
                return_value={"moyenne": 4.25, "nombre": 4},
            ),
            patch.object(
                api_client, "list_reservations", return_value=[self.reservation]
            ),
            patch.object(api_client, "create_reservation"),
            patch.object(api_client, "get_avis"),
            patch.object(api_client, "close_reservation"),
            patch.object(api_client, "create_avis"),
        ]
        self.mocks = [item.start() for item in self.patches]
        (
            self.get_item,
            self.get_reputation,
            self.list_reservations,
            self.create_reservation,
            self.get_avis,
            self.close,
            self.create_avis,
        ) = self.mocks

    def tearDown(self) -> None:
        for item in reversed(self.patches):
            item.stop()
        self.client.close()

    def test_public_reputation_and_borrower_form_are_displayed(self) -> None:
        self.get_avis.side_effect = ApiError(404, "Aucun avis")
        self.client.cookies.set("access_token", display_token(20))

        response = self.client.get("/items/7")

        self.assertEqual(response.status_code, 200)
        self.assertIn("4.2 / 5", response.text)
        self.assertIn("4 avis", response.text)
        self.assertIn('action="/reservations/23/avis"', response.text)
        self.assertIn("Déposer mon avis", response.text)

    def test_public_page_explains_missing_reputation(self) -> None:
        self.get_reputation.return_value = {"moyenne": None, "nombre": 0}

        response = self.client.get("/items/7")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Aucune réputation établie", response.text)
        self.assertNotIn("/ 5</strong>", response.text)

    def test_detail_page_renders_when_reputation_is_missing(self) -> None:
        with patch(
            "app.routers.items.get_item_detail_context",
            return_value={
                "item": self.item,
                "reservations": [
                    {
                        "id": 23,
                        "date_debut": "2026-11-01",
                        "date_fin": "2026-11-02",
                        "statut": "terminee",
                    }
                ],
            },
        ):
            response = self.client.get("/items/7")

        self.assertEqual(response.status_code, 200)

    def test_optional_form_context_renders_with_strict_undefined(self) -> None:
        self.client.cookies.set("access_token", display_token(10))
        self.assertEqual(self.client.get("/items/new").status_code, 200)
        self.assertEqual(self.client.get("/connexion").status_code, 200)
        self.assertEqual(self.client.get("/inscription").status_code, 200)

    def test_owner_sees_close_button_for_active_reservation(self) -> None:
        self.reservation["statut"] = "active"
        self.client.cookies.set("access_token", display_token(10))

        response = self.client.get("/items/7")

        self.assertEqual(response.status_code, 200)
        self.assertIn('action="/reservations/23/cloturer"', response.text)
        self.assertIn(">Clôturer</button>", response.text)

    def test_published_review_is_read_back_without_edit_actions(self) -> None:
        self.get_avis.return_value = {
            "id": 3,
            "reservation_id": 23,
            "note": 5,
            "commentaire": "Très bien",
        }
        self.client.cookies.set("access_token", display_token(20))

        response = self.client.get("/items/7")

        self.assertIn("Votre avis : 5 / 5", response.text)
        self.assertIn("Très bien", response.text)
        self.assertNotIn('action="/reservations/23/avis"', response.text)

    def test_review_submission_calls_api_and_redirects(self) -> None:
        token = display_token(20)
        self.client.cookies.set("access_token", token)

        response = self.client.post(
            "/reservations/23/avis",
            data={"item_id": "7", "note": "4", "commentaire": "  Bon prêt  "},
            follow_redirects=False,
        )

        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["location"], "/items/7?avis=ok")
        self.create_avis.assert_called_once_with(
            23, note=4, commentaire="Bon prêt", token=token
        )

    def test_missing_note_is_sent_to_api_and_shown_as_validation_error(self) -> None:
        token = display_token(20)
        self.client.cookies.set("access_token", token)
        self.create_avis.side_effect = ApiError(422, "note obligatoire")
        self.get_avis.side_effect = ApiError(403, "Pas emprunteur")

        response = self.client.post(
            "/reservations/23/avis",
            data={"item_id": "7", "commentaire": ""},
        )

        self.assertEqual(response.status_code, 422)
        self.assertIn("note entière de 1 à 5", response.text)
        self.create_avis.assert_called_once_with(
            23, note=None, commentaire="", token=token
        )

    def test_owner_can_submit_close_action(self) -> None:
        token = display_token(10)
        self.client.cookies.set("access_token", token)

        response = self.client.post(
            "/reservations/23/cloturer",
            data={"item_id": "7"},
            follow_redirects=False,
        )

        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["location"], "/items/7?cloture=ok")
        self.close.assert_called_once_with(23, token=token)

    def test_reservation_validation_error_renders_reputation(self) -> None:
        token = display_token(20)
        self.client.cookies.set("access_token", token)
        self.create_reservation.side_effect = ApiError(422, "Dates invalides")

        response = self.client.post(
            "/items/7/reservations",
            data={"date_debut": "2026-11-01", "date_fin": "2026-11-02"},
        )

        self.assertEqual(response.status_code, 422)
        self.assertIn("4.2 / 5", response.text)
        self.assertIn("4 avis", response.text)
        self.get_reputation.assert_called_once_with(7)

    def test_action_errors_are_shown_to_the_user(self) -> None:
        self.client.cookies.set("access_token", display_token(20))
        cases = [
            (400, "demande n'a pas pu être traitée"),
            (401, "session a expiré"),
            (403, "pas l'autorisation"),
            (404, "n'existe plus"),
            (409, "n'est plus possible"),
            (422, "note entière de 1 à 5"),
        ]
        for status_code, message in cases:
            with self.subTest(status_code=status_code):
                self.create_avis.side_effect = ApiError(status_code, "Erreur API")
                self.get_avis.side_effect = ApiError(403, "Pas emprunteur")
                response = self.client.post(
                    "/reservations/23/avis",
                    data={"item_id": "7", "note": "4", "commentaire": ""},
                )
                self.assertEqual(response.status_code, status_code)
                self.assertIn(message, html.unescape(response.text))
                self.assertIn("4.2 / 5", response.text)
                self.create_avis.side_effect = None


if __name__ == "__main__":
    unittest.main()
