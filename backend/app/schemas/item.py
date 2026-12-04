from pydantic import BaseModel, ConfigDict
from decimal import Decimal
from typing import Optional

class ItemBase(BaseModel):
    titre: str
    description: Optional[str] = None
    tarif_jour: Decimal
    disponible: bool = True

class ItemCreate(ItemBase):
    pass
class ItemUpdate(BaseModel):
    titre: Optional[str] = None
    description: Optional[str] = None
    tarif_jour: Optional[Decimal] = None
    disponible: Optional[bool] = None

class ItemRead(ItemBase):
    id: int
    owner_id: int

    model_config = ConfigDict(from_attributes=True)
from pydantic import BaseModel
from decimal import Decimal
from app.schemas.user import OwnerRead  

class ItemRead(BaseModel):
    id: int
    titre: str
    tarif_jour: Decimal  
    owner: OwnerRead 
    moyenne: float | None = None
    nombre: int = 0

    class Config:
        from_attributes = True