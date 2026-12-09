"""Routes web pour l'API MILES.

Fournit la page d'accueil HTML et les redirections utiles.
"""

from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from app.config import settings
from html import escape

router = APIRouter()


@router.get(
    "/",
    tags=["root"],
    summary="Page d'accueil",
    description="Page d'accueil simple de l'API MILES.",
)
async def root_web() -> HTMLResponse:
    """Page d'accueil simple."""
    html = f"""
    <!DOCTYPE html>
    <html lang="fr">
    <head>
        <meta charset="UTF-8">
        <title>MILES_API</title>
    </head>
    <body>
        <h1>MILES_API v{escape(settings.MILES_API_VERSION)}</h1>
        <p>API centrale du projet MILES.</p>
        <ul>
            <li><a href="/docs">Documentation Swagger</a></li>
            <li><a href="/api/v1/health">Santé de l'API</a></li>
            <li><a href="/api/v1/system/status">État du système</a></li>
            <li><a href="/api/v1/esp32/health">Santé ESP32</a></li>
            <li><a href="/api/v1/esp32/status">État ESP32</a></li>
        </ul>
    </body>
    </html>
    """
    return HTMLResponse(content=html)
