from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator


class AvisCreate(BaseModel):
    note: Annotated[StrictInt, Field(ge=1, le=5)]
    commentaire: str | None = None

    @field_validator("commentaire", mode="before")
    @classmethod
    def normalize_blank_comment(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value


class AvisRead(BaseModel):
    id: int
    reservation_id: int
    note: int
    commentaire: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ReputationRead(BaseModel):
    moyenne: float | None
    nombre: int
