# frontend/app/api_client.py
import os
from typing import Any

import httpx


class ApiError(Exception):
    """Erreur renvoyée par le backend, ou backend injoignable."""

    def __init__(self, status_code: int, detail: Any) -> None:
        super().__init__(f"{status_code}: {detail}")
        self.status_code = status_code
        self.detail = detail

    def messages(self) -> list[str]:
        messages = []

        if isinstance(self.detail, str):
            messages.append(self.detail)

        elif isinstance(self.detail, list):
            for erreur in self.detail:
                champ = erreur["loc"][-1]
                msg = erreur["msg"]
                messages.append(f"{champ} : {msg}")

        return messages


class ApiClient:
    """Porte d'entrée unique du frontend vers l'API du backend."""

    def __init__(self, base_url: str, timeout: float = 10) -> None:
        self._http = httpx.Client(base_url=base_url, timeout=timeout)

    def _auth_headers(self, token: str | None) -> dict[str, str]:
        if not token:
            return {}
        return {"Authorization": f"Bearer {token}"}

    def _send(self, method: str, url: str, token: str | None = None, **kwargs: Any) -> Any:
        headers = {**self._auth_headers(token), **kwargs.pop("headers", {})}
        try:
            response = self._http.request(method, url, headers=headers, **kwargs)
        except httpx.RequestError as exc:
            raise ApiError(503, "Le service est momentanément indisponible.") from exc

        if response.is_error:
            try:
                detail = response.json().get("detail")
            except ValueError:
                detail = response.text
            raise ApiError(response.status_code, detail)

        return response.json() if response.content else None

    # --- Authentification ---

    def register(self, email: str, password: str, display_name: str) -> dict[str, Any]:
        return self._send(
            "POST",
            "/auth/register",
            json={"email": email, "password": password, "display_name": display_name},
        )

    def login(self, email: str, password: str) -> dict[str, Any]:
        # OAuth2PasswordRequestForm côté backend attend des données form-urlencoded (username + password)
        return self._send(
            "POST",
            "/auth/login",
            data={"username": email, "password": password},
        )

    def get_current_user(self, token: str) -> dict[str, Any]:
        return self._send("GET", "/auth/me", token=token)

    def list_items(
        self,
        limit: int = 20,
        q: str = "",
        skip: int = 0,
        mine: bool = False,
        token: str | None = None,
        disponible: bool | None = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, int | bool | str] = {"limit": limit}
        if q:
            params["q"] = q
        if disponible is not None:
            params["disponible"] = disponible
        if mine:
            params.update(mine=True, skip=skip)
        elif skip:
            params["skip"] = skip
        return self._send("GET", "/items", token=token, params=params)

    def get_item(self, item_id: int) -> dict[str, Any]:
        return self._send("GET", f"/items/{item_id}")

    def create_item(self, data: dict[str, Any], token: str | None = None) -> dict[str, Any]:
        return self._send("POST", "/items", token=token, json=data)

    # --- Réservations ---

    def list_reservations(
        self,
        item_id: int | None = None,
        token: str | None = None,
        *,
        mine: bool = False,
        skip: int = 0,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        params: dict[str, int | bool] = {}
        if item_id is not None:
            params["item_id"] = item_id
        if mine:
            params.update(mine=True, skip=skip, limit=limit)
        elif skip:
            params["skip"] = skip
        elif limit != 10 and item_id is None:
            params["limit"] = limit
        return self._send("GET", "/reservations", token=token, params=params)

    def create_reservation(self, payload: dict[str, Any], token: str | None = None) -> dict[str, Any]:
        return self._send("POST", "/reservations", token=token, json=payload)

    def cancel_reservation(self, reservation_id: int, token: str | None = None) -> dict[str, Any]:
        return self._send(
            "PATCH",
            f"/reservations/{reservation_id}",
            token=token,
            json={"statut": "annulee"},
        )

    def close_reservation(self, reservation_id: int, token: str | None = None) -> dict[str, Any]:
        return self._send(
            "PATCH",
            f"/reservations/{reservation_id}/cloturer",
            token=token,
        )

    def create_avis(
        self,
        reservation_id: int,
        note: int | str | None,
        commentaire: str,
        token: str | None = None,
    ) -> dict[str, Any]:
        return self._send(
            "POST",
            f"/reservations/{reservation_id}/avis",
            token=token,
            json={"note": note, "commentaire": commentaire or None},
        )

    def get_avis(self, reservation_id: int, token: str | None = None) -> dict[str, Any]:
        return self._send(
            "GET",
            f"/reservations/{reservation_id}/avis",
            token=token,
        )

    def create_avis_emprunteur(
        self,
        reservation_id: int,
        note: int | str | None,
        commentaire: str,
        token: str | None = None,
    ) -> dict[str, Any]:
        return self._send(
            "POST",
            f"/reservations/{reservation_id}/avis-emprunteur",
            token=token,
            json={"note": note, "commentaire": commentaire.strip() or None},
        )

    def get_avis_emprunteurs(self, token: str) -> dict[str, Any]:
        return self._send(
            "GET",
            "/mon-espace/avis-emprunteurs",
            token=token,
        )

    def get_item_reputation(self, item_id: int) -> dict[str, Any]:
        return self._send("GET", f"/items/{item_id}/reputation")


api_client = ApiClient(base_url=os.environ["API_BASE_URL"])