# app/db/base.py
from app.db.base_class import Base 
# Importamos todos los modelos para que SQLAlchemy los reconozca en los metadatos
from app.models.models import (
    User, 
    Personal, 
    Pabellon, 
    Recluso, 
    Visitante, 
    Asignacion, 
    RegistroVisita, 
    Autorizado
)
# AGREGADO: Importamos FacialData para que se cree la tabla de encodings biométricos
from app.models.facial_data import FacialData