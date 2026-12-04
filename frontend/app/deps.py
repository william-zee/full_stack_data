# frontend/app/deps.py
from typing import Annotated
from fastapi import Cookie, Depends


def get_access_token(
    access_token: Annotated[str | None, Cookie()] = None,
) -> str | None:
    return access_token


AccessToken = Annotated[str | None, Depends(get_access_token)]