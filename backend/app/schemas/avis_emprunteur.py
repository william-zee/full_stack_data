from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator


class AvisEmprunteurCreate(BaseModel):
    note: Annotated[StrictInt, Field(ge=1, le=5)]
    commentaire: str | None = None

    @field_validator("commentaire", mode="before")
    @classmethod
    def normalize_commentaire(cls, value: object) -> object:
        if isinstance(value, str):
            commentaire = value.strip()
            return commentaire or None
        return value


class AvisEmprunteurRead(BaseModel):
    id: int
    reservation_id: int
    note: int
    commentaire: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CommentaireAvisEmprunteurRead(BaseModel):
    note: int
    commentaire: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ReputationEmprunteurRead(BaseModel):
    moyenne: float | None
    nombre: int
    commentaires: list[CommentaireAvisEmprunteurRead]


class AvisEmprunteurOwnerRead(BaseModel):
    avis_par_reservation: dict[int, AvisEmprunteurRead]
    reputations_par_emprunteur: dict[int, ReputationEmprunteurRead]
