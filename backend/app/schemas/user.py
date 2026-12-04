from pydantic import BaseModel, ConfigDict, EmailStr, Field

# class OwnerRead(BaseModel):
#     id: int
#     display_name: str  # Le nom de ta colonne d'affichage

#     class Config:
#         from_attributes = True



class OwnerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    display_name: str


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    display_name: str = Field(min_length=1, max_length=100)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    display_name: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int