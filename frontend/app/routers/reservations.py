# frontend/app/routers/reservations.py
from typing import Annotated
from fastapi import APIRouter, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.deps import AccessToken
from app.templating import templates

router = APIRouter()


@router.post("/items/{item_id}/reservations", response_class=HTMLResponse)
def reserver(
    request: Request,
    item_id: int,
    token: AccessToken,
    date_debut: Annotated[str, Form()],
    date_fin: Annotated[str, Form()],
) -> Response:
    try:
        api_client.create_reservation(
            {
                "item_id": item_id,
                "date_debut": date_debut,
                "date_fin": date_fin,
            },
            token=token,
        )
    except ApiError as exc:
        if exc.status_code in (422, 409):
            item = api_client.get_item(item_id)
            reservations = api_client.list_reservations(item_id, token=token) if token else []

            if isinstance(exc.detail, list):
                erreurs = [err.get("msg", str(err)) for err in exc.detail]
            else:
                erreurs = [str(exc.detail)]

            return templates.TemplateResponse(
                request,
                "items/detail.html",
                {
                    "item": item,
                    "reservations": reservations,
                    "erreurs_resa": erreurs,
                    "saisie_resa": {"date_debut": date_debut, "date_fin": date_fin},
                },
                status_code=exc.status_code,
            )
        raise

    return RedirectResponse(f"/items/{item_id}?resa=ok", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/reservations/{reservation_id}")
def annuler_reservation(
    request: Request,
    reservation_id: int,
    token: AccessToken,
    item_id: Annotated[int, Form()],
    statut: Annotated[str, Form()],
) -> Response:
    """Traduit la soumission POST du HTML en une requête PATCH pour l'API."""
    if statut == "annulee":
        try:
            api_client.cancel_reservation(reservation_id, token=token)
        except ApiError as exc:
            if exc.status_code == 409:
                return RedirectResponse(
                    f"/items/{item_id}?erreur=409",
                    status_code=status.HTTP_303_SEE_OTHER,
                )
            raise

    return RedirectResponse(
        f"/items/{item_id}?annulation=ok",
        status_code=status.HTTP_303_SEE_OTHER,
    )