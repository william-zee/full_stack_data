from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import relationship

from app.models.base import Base


class Avis(Base):
    __tablename__ = "avis"

    id = Column(Integer, primary_key=True, index=True)
    reservation_id = Column(
        Integer,
        ForeignKey(
            "reservations.id",
            name="fk_avis_reservation_id",
            ondelete="CASCADE",
        ),
        nullable=False,
    )
    note = Column(Integer, nullable=False)
    commentaire = Column(Text, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    __table_args__ = (
        UniqueConstraint("reservation_id", name="uq_avis_reservation_id"),
        CheckConstraint("note >= 1 AND note <= 5", name="ck_avis_note_range"),
    )

    reservation = relationship("Reservation", back_populates="avis")
