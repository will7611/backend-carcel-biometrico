from sqlalchemy import Column, Integer, ForeignKey, JSON, String
from sqlalchemy.orm import relationship
from app.db.base_class import Base

class FacialData(Base):
    __tablename__ = "facial_data"
    # Solución al error de duplicados: permite que SQLAlchemy reutilice la definición si ya existe
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True, index=True)
    
    # Relación con el Oficial (User) que capturó el rostro
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    # El vector biométrico (Array de 128 dimensiones)
    encoding = Column(JSON, nullable=False)
    
    # Datos de referencia para auditoría rápida
    sujeto_identificador = Column(String(20), index=True) # CI del Recluso o Visitante
    tipo_sujeto = Column(String(20)) # "visitante", "recluso", "personal"

    # Relación inversa con el Usuario
    user = relationship("User", back_populates="facial_records")