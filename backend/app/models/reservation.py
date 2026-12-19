from sqlalchemy import Column, Integer, String, Date, ForeignKey, CheckConstraint, text
from sqlalchemy.orm import relationship
from app.models.base import Base

class Reservation(Base):
    __tablename__ = "reservations"

    id = Column(Integer, primary_key=True, index=True)
    item_id = Column(Integer, ForeignKey("items.id", ondelete="CASCADE"), nullable=False, index=True)
    borrower_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    date_debut = Column(Date, nullable=False)
    date_fin = Column(Date, nullable=False)
    statut = Column(String, server_default=text("'active'"), nullable=False)

    __table_args__ = (
        CheckConstraint("date_fin > date_debut", name="ck_reservation_dates"),
        CheckConstraint("statut IN ('active', 'annulee', 'terminee')", name="ck_reservation_statut_valide"),
    )

    # Relations
    item = relationship("Item", back_populates="reservations")
    borrower = relationship("User", back_populates="reservations")
    avis = relationship(
        "Avis",
        back_populates="reservation",
        cascade="all, delete-orphan",
        passive_deletes=True,
        uselist=False,
    )
    avis_emprunteur = relationship(
        "AvisEmprunteur",
        back_populates="reservation",
        cascade="all, delete-orphan",
        passive_deletes=True,
        uselist=False,
    )