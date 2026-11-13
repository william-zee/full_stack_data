from sqlalchemy import Column, Integer, String, Text, Numeric, Boolean, DateTime, ForeignKey, CheckConstraint, text, func
from sqlalchemy.orm import relationship
from app.models.base import Base

class Item(Base):
    __tablename__ = "items"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    titre = Column(String(120), nullable=False)
    description = Column(Text, nullable=True)
    tarif_jour = Column(Numeric(8, 2), nullable=False)
    disponible = Column(Boolean, server_default=text("true"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint("tarif_jour > 0", name="ck_item_tarif_positif"),
    )

    # Relations
    owner = relationship("User", back_populates="items")
    reservations = relationship("Reservation", back_populates="item", cascade="all, delete-orphan")