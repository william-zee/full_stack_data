# frontend/app/main.py
from urllib.parse import quote
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from app.api_client import ApiError
from app.routers import auth, items, mon_espace, reservations
from app.templating import BASE_DIR, templates

app = FastAPI(title="GearShare — frontend")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
app.include_router(auth.router)
app.include_router(items.router)
app.include_router(reservations.router)
app.include_router(mon_espace.router)


@app.get("/")
def root() -> RedirectResponse:
    return RedirectResponse(url="/items")


@app.exception_handler(ApiError)
def api_error_page(request: Request, exc: ApiError) -> Response:
    if exc.status_code == 401:
        cible = request.url.path if request.method == "GET" else "/items"
        response = RedirectResponse(
            url=f"/connexion?suivant={quote(cible)}",
            status_code=303,
        )
        response.delete_cookie(key="access_token", path="/")
        return response

    messages = {
        403: "Vous n'avez pas l'autorisation d'effectuer cette action.",
        404: "Cette page n'existe pas ou plus.",
        503: "Le service est momentanément indisponible. Réessayez dans un instant.",
    }
    message = messages.get(exc.status_code, "Une erreur est survenue.")
    return templates.TemplateResponse(
        request, "erreur.html", {"message": message}, status_code=exc.status_code
    )