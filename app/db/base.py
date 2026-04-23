# app/db/base.py
from app.db.base_class import Base 
# Importamos todo desde el archivo unificado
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