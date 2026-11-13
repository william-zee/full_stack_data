from pydantic import BaseModel

class OwnerRead(BaseModel):
    id: int
    display_name: str  # Le nom de ta colonne d'affichage

    class Config:
        from_attributes = True