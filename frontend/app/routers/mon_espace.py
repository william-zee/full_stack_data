from collections.abc import Callable
from datetime import date
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.deps import AccessToken
from app.templating import templates
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

MOIS_FR = (
    "", "janv.", "févr.", "mars", "avr.", "mai", "juin",
    "juil.", "août", "sept.", "oct.", "nov.", "déc.",
)

def format_date_fr(value: str | datetime | None) -> str:
    if not value:
        return ""
    try:
        dt = (
            datetime.fromisoformat(value.replace("Z", "+00:00"))
            if isinstance(value, str)
            else value
        )
    except ValueError:
        return str(value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    try:
        dt = dt.astimezone(ZoneInfo("Europe/Paris"))
    except ZoneInfoNotFoundError:
        pass
    return f"{dt.day} {MOIS_FR[dt.month]} {dt.year}"

router = APIRouter()
PAGE_SIZE = 100
ERREURS_LECTURE_AVIS = {
    403: "Vous n'êtes pas autorisé à consulter ces avis.",
    404: "Les informations de réputation sont introuvables.",
    409: "Les informations de réputation ne sont pas disponibles actuellement.",
    422: "Les informations de réputation reçues sont invalides.",
}
ERREURS_DEPOT_AVIS = {
    403: "Vous n'êtes pas autorisé à déposer un avis pour cette réservation.",
    404: "Cette réservation n'existe plus.",
    409: "Un avis existe déjà ou cette réservation n'est plus terminée.",
    422: "La note doit être un nombre entier compris entre 1 et 5.",
}


def load_all_pages(
    load_page: Callable[[int, int], list[dict[str, Any]]],
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    skip = 0

    while True:
        page = load_page(skip, PAGE_SIZE)
        results.extend(page)
        if len(page) < PAGE_SIZE:
            return results
        skip += len(page)


def mon_espace_context(token: str) -> dict[str, Any]:
    user = api_client.get_current_user(token)
    user_id = int(user["id"])
    items = load_all_pages(
        lambda skip, limit: api_client.list_items(
            limit=limit,
            skip=skip,
            mine=True,
            token=token,
        )
    )
    reservations = load_all_pages(
        lambda skip, limit: api_client.list_reservations(
            token=token,
            mine=True,
            skip=skip,
            limit=limit,
        )
    )

    reservations_by_item: dict[int, list[dict[str, Any]]] = {
        item["id"]: [] for item in items
    }
    for reservation in reservations:
        item_reservations = reservations_by_item.get(reservation["item_id"])
        if item_reservations is not None:
            item_reservations.append(reservation)

    borrower_reservations = [
        reservation
        for reservation in reservations
        if reservation["borrower_id"] == user_id
    ]

    avis_data: dict[str, Any] = {
        "avis_par_reservation": {},
        "reputations_par_emprunteur": {},
    }
    erreur_avis_emprunteur = None
    try:
        avis_data = api_client.get_avis_emprunteurs(token=token)
    except ApiError as exc:
        if exc.status_code == 401:
            raise
        erreur_avis_emprunteur = ERREURS_LECTURE_AVIS.get(
            exc.status_code,
            "Les informations de réputation n'ont pas pu être chargées.",
        )

    avis_par_reservation = {
        int(reservation_id): avis
        for reservation_id, avis in avis_data["avis_par_reservation"].items()
    }
    reputations_par_emprunteur = {
        int(emprunteur_id): reputation
        for emprunteur_id, reputation in avis_data[
            "reputations_par_emprunteur"
        ].items()
    }

    avis_emprunteur_par_reservation: dict[int, dict[str, Any]] = {}
    reputations_par_reservation: dict[int, dict[str, Any]] = {}
    for item_reservations in reservations_by_item.values():
        for reservation in item_reservations:
            reservation_id = reservation["id"]
            avis = avis_par_reservation.get(reservation_id)
            reputation = reputations_par_emprunteur.get(
                reservation["borrower_id"]
            )
            if avis is not None:
                avis_emprunteur_par_reservation[reservation_id] = avis
            if reputation is not None:
                reputations_par_reservation[reservation_id] = reputation

    return {
        "user_id": user_id,
        "aujourd_hui": date.today().isoformat(),
        "items": items,
        "reservations_by_item": reservations_by_item,
        "borrower_reservations": borrower_reservations,
        "avis_emprunteur_par_reservation": avis_emprunteur_par_reservation,
        "reputations_par_reservation": reputations_par_reservation,
        "erreur_avis_emprunteur": erreur_avis_emprunteur,
    }


@router.get("/mon-espace", response_class=HTMLResponse)
def mon_espace_page(request: Request, token: AccessToken) -> Response:
    if not token:
        return RedirectResponse(
            url="/connexion?suivant=/mon-espace",
            status_code=303,
        )

    try:
        context = mon_espace_context(token)
    except ApiError as exc:
        if exc.status_code != 401:
            raise
        response = RedirectResponse(
            url="/connexion?suivant=/mon-espace&erreur=session_expiree",
            status_code=303,
        )
        response.delete_cookie(key="access_token", path="/")
        return response
    return templates.TemplateResponse(
        request,
        "mon_espace.html",
        {**context, "format_date_fr": format_date_fr},
    )
