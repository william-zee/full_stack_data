# frontend/app/routers/items.py
from datetime import date
from typing import Annotated, Any
from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.deps import AccessToken, get_user_id_from_token
from app.templating import templates

router = APIRouter()

MESSAGES_CREATION = {
    422: "Les données saisies ne sont pas valides.",
}

MESSAGES_ACTION = {
    400: "La demande n'a pas pu être traitée.",
    401: "Votre session a expiré ou vous devez vous connecter pour effectuer cette action.",
    403: "Vous n'avez pas l'autorisation d'effectuer cette action.",
    404: "Cette réservation n'existe plus.",
    409: "Cette action n'est plus possible pour l'état actuel de la réservation.",
    422: "Les données saisies ne sont pas valides. Choisissez une note entière de 1 à 5.",
}


def get_item_detail_context(
    item_id: int, token: str | None
) -> dict[str, Any]:
    item = api_client.get_item(item_id)
    reputation = api_client.get_item_reputation(item_id)
    reservations = api_client.list_reservations(item_id, token=token) if token else []
    user_id = get_user_id_from_token(token)

    for reservation in reservations:
        reservation["peut_cloturer"] = (
            reservation["statut"] == "active"
            and reservation["date_debut"] <= date.today().isoformat()
            and user_id is not None
            and item["owner_id"] == user_id
        )
        reservation["peut_deposer_avis"] = False
        reservation["avis"] = None

        if token and reservation["statut"] == "terminee":
            try:
                reservation["avis"] = api_client.get_avis(reservation["id"], token=token)
                reservation["peut_deposer_avis"] = True
            except ApiError as exc:
                if exc.status_code == 404:
                    reservation["peut_deposer_avis"] = True
                elif exc.status_code != 403:
                    raise

    return {
        "item": item,
        "reputation": reputation,
        "reservations": reservations,
        "erreur_action": None,
        "erreurs_resa": None,
        "saisie_resa": None,
        "saisie_avis": None,
    }


@router.get("/items", response_class=HTMLResponse)
def list_items_page(request: Request) -> HTMLResponse:
    q = request.query_params.get("q", "")
    erreur_recherche = None
    try:
        items = api_client.list_items(q=q)
    except ApiError as exc:
        if exc.status_code != 422:
            raise
        items = []
        erreur_recherche = "La recherche ne peut pas dépasser 100 caractères."

    return templates.TemplateResponse(
        request,
        "items/list.html",
        {
            "items": items,
            "q": q,
            "erreur_recherche": erreur_recherche,
            "recherche_active": bool(q.strip()) and erreur_recherche is None,
        },
        status_code=422 if erreur_recherche else 200,
    )


@router.get("/items/new", response_class=HTMLResponse)
def new_item_form(request: Request, token: AccessToken) -> Response:
    if not token:
        return RedirectResponse(url="/connexion?suivant=/items/new", status_code=303)
    return templates.TemplateResponse(request, "items/form.html", {})


@router.post("/items", response_class=HTMLResponse)
def create_item(
    request: Request,
    token: AccessToken,
    titre: Annotated[str, Form()],
    tarif_jour: Annotated[float, Form()],
    description: Annotated[str, Form()] = "",
    disponible: Annotated[bool, Form()] = False,
) -> Response:
    desc_val = None if not description.strip() else description

    try:
        new_item = api_client.create_item(
            {
                "titre": titre,
                "description": desc_val,
                "tarif_jour": tarif_jour,
                "disponible": disponible,
            },
            token=token,
        )
    except ApiError as exc:
        if exc.status_code not in MESSAGES_CREATION:
            raise

        return templates.TemplateResponse(
            request,
            "items/form.html",
            {
                "erreur": MESSAGES_CREATION[exc.status_code],
                "saisie": {
                    "titre": titre,
                    "description": description,
                    "tarif_jour": tarif_jour,
                    "disponible": disponible,
                },
            },
            status_code=exc.status_code,
        )

    return RedirectResponse(f"/items/{new_item['id']}", status_code=303)


@router.get("/items/{item_id}", response_class=HTMLResponse)
def item_detail_page(request: Request, item_id: int, token: AccessToken) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "items/detail.html",
        get_item_detail_context(item_id, token),
    )