from sqlalchemy import Column, Integer, String, DateTime, func
from sqlalchemy.orm import relationship
from app.models.base import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    display_name = Column(String(80), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relations
    items = relationship("Item", back_populates="owner", cascade="all, delete-orphan")
    reservations = relationship("Reservation", back_populates="borrower")


from pydantic import BaseModel

class OwnerRead(BaseModel):
    id: int
    display_name: str 

    class Config:
        from_attributes = True