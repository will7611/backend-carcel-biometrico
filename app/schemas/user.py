from pydantic import BaseModel, Field
from typing import Optional
from datetime import date, datetime

# --- ESQUEMAS PARA EL PERSONAL Y USUARIOS (OFICIALES) ---

class StaffCreate(BaseModel):
    """Para registrar un nuevo oficial (Crea Personal + User)"""
    username: str = Field(..., example="oficial_flores")
    password: str = Field(..., min_length=6)
    ci: str = Field(..., example="1234567 LP")
    nombre: str
    apellidos: str
    cargo: str = Field(..., description="Rango o puesto del oficial")
    rol: str = "policia" # admin, policia

class UserResponse(BaseModel):
    """Lo que devuelve el API al consultar un usuario"""
    id: int
    username: str
    rol: str
    id_personal: int
    estado: bool
    created_at: datetime

    class Config:
        from_attributes = True

# --- ESQUEMAS PARA RECLUSOS ---

class ReclusoCreate(BaseModel):
    nombre: str
    apellidos: str
    ci: str
    pabellon_id: int
    edad: int
    delito: str
    fecha_ingreso: Optional[date] = None

# --- ESQUEMAS PARA VISITANTES ---

class VisitanteCreate(BaseModel):
    nombre_completo: str
    ci: str
    edad: int
    parentesco: str
    id_recluso: int
    con_ninos: bool = False

# --- SEGURIDAD ---

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[str] = None