# app/db/base.py
from app.db.base_class import Base 
from app.models.user import User          # <--- Primero la madre
from app.models.facial_data import FacialData  # <--- Luego la hija