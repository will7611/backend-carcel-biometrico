from sqlalchemy import Column, Integer, String, Boolean
from sqlalchemy.orm import relationship
from app.db.base_class import Base # Usa la misma base que FacialData

class User(Base):
    __tablename__ = "users" # Tabla en plural

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="visitante")
    is_active = Column(Boolean, default=True)

    # Añade esta relación para que User reconozca sus fotos
    facial_records = relationship("FacialData", back_populates="user", cascade="all, delete-orphan")