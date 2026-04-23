from sqlalchemy import Column, Integer, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.db.base_class import Base

class FacialData(Base):
    __tablename__ = "facial_data"

    id = Column(Integer, primary_key=True, index=True)
    # APUNTAMOS A LA TABLA PLURAL: "users.id"
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    encoding = Column(JSON, nullable=False)

    user = relationship("User", back_populates="facial_records")