from pydantic import BaseModel, ConfigDict
from decimal import Decimal
from app.schemas.user import OwnerRead


class ItemBase(BaseModel):
    titre: str
    description: str | None = None
    tarif_jour: Decimal
    disponible: bool = True


class ItemCreate(ItemBase):
    pass


class ItemUpdate(BaseModel):
    titre: str | None = None
    description: str | None = None
    tarif_jour: Decimal | None = None
    disponible: bool | None = None


class ItemRead(ItemBase):
    id: int
    owner_id: int
    owner: OwnerRead
    moyenne: float | None = None
    nombre: int = 0

    model_config = ConfigDict(from_attributes=True)