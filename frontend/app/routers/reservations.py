# frontend/app/routers/reservations.py
from typing import Annotated

from fastapi import APIRouter, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.deps import AccessToken
from app.routers.items import MESSAGES_ACTION, get_item_detail_context
from app.templating import templates

router = APIRouter()


def render_action_error(
    request: Request,
    item_id: int,
    token: str | None,
    status_code: int,
    saisie_avis: dict[str, str | None] | None = None,
) -> Response:
    context = get_item_detail_context(item_id, token if status_code != 401 else None)
    context["erreur_action"] = MESSAGES_ACTION[status_code]
    context["saisie_avis"] = saisie_avis
    response = templates.TemplateResponse(
        request,
        "items/detail.html",
        context,
        status_code=status_code,
    )
    if status_code == 401:
        response.delete_cookie(key="access_token", path="/")
    return response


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
            reputation = api_client.get_item_reputation(item_id)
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
                    "reputation": reputation,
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


@router.post("/reservations/{reservation_id}/cloturer", response_class=HTMLResponse)
def cloturer_reservation(
    request: Request,
    reservation_id: int,
    token: AccessToken,
    item_id: Annotated[int, Form()],
) -> Response:
    try:
        api_client.close_reservation(reservation_id, token=token)
    except ApiError as exc:
        if exc.status_code in MESSAGES_ACTION:
            return render_action_error(request, item_id, token, exc.status_code)
        raise

    return RedirectResponse(
        f"/items/{item_id}?cloture=ok",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/reservations/{reservation_id}/avis", response_class=HTMLResponse)
def deposer_avis(
    request: Request,
    reservation_id: int,
    token: AccessToken,
    item_id: Annotated[int, Form()],
    note: Annotated[str | None, Form()] = None,
    commentaire: Annotated[str, Form()] = "",
) -> Response:
    try:
        note_value: int | str | None = None
        if note is not None:
            try:
                note_value = int(note)
            except ValueError:
                note_value = note
        api_client.create_avis(
            reservation_id,
            note=note_value,
            commentaire=commentaire.strip(),
            token=token,
        )
    except ApiError as exc:
        if exc.status_code in MESSAGES_ACTION:
            return render_action_error(
                request,
                item_id,
                token,
                exc.status_code,
                {"note": note, "commentaire": commentaire},
            )
        raise

    return RedirectResponse(
        f"/items/{item_id}?avis=ok",
        status_code=status.HTTP_303_SEE_OTHER,
    )