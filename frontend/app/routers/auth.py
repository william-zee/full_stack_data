# frontend/app/routers/auth.py
import os
from typing import Annotated
from fastapi import APIRouter, Form, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.templating import templates

router = APIRouter()

COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"


def url_sure(suivant: str | None) -> str:
    """Vérifie que `suivant` pointe vers un chemin relatif de notre site (anti Open Redirect)."""
    if not suivant:
        return "/items"
    if suivant.startswith("/") and not suivant.startswith("//"):
        return suivant
    return "/items"


# --- Connexion ---

@router.get("/connexion", response_class=HTMLResponse)
def connexion_page(
    request: Request,
    suivant: Annotated[str | None, Query()] = None,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "auth/connexion.html",
        {"suivant": url_sure(suivant)},
    )


@router.post("/connexion", response_class=HTMLResponse)
def connexion_submit(
    request: Request,
    email: Annotated[str, Form()],
    password: Annotated[str, Form()],
    suivant: Annotated[str, Form()] = "/items",
) -> Response:
    destination = url_sure(suivant)
    try:
        jeton = api_client.login(email=email, password=password)
    except ApiError as exc:
        if exc.status_code in (401, 422):
            return templates.TemplateResponse(
                request,
                "auth/connexion.html",
                {
                    "erreur": "Email ou mot de passe incorrect.",
                    "email": email,  # Jamais le mot de passe
                    "suivant": destination,
                },
                status_code=exc.status_code,
            )
        raise

    response = RedirectResponse(url=destination, status_code=303)
    response.set_cookie(
        key="access_token",
        value=jeton["access_token"],
        max_age=jeton.get("expires_in", 3600),
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
        path="/",
    )
    return response


# --- Inscription ---

@router.get("/inscription", response_class=HTMLResponse)
def inscription_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "auth/inscription.html", {})


@router.post("/inscription", response_class=HTMLResponse)
def inscription_submit(
    request: Request,
    display_name: Annotated[str, Form()],
    email: Annotated[str, Form()],
    password: Annotated[str, Form()],
) -> Response:
    try:
        api_client.register(email=email, password=password, display_name=display_name)
    except ApiError as exc:
        if exc.status_code in (409, 422):
            erreurs = exc.messages() or ["Impossible de créer le compte."]
            return templates.TemplateResponse(
                request,
                "auth/inscription.html",
                {
                    "erreurs": erreurs,
                    "display_name": display_name,
                    "email": email,  # Jamais le mot de passe
                },
                status_code=exc.status_code,
            )
        raise

    return RedirectResponse(url="/connexion?inscrit=1", status_code=303)


# --- Déconnexion ---

@router.post("/deconnexion")
def deconnexion() -> RedirectResponse:
    response = RedirectResponse(url="/items", status_code=303)
    response.delete_cookie(key="access_token", path="/")
    return response