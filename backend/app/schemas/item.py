from pydantic import BaseModel, ConfigDict, Field, field_validator
from decimal import Decimal
from app.schemas.user import OwnerRead


class ItemBase(BaseModel):
    titre: str
    description: str | None = None
    tarif_jour: Decimal
    disponible: bool = True


class ItemCreate(ItemBase):
    titre: str = Field(min_length=1, max_length=120)
    tarif_jour: Decimal = Field(gt=0, max_digits=8, decimal_places=2)


class ItemUpdate(BaseModel):
    titre: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = None
    tarif_jour: Decimal | None = Field(default=None, gt=0, max_digits=8, decimal_places=2)
    disponible: bool | None = None

    @field_validator("titre", "tarif_jour", "disponible", mode="before")
    @classmethod
    def refuser_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("ce champ ne peut pas être nul")
        return value


class ItemRead(ItemBase):
    id: int
    owner_id: int
    owner: OwnerRead
    moyenne: float | None = None
    nombre: int = 0

    model_config = ConfigDict(from_attributes=True)