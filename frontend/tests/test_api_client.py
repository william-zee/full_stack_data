import os
from unittest import TestCase
from unittest.mock import call, patch

import httpx

os.environ.setdefault("API_BASE_URL", "http://backend")

from app.api_client import api_client


class ApiClientContractTests(TestCase):
    def test_feature_endpoints_match_backend_contract(self) -> None:
        reservation = {
            "item_id": 7,
            "date_debut": "2026-11-01",
            "date_fin": "2026-11-02",
        }
        with patch.object(
            api_client._http,
            "request",
            return_value=httpx.Response(200, json={}),
        ) as request:
            api_client.list_items(limit=20, q="Perceuse")
            api_client.get_item(7)
            api_client.list_reservations(7, token="jwt")
            api_client.create_reservation(reservation, token="jwt")
            api_client.cancel_reservation(23, token="jwt")
            api_client.close_reservation(23, token="jwt")
            api_client.create_avis(
                23,
                note=5,
                commentaire="Bon prêt",
                token="jwt",
            )
            api_client.get_avis(23, token="jwt")
            api_client.get_item_reputation(7)

        self.assertEqual(
            request.call_args_list,
            [
                call(
                    "GET",
                    "/items",
                    headers={},
                    params={"limit": 20, "q": "Perceuse"},
                ),
                call("GET", "/items/7", headers={}),
                call(
                    "GET",
                    "/reservations",
                    headers={"Authorization": "Bearer jwt"},
                    params={"item_id": 7},
                ),
                call(
                    "POST",
                    "/reservations",
                    headers={"Authorization": "Bearer jwt"},
                    json=reservation,
                ),
                call(
                    "PATCH",
                    "/reservations/23",
                    headers={"Authorization": "Bearer jwt"},
                    json={"statut": "annulee"},
                ),
                call(
                    "PATCH",
                    "/reservations/23/cloturer",
                    headers={"Authorization": "Bearer jwt"},
                ),
                call(
                    "POST",
                    "/reservations/23/avis",
                    headers={"Authorization": "Bearer jwt"},
                    json={"note": 5, "commentaire": "Bon prêt"},
                ),
                call(
                    "GET",
                    "/reservations/23/avis",
                    headers={"Authorization": "Bearer jwt"},
                ),
                call("GET", "/items/7/reputation", headers={}),
            ],
        )
