import os
import unittest
from unittest.mock import patch

os.environ.setdefault("API_BASE_URL", "http://backend")

from fastapi.testclient import TestClient

from app.api_client import ApiError, api_client
from app.main import app


class ItemSearchTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)
        self.list_items = patch.object(api_client, "list_items")
        self.list_items_mock = self.list_items.start()

    def tearDown(self) -> None:
        self.list_items.stop()
        self.client.close()

    def test_search_form_and_results_keep_query(self) -> None:
        self.list_items_mock.return_value = [
            {
                "id": 7,
                "titre": "Perceuse",
                "tarif_jour": 5,
                "disponible": True,
            }
        ]

        response = self.client.get("/items?q=Perceuse")

        self.assertEqual(response.status_code, 200)
        self.assertIn('name="q"', response.text)
        self.assertIn('value="Perceuse"', response.text)
        self.assertIn(">Rechercher</button>", response.text)
        self.assertIn(">Réinitialiser</a>", response.text)
        self.assertIn("Perceuse", response.text)
        self.list_items_mock.assert_called_once_with(q="Perceuse")

    def test_empty_query_is_passed_and_does_not_show_search_empty_message(self) -> None:
        self.list_items_mock.return_value = []

        response = self.client.get("/items")

        self.assertEqual(response.status_code, 200)
        self.assertIn('value=""', response.text)
        self.assertIn("Aucun objet pour le moment.", response.text)
        self.assertNotIn(
            "Aucune annonce ne correspond à votre recherche.", response.text
        )
        self.list_items_mock.assert_called_once_with(q="")

    def test_no_matches_displays_search_specific_message(self) -> None:
        self.list_items_mock.return_value = []

        response = self.client.get("/items?q=introuvable")

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "Aucune annonce ne correspond à votre recherche.", response.text
        )
        self.assertNotIn("Aucun objet pour le moment.", response.text)

    def test_validation_error_is_shown_and_query_is_preserved(self) -> None:
        self.list_items_mock.side_effect = ApiError(
            422, "La recherche ne peut pas dépasser 100 caractères."
        )

        response = self.client.get(f"/items?q={'x' * 101}")

        self.assertEqual(response.status_code, 422)
        self.assertIn(
            "La recherche ne peut pas dépasser 100 caractères.", response.text
        )
        self.assertIn(f'value="{"x" * 101}"', response.text)
        self.assertNotIn(
            "Aucune annonce ne correspond à votre recherche.", response.text
        )


if __name__ == "__main__":
    unittest.main()
