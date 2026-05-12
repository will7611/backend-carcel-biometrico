from pydantic import BaseModel, Field, validator
from typing import List, Optional
from datetime import date, datetime

# Patrón para CI boliviano: 5 a 10 números, opcionalmente un guion y 1 o 2 letras/números
PATTERN_CI = r"^[0-9]{5,10}([- ]?[0-9A-Z]{1,2})?$"

# ==============================================================================
# 1. ESQUEMAS PARA PABELLONES (Requerido por pabellones.py)
# ==============================================================================
class PabellonBase(BaseModel):
    nombre_pb: str = Field(..., min_length=3, max_length=100)

    @validator('nombre_pb')
    def clean_and_upper(cls, v):
        if not v.strip():
            raise ValueError('El nombre del pabellón no puede estar vacío')
        return v.strip().upper()

class PabellonCreate(PabellonBase):
    pass

class PabellonUpdate(PabellonBase):
    pass

class PabellonResponse(PabellonBase):
    id_pabellon: int

    class Config:
        from_attributes = True

# ==============================================================================
# 2. ESQUEMAS PARA EL PERSONAL Y USUARIOS (Requerido por auth.py)
# ==============================================================================
class StaffBase(BaseModel):
    nombre: str = Field(..., min_length=2, max_length=100)
    apellidos: str = Field(..., min_length=2, max_length=100)
    ci: str = Field(..., pattern=PATTERN_CI)
    cargo: str = Field(..., min_length=3, max_length=100)
    sexo: str = Field("M", pattern="^(M|F)$")
    rol: str = Field("policia", pattern="^(admin|policia|tecnico)$")

    @validator('ci')
    def uppercase_ci(cls, v):
        return v.upper().strip()

class StaffCreate(StaffBase):
    username: str = Field(..., min_length=4, max_length=30, pattern=r"^[a-zA-Z0-9_]+$")
    password: str = Field(..., min_length=6)

class UserResponse(BaseModel):
    id: int
    username: str
    rol: str
    id_personal: int
    estado: bool
    created_at: datetime
    # Opcionales para listados compuestos
    nombre: Optional[str] = None
    apellidos: Optional[str] = None
    ci: Optional[str] = None
    cargo: Optional[str] = None

    class Config:
        from_attributes = True

# ==============================================================================
# 3. ESQUEMAS PARA RECLUSOS (Requerido por reclusos.py)
# ==============================================================================
class ReclusoCreate(BaseModel):
    nombre: str = Field(..., min_length=2)
    apellidos: str = Field(..., min_length=2)
    ci: str = Field(..., pattern=PATTERN_CI)
    pabellon_id: int = Field(..., gt=0)
    edad: int = Field(..., ge=18, le=110)
    delito: str = Field(..., min_length=4)
    fecha_ingreso: Optional[date] = None

    @validator('ci')
    def uppercase_ci(cls, v):
        return v.upper().strip()

# ==============================================================================
# 4. ESQUEMAS PARA VISITANTES (Requerido por visitantes.py)
# ==============================================================================
class VisitanteCreate(BaseModel):
    nombre_completo: str = Field(..., min_length=5)
    ci: str = Field(..., pattern=PATTERN_CI)
    edad: int = Field(..., ge=18, le=110)
    parentesco: str = Field(..., min_length=3)
    id_recluso: int = Field(..., gt=0)
    con_ninos: bool = False

    @validator('ci')
    def uppercase_ci(cls, v):
        return v.upper().strip()

# ==============================================================================
# 5. SEGURIDAD (Tokens JWT)
# ==============================================================================
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[str] = None
    id_personal: Optional[int] = None