from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.db.session import get_db
from app.models.models import Pabellon, Recluso
# Verifica que esta línea sea exactamente así:
from app.schemas.user import PabellonCreate, PabellonUpdate, PabellonResponse
from app.api.deps import role_required

router = APIRouter(
    dependencies=[Depends(role_required(["admin"]))]
)

# 1. OBTENER TODOS LOS PABELLONES
@router.get("/", response_model=List[PabellonResponse])
def get_pabellones(db: Session = Depends(get_db)):
    return db.query(Pabellon).order_by(Pabellon.id_pabellon.asc()).all()

# 2. OBTENER UN PABELLÓN POR ID
@router.get("/{id_pabellon}", response_model=PabellonResponse)
def get_pabellon(id_pabellon: int, db: Session = Depends(get_db)):
    db_pabellon = db.query(Pabellon).filter(Pabellon.id_pabellon == id_pabellon).first()
    if not db_pabellon:
        raise HTTPException(
            status_code=404, 
            detail=f"El pabellón con ID {id_pabellon} no existe en la infraestructura."
        )
    return db_pabellon

# 3. CREAR NUEVO PABELLÓN (Con validación de duplicados)
@router.post("/", response_model=PabellonResponse, status_code=status.HTTP_201_CREATED)
def create_pabellon(pabellon_in: PabellonCreate, db: Session = Depends(get_db)):
    # Verificar si el nombre ya existe (El schema ya lo convirtió a mayúsculas)
    db_pabellon = db.query(Pabellon).filter(Pabellon.nombre_pb == pabellon_in.nombre_pb).first()
    if db_pabellon:
        raise HTTPException(
            status_code=400, 
            detail=f"El sector '{pabellon_in.nombre_pb}' ya se encuentra registrado."
        )
    
    nuevo_pabellon = Pabellon(nombre_pb=pabellon_in.nombre_pb)
    db.add(nuevo_pabellon)
    db.commit()
    db.refresh(nuevo_pabellon)
    return nuevo_pabellon

# 4. ACTUALIZAR PABELLÓN
@router.put("/{id_pabellon}", response_model=PabellonResponse)
def update_pabellon(id_pabellon: int, pabellon_in: PabellonUpdate, db: Session = Depends(get_db)):
    db_pabellon = db.query(Pabellon).filter(Pabellon.id_pabellon == id_pabellon).first()
    if not db_pabellon:
        raise HTTPException(status_code=404, detail="Pabellón no encontrado")
    
    # Verificar si el nuevo nombre ya lo tiene otro pabellón
    nombre_duplicado = db.query(Pabellon).filter(
        Pabellon.nombre_pb == pabellon_in.nombre_pb, 
        Pabellon.id_pabellon != id_pabellon
    ).first()
    
    if nombre_duplicado:
        raise HTTPException(status_code=400, detail="Ese nombre de sector ya está asignado a otro ID")

    db_pabellon.nombre_pb = pabellon_in.nombre_pb
    db.commit()
    db.refresh(db_pabellon)
    return db_pabellon

# 5. ELIMINAR PABELLÓN (Con validación de reclusos activos)
@router.delete("/{id_pabellon}", status_code=status.HTTP_200_OK)
def delete_pabellon(id_pabellon: int, db: Session = Depends(get_db)):
    db_pabellon = db.query(Pabellon).filter(Pabellon.id_pabellon == id_pabellon).first()
    if not db_pabellon:
        raise HTTPException(status_code=404, detail="Pabellón no encontrado")
    
    # Verificación de integridad referencial manual para dar mensaje claro
    reclusos_existentes = db.query(Recluso).filter(Recluso.pabellon_id == id_pabellon).first()
    if reclusos_existentes:
        raise HTTPException(
            status_code=400, 
            detail="ACCESO DENEGADO: No se puede eliminar un sector que aún tiene reclusos asignados."
        )
    
    try:
        db.delete(db_pabellon)
        db.commit()
        return {"message": "Sector eliminado correctamente de la base de datos"}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Error de integridad en la base de datos.")