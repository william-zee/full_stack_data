# frontend/app/deps.py
import base64
import binascii
import json
from typing import Annotated

from fastapi import Cookie, Depends


def get_access_token(
    access_token: Annotated[str | None, Cookie()] = None,
) -> str | None:
    return access_token


AccessToken = Annotated[str | None, Depends(get_access_token)]


def get_user_id_from_token(token: str | None) -> int | None:
    """Lit le sujet du JWT pour adapter l'affichage; l'API reste seule autorisée à le valider."""
    if not token:
        return None

    try:
        encoded_payload = token.split(".")[1]
        payload = base64.urlsafe_b64decode(
            encoded_payload + "=" * (-len(encoded_payload) % 4)
        )
        subject = json.loads(payload).get("sub")
        return int(subject)
    except (IndexError, ValueError, TypeError, json.JSONDecodeError, binascii.Error):
        return None