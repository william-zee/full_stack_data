# frontend/app/routers/reservations.py
from typing import Annotated

from fastapi import APIRouter, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.deps import AccessToken
from app.routers.items import MESSAGES_ACTION, get_item_detail_context
from app.routers.mon_espace import ERREURS_DEPOT_AVIS, mon_espace_context
from app.templating import templates

router = APIRouter()


def action_redirect_url(item_id: int, retour: str | None, message: str) -> str:
    destination = "/mon-espace" if retour == "/mon-espace" else f"/items/{item_id}"
    return f"{destination}?{message}"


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
        if exc.status_code in (400, 409, 422):
            if isinstance(exc.detail, list):
                erreurs = [err.get("msg", str(err)) for err in exc.detail]
            else:
                erreurs = [str(exc.detail)]

            context = get_item_detail_context(item_id, token)
            context.update(
                erreurs_resa=erreurs,
                saisie_resa={"date_debut": date_debut, "date_fin": date_fin},
            )
            return templates.TemplateResponse(
                request,
                "items/detail.html",
                context,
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
    retour: Annotated[str | None, Form()] = None,
) -> Response:
    """Traduit la soumission POST du HTML en une requête PATCH pour l'API."""
    if statut == "annulee":
        try:
            api_client.cancel_reservation(reservation_id, token=token)
        except ApiError as exc:
            if exc.status_code == 409:
                return RedirectResponse(
                    action_redirect_url(item_id, retour, "erreur=409"),
                    status_code=status.HTTP_303_SEE_OTHER,
                )
            raise

    return RedirectResponse(
        action_redirect_url(item_id, retour, "annulation=ok"),
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/reservations/{reservation_id}/cloturer", response_class=HTMLResponse)
def cloturer_reservation(
    request: Request,
    reservation_id: int,
    token: AccessToken,
    item_id: Annotated[int, Form()],
    retour: Annotated[str | None, Form()] = None,
) -> Response:
    try:
        api_client.close_reservation(reservation_id, token=token)
    except ApiError as exc:
        if exc.status_code == 409 and retour == "/mon-espace":
            return RedirectResponse(
                action_redirect_url(item_id, retour, "erreur=409"),
                status_code=status.HTTP_303_SEE_OTHER,
            )
        if exc.status_code in MESSAGES_ACTION:
            return render_action_error(request, item_id, token, exc.status_code)
        raise

    return RedirectResponse(
        action_redirect_url(item_id, retour, "cloture=ok"),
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


@router.post("/reservations/{reservation_id}/avis-emprunteur")
def deposer_avis_emprunteur(
    reservation_id: int,
    token: AccessToken,
    item_id: Annotated[int, Form()],
    note: Annotated[str | None, Form()] = None,
    commentaire: Annotated[str, Form()] = "",
) -> Response:
    note_value: int | str | None = None
    if note is not None:
        try:
            note_value = int(note)
        except ValueError:
            note_value = note

    try:
        api_client.create_avis_emprunteur(
            reservation_id,
            note=note_value,
            commentaire=commentaire,
            token=token,
        )
    except ApiError as exc:
        if exc.status_code == 401:
            response = RedirectResponse(
                url="/connexion?suivant=/mon-espace&erreur=session_expiree",
                status_code=303,
            )
            response.delete_cookie(key="access_token", path="/")
            return response
        if exc.status_code in ERREURS_DEPOT_AVIS:
            return RedirectResponse(
                url=(
                    f"/mon-espace?avis_emprunteur_erreur={exc.status_code}"
                    f"&reservation_id={reservation_id}"
                ),
                status_code=303,
            )
        raise

    return RedirectResponse(
        url="/mon-espace?avis_emprunteur=ok",
        status_code=303,
    )