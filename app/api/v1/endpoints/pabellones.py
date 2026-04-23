from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel

from app.db.session import get_db
from app.models.models import Pabellon

router = APIRouter()

# --- SCHEMAS PARA VALIDACIÓN ---
class PabellonBase(BaseModel):
    nombre_pb: str

class PabellonCreate(PabellonBase):
    pass

class PabellonUpdate(PabellonBase):
    pass

class PabellonResponse(PabellonBase):
    id_pabellon: int

    class Config:
        from_attributes = True


# --- ENDPOINTS ---

# 1. Obtener todos los pabellones
@router.get("/", response_model=List[PabellonResponse])
def get_pabellones(db: Session = Depends(get_db)):
    return db.query(Pabellon).all()

# 2. Obtener un pabellón por ID
@router.get("/{id}", response_model=PabellonResponse)
def get_pabellon(id: int, db: Session = Depends(get_db)):
    pabellon = db.query(Pabellon).filter(Pabellon.id_pabellon == id).first()
    if not pabellon:
        raise HTTPException(status_code=404, detail="Pabellón no encontrado")
    return pabellon

# 3. Crear nuevo pabellón
@router.post("/", response_model=PabellonResponse, status_code=status.HTTP_201_CREATED)
def create_pabellon(pabellon_in: PabellonCreate, db: Session = Depends(get_db)):
    # Opcional: Verificar si el nombre ya existe
    db_pabellon = db.query(Pabellon).filter(Pabellon.nombre_pb == pabellon_in.nombre_pb).first()
    if db_pabellon:
        raise HTTPException(status_code=400, detail="El nombre del pabellón ya existe")
    
    nuevo_pabellon = Pabellon(nombre_pb=pabellon_in.nombre_pb)
    db.add(nuevo_pabellon)
    db.commit()
    db.refresh(nuevo_pabellon)
    return nuevo_pabellon

# 4. Actualizar pabellón
@router.put("/{id}", response_model=PabellonResponse)
def update_pabellon(id: int, pabellon_in: PabellonUpdate, db: Session = Depends(get_db)):
    db_pabellon = db.query(Pabellon).filter(Pabellon.id_pabellon == id).first()
    if not db_pabellon:
        raise HTTPException(status_code=404, detail="Pabellón no encontrado")
    
    db_pabellon.nombre_pb = pabellon_in.nombre_pb
    db.commit()
    db.refresh(db_pabellon)
    return db_pabellon

# 5. Eliminar pabellón
@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_pabellon(id: int, db: Session = Depends(get_db)):
    db_pabellon = db.query(Pabellon).filter(Pabellon.id_pabellon == id).first()
    if not db_pabellon:
        raise HTTPException(status_code=404, detail="Pabellón no encontrado")
    
    try:
        db.delete(db_pabellon)
        db.commit()
    except Exception:
        # Esto ocurre si el pabellón tiene reclusos asociados (integridad referencial)
        db.rollback()
        raise HTTPException(
            status_code=400, 
            detail="No se puede eliminar el pabellón porque tiene reclusos asignados."
        )
    return None