from collections.abc import Callable
from datetime import date
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import api_client
from app.deps import AccessToken
from app.templating import templates

router = APIRouter()
PAGE_SIZE = 100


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


@router.get("/mon-espace", response_class=HTMLResponse)
def mon_espace_page(request: Request, token: AccessToken) -> Response:
    if not token:
        return RedirectResponse(
            url="/connexion?suivant=/mon-espace",
            status_code=303,
        )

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

    return templates.TemplateResponse(
        request,
        "mon_espace.html",
        {
            "user_id": user_id,
            "aujourd_hui": date.today().isoformat(),
            "items": items,
            "reservations_by_item": reservations_by_item,
            "borrower_reservations": borrower_reservations,
        },
    )
