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


class MonEspaceFlowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)
        self.item = {
            "id": 7,
            "owner_id": 10,
            "titre": "Perceuse",
            "tarif_jour": 5,
            "disponible": True,
        }
        self.reservation = {
            "id": 23,
            "item_id": 7,
            "borrower_id": 20,
            "date_debut": "2026-11-01",
            "date_fin": "2026-11-02",
            "statut": "active",
        }
        self.patches = [
            patch.object(
                api_client,
                "get_current_user",
                return_value={"id": 10, "display_name": "Alice"},
            ),
            patch.object(api_client, "list_items", return_value=[self.item]),
            patch.object(
                api_client,
                "list_reservations",
                return_value=[self.reservation],
            ),
            patch.object(api_client, "cancel_reservation"),
            patch.object(api_client, "close_reservation"),
            patch.object(
                api_client,
                "get_avis_emprunteurs",
                return_value={
                    "avis_par_reservation": {},
                    "reputations_par_emprunteur": {},
                },
            ),
        ]
        self.mocks = [item.start() for item in self.patches]
        (
            self.get_current_user,
            self.list_items,
            self.list_reservations,
            self.cancel_reservation,
            self.close_reservation,
            self.get_avis_emprunteurs,
        ) = self.mocks

    def tearDown(self) -> None:
        for item in reversed(self.patches):
            item.stop()
        self.client.close()

    def test_ac_01_2_visiteur_est_redirige_vers_connexion_sans_donnees(self) -> None:
        response = self.client.get("/mon-espace", follow_redirects=False)

        self.assertEqual(response.status_code, 303)
        self.assertEqual(
            response.headers["location"],
            "/connexion?suivant=/mon-espace",
        )
        self.get_current_user.assert_not_called()
        self.list_items.assert_not_called()
        self.list_reservations.assert_not_called()
        self.get_avis_emprunteurs.assert_not_called()

    def test_ac_01_1_mon_espace_affiche_les_deux_sections(self) -> None:
        self.client.cookies.set("access_token", display_token(10))

        response = self.client.get("/mon-espace")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Mes annonces", response.text)
        self.assertIn("Mes réservations", response.text)
        self.assertIn("Perceuse", response.text)
        self.assertIn("active", response.text)
        self.get_current_user.assert_called_once()
        self.list_items.assert_called_once_with(
            limit=100,
            skip=0,
            mine=True,
            token=display_token(10),
        )
        self.list_reservations.assert_called_once_with(
            token=display_token(10),
            mine=True,
            skip=0,
            limit=100,
        )
        self.get_avis_emprunteurs.assert_called_once_with(token=display_token(10))

    def test_ac_02_1_affiche_reputation_et_commentaires_sans_donnee_privee(self) -> None:
        self.client.cookies.set("access_token", display_token(10))
        self.reservation["statut"] = "active"
        self.get_avis_emprunteurs.return_value = {
            "avis_par_reservation": {},
            "reputations_par_emprunteur": {
                "20": {
                    "moyenne": 4.3,
                    "nombre": 2,
                    "commentaires": [
                        {
                            "note": 5,
                            "commentaire": "<script>alert(1)</script>",
                            "created_at": "2026-11-03T10:00:00Z",
                        }
                    ],
                }
            },
        }

        response = self.client.get("/mon-espace")

        self.assertIn("Moyenne : 4.3 / 5", response.text)
        self.assertIn("2 avis", response.text)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", response.text)
        self.assertNotIn("<script>alert(1)</script>", response.text)
        self.assertNotIn("auteur_id", response.text)
        self.assertNotIn("preteur_id", response.text)

    def test_ac_02_2_dictionnaires_vides_affichent_aucun_avis(self) -> None:
        self.client.cookies.set("access_token", display_token(10))

        response = self.client.get("/mon-espace")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Aucun avis.", response.text)

    def test_ac_01_1_reservation_terminee_sans_avis_affiche_formulaire(self) -> None:
        self.client.cookies.set("access_token", display_token(10))
        self.reservation["statut"] = "terminee"

        response = self.client.get("/mon-espace")

        self.assertIn(
            'action="/reservations/23/avis-emprunteur"',
            response.text,
        )
        self.assertIn('name="note" required', response.text)
        self.assertIn('name="commentaire"', response.text)
        self.assertIn("data-avis-emprunteur", response.text)

    def test_ac_01_5_avis_depose_est_affiche_sans_action_de_modification(self) -> None:
        self.client.cookies.set("access_token", display_token(10))
        self.reservation["statut"] = "terminee"
        self.get_avis_emprunteurs.return_value = {
            "avis_par_reservation": {
                "23": {
                    "note": 4,
                    "commentaire": "Bon emprunteur",
                    "created_at": "2026-11-03T10:00:00Z",
                }
            },
            "reputations_par_emprunteur": {},
        }

        response = self.client.get("/mon-espace")

        self.assertIn("Votre avis sur cet emprunteur", response.text)
        self.assertIn("Bon emprunteur", response.text)
        self.assertNotIn('action="/reservations/23/avis-emprunteur"', response.text)
        self.assertNotIn("Modifier", response.text)
        self.assertNotIn("Supprimer", response.text)

    def test_ac_02_4_reservation_active_ne_propose_aucun_depot_avis_emprunteur(self) -> None:
        self.client.cookies.set("access_token", display_token(10))
        self.reservation["statut"] = "active"

        response = self.client.get("/mon-espace")

        self.assertNotIn(
            'action="/reservations/23/avis-emprunteur"',
            response.text,
        )

    def test_ac_02_4_reservation_annulee_ne_propose_pas_depot_avis_emprunteur(
        self,
    ) -> None:
        self.client.cookies.set("access_token", display_token(10))
        self.reservation["statut"] = "annulee"

        response = self.client.get("/mon-espace")

        self.assertNotIn(
            'action="/reservations/23/avis-emprunteur"',
            response.text,
        )

    def test_mon_espace_session_expiree_affiche_message_de_reconnexion(self) -> None:
        self.client.cookies.set("access_token", display_token(10))
        self.get_avis_emprunteurs.side_effect = ApiError(401, "Session invalide")

        response = self.client.get("/mon-espace", follow_redirects=False)

        self.assertEqual(response.status_code, 303)
        self.assertIn("erreur=session_expiree", response.headers["location"])
        self.assertIn("access_token", response.headers.get("set-cookie", ""))

    def test_ac_01_3_section_annonces_vide_affiche_message_et_lien_creation(self) -> None:
        self.client.cookies.set("access_token", display_token(10))
        self.list_items.return_value = []

        response = self.client.get("/mon-espace")

        self.assertIn("Vous n'avez pas encore publié d'annonce.", response.text)
        self.assertIn('href="/items/new"', response.text)

    def test_ac_01_4_section_reservations_vide_affiche_message_et_lien_catalogue(
        self,
    ) -> None:
        self.client.cookies.set("access_token", display_token(10))
        self.list_reservations.return_value = []

        response = self.client.get("/mon-espace")

        self.assertIn(
            "Vous n'avez aucune réservation en cours ou passée.",
            response.text,
        )
        self.assertIn('href="/items">Découvrir le catalogue</a>', response.text)

    def test_ac_02_2_conflit_de_cloture_retourne_vers_mon_espace(self) -> None:
        self.client.cookies.set("access_token", display_token(10))

        with patch.object(
            api_client, "close_reservation", side_effect=ApiError(409, "conflit")
        ):
            response = self.client.post(
                "/reservations/23/cloturer",
                data={"item_id": 1, "retour": "/mon-espace"},
                follow_redirects=False,
            )

        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["location"], "/mon-espace?erreur=409")

    def test_ac_02_2_preteur_voit_cloture_pour_reservation_active(self) -> None:
        self.client.cookies.set("access_token", display_token(10))

        response = self.client.get("/mon-espace")

        self.assertIn('action="/reservations/23/cloturer"', response.text)
        self.assertIn('name="retour" value="/mon-espace"', response.text)

    def test_ac_02_1_annonces_affichent_reservations_associees_et_statuts(self) -> None:
        self.client.cookies.set("access_token", display_token(10))

        response = self.client.get("/mon-espace")

        self.assertIn("Réservations associées", response.text)
        self.assertIn("Du 2026-11-01 au 2026-11-02", response.text)
        self.assertIn("Statut : active", response.text)

    def test_ac_03_1_reservations_emprunteur_filtrees_par_borrower_id(self) -> None:
        self.client.cookies.set("access_token", display_token(10))
        self.reservation["borrower_id"] = 20

        response = self.client.get("/mon-espace")

        self.assertNotIn('action="/reservations/23"', response.text)
        self.assertNotIn(">Annonce #7</a>", response.text)

    def test_reservation_double_role_figure_dans_les_deux_sections(self) -> None:
        self.client.cookies.set("access_token", display_token(10))
        self.reservation["borrower_id"] = 10

        response = self.client.get("/mon-espace")

        self.assertEqual(response.text.count("Du 2026-11-01 au 2026-11-02"), 2)

    def test_ac_03_2_emprunteur_peut_annuler_une_reservation_active(self) -> None:
        self.client.cookies.set("access_token", display_token(10))
        self.item["id"] = 8
        self.reservation.update(item_id=9, borrower_id=10)

        response = self.client.get("/mon-espace")

        self.assertIn('action="/reservations/23"', response.text)
        self.assertIn('name="statut" value="annulee"', response.text)

    def test_ac_03_3_reservation_terminee_lie_au_detail_pour_avis(self) -> None:
        self.client.cookies.set("access_token", display_token(10))
        self.reservation.update(item_id=9, borrower_id=10, statut="terminee")

        response = self.client.get("/mon-espace")

        self.assertIn('href="/items/9">Déposer ou consulter mon avis</a>', response.text)
        self.assertNotIn('action="/reservations/23"', response.text)

    def test_reservation_inactive_ne_propose_aucune_action(self) -> None:
        self.client.cookies.set("access_token", display_token(10))
        self.reservation.update(item_id=9, borrower_id=10, statut="annulee")

        response = self.client.get("/mon-espace")

        self.assertNotIn('action="/reservations/23"', response.text)
        self.assertNotIn('action="/reservations/23/cloturer"', response.text)

    def test_acces_mon_espace_est_visible_dans_navbar_avec_cookie(self) -> None:
        self.client.cookies.set("access_token", display_token(10))

        response = self.client.get("/connexion")

        self.assertIn('href="/mon-espace">Mon espace</a>', response.text)

    def test_lien_mon_espace_est_absent_de_navbar_sans_cookie(self) -> None:
        response = self.client.get("/connexion")

        self.assertNotIn('href="/mon-espace">Mon espace</a>', response.text)

    def test_session_invalide_est_redirigee_vers_connexion(self) -> None:
        self.client.cookies.set("access_token", display_token(10))
        self.get_current_user.side_effect = ApiError(401, "Session invalide")

        response = self.client.get("/mon-espace", follow_redirects=False)

        self.assertEqual(response.status_code, 303)
        self.assertIn("/connexion?suivant=/mon-espace", response.headers["location"])
        self.assertIn("access_token", response.headers.get("set-cookie", ""))

    def test_action_de_cloture_depuis_mon_espace_revient_sur_la_page(self) -> None:
        token = display_token(10)
        self.client.cookies.set("access_token", token)

        response = self.client.post(
            "/reservations/23/cloturer",
            data={"item_id": "7", "retour": "/mon-espace"},
            follow_redirects=False,
        )

        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["location"], "/mon-espace?cloture=ok")
        self.close_reservation.assert_called_once_with(23, token=token)

    def test_action_ne_peut_pas_rediriger_vers_un_site_externe(self) -> None:
        self.client.cookies.set("access_token", display_token(10))

        response = self.client.post(
            "/reservations/23/cloturer",
            data={"item_id": "7", "retour": "https://example.com"},
            follow_redirects=False,
        )

        self.assertEqual(response.headers["location"], "/items/7?cloture=ok")

    def test_ac_01_1_depose_avis_emprunteur_convertit_note_et_normalise_commentaire(
        self,
    ) -> None:
        token = display_token(10)
        self.client.cookies.set("access_token", token)
        with patch.object(api_client, "create_avis_emprunteur") as create_avis:
            response = self.client.post(
                "/reservations/23/avis-emprunteur",
                data={
                    "item_id": "7",
                    "note": "4",
                    "commentaire": "   ",
                },
                follow_redirects=False,
            )

        self.assertEqual(response.status_code, 303)
        self.assertEqual(
            response.headers["location"],
            "/mon-espace?avis_emprunteur=ok",
        )
        create_avis.assert_called_once_with(
            23,
            note=4,
            commentaire="   ",
            token=token,
        )

    def test_ac_01_6_note_non_entiere_est_transmise_comme_invalide(self) -> None:
        self.client.cookies.set("access_token", display_token(10))
        with patch.object(
            api_client,
            "create_avis_emprunteur",
            side_effect=ApiError(422, "note invalide"),
        ) as create_avis:
            response = self.client.post(
                "/reservations/23/avis-emprunteur",
                data={"item_id": "7", "note": "4.5"},
                follow_redirects=False,
            )

        self.assertEqual(response.status_code, 303)
        self.assertIn("avis_emprunteur_erreur=422", response.headers["location"])
        create_avis.assert_called_once_with(
            23,
            note="4.5",
            commentaire="",
            token=display_token(10),
        )

    def test_erreurs_depot_avis_emprunteur_sont_affichees_clairement(self) -> None:
        self.client.cookies.set("access_token", display_token(10))
        cases = {
            403: "Vous n'êtes pas autorisé",
            404: "Cette réservation n'existe plus",
            409: "Un avis existe déjà",
            422: "La note doit être un nombre entier",
        }
        for status_code, message in cases.items():
            with self.subTest(status_code=status_code):
                with patch.object(
                    api_client,
                    "create_avis_emprunteur",
                    side_effect=ApiError(status_code, "Erreur API"),
                ):
                    response = self.client.post(
                        "/reservations/23/avis-emprunteur",
                        data={"item_id": "7", "note": "4"},
                        follow_redirects=True,
                    )

                self.assertEqual(response.status_code, 200)
                self.assertIn(message, html.unescape(response.text))

    def test_depot_avis_emprunteur_401_efface_session_et_message_reconnexion(self) -> None:
        self.client.cookies.set("access_token", display_token(10))
        with patch.object(
            api_client,
            "create_avis_emprunteur",
            side_effect=ApiError(401, "Session invalide"),
        ):
            response = self.client.post(
                "/reservations/23/avis-emprunteur",
                data={"item_id": "7", "note": "4"},
                follow_redirects=True,
            )

        self.assertEqual(response.status_code, 200)
        self.assertIn("Votre session a expiré", response.text)
        self.assertIn("access_token", response.history[0].headers.get("set-cookie", ""))

    def test_mon_espace_charge_les_pages_suivantes(self) -> None:
        self.client.cookies.set("access_token", display_token(10))
        first_page = [dict(self.item, id=index) for index in range(100)]
        self.list_items.side_effect = [first_page, []]

        response = self.client.get("/mon-espace")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.list_items.call_count, 2)
        self.assertEqual(self.list_items.call_args_list[1].kwargs["skip"], 100)


if __name__ == "__main__":
    unittest.main()
