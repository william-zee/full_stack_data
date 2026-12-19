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
            api_client.get_current_user("jwt")
            api_client.list_items(limit=20)
            api_client.list_items(
                limit=20,
                q="Perceuse",
                disponible=True,
            )
            api_client.list_items(
                limit=100,
                skip=100,
                mine=True,
                token="jwt",
            )
            api_client.get_item(7)
            api_client.list_reservations(7, token="jwt")
            api_client.list_reservations(
                token="jwt",
                mine=True,
                skip=0,
                limit=100,
            )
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
            api_client.create_avis_emprunteur(
                23,
                note=5,
                commentaire="  Bon emprunteur  ",
                token="jwt",
            )
            api_client.create_avis_emprunteur(
                24,
                note=3,
                commentaire="   ",
                token="jwt",
            )
            api_client.get_avis_emprunteurs(token="jwt")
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
                call(
                    "GET",
                    "/auth/me",
                    headers={"Authorization": "Bearer jwt"},
                ),
                call("GET", "/items", headers={}, params={"limit": 20}),
                call(
                    "GET",
                    "/items",
                    headers={},
                    params={"limit": 20, "q": "Perceuse", "disponible": True},
                ),
                call(
                    "GET",
                    "/items",
                    headers={"Authorization": "Bearer jwt"},
                    params={"limit": 100, "mine": True, "skip": 100},
                ),
                call("GET", "/items/7", headers={}),
                call(
                    "GET",
                    "/reservations",
                    headers={"Authorization": "Bearer jwt"},
                    params={"item_id": 7},
                ),
                call(
                    "GET",
                    "/reservations",
                    headers={"Authorization": "Bearer jwt"},
                    params={"mine": True, "skip": 0, "limit": 100},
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
                call(
                    "POST",
                    "/reservations/23/avis-emprunteur",
                    headers={"Authorization": "Bearer jwt"},
                    json={"note": 5, "commentaire": "Bon emprunteur"},
                ),
                call(
                    "POST",
                    "/reservations/24/avis-emprunteur",
                    headers={"Authorization": "Bearer jwt"},
                    json={"note": 3, "commentaire": None},
                ),
                call(
                    "GET",
                    "/mon-espace/avis-emprunteurs",
                    headers={"Authorization": "Bearer jwt"},
                ),
                call("GET", "/items/7/reputation", headers={}),
            ],
        )
