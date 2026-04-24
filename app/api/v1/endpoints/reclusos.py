from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List
import json

from app.db.session import get_db
from app.models.models import Recluso, Pabellon
from app.services.face_engine import FaceEngine


router = APIRouter()

@router.get("/")
def listar_reclusos(db: Session = Depends(get_db)):
    # Retornamos los reclusos y el nombre de su pabellón
    return db.query(Recluso).all()

@router.post("/register")
async def registrar_recluso(
    nombre: str = Form(...),
    apellidos: str = Form(...),
    ci: str = Form(...),
    pabellon_id: int = Form(...),
    delito: str = Form(...),
    edad: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    # 1. Validar si el recluso ya existe
    if db.query(Recluso).filter(Recluso.ci == ci).first():
        raise HTTPException(status_code=400, detail="El CI ya está registrado")

    # 2. Procesar Rostro
    image_bytes = await file.read()
    encoding = FaceEngine.generate_encoding(image_bytes)
    
    if encoding is None:
        raise HTTPException(status_code=400, detail="No se detectó un rostro claro en la imagen")

    # 3. Guardar en DB
    nuevo_recluso = Recluso(
        nombre=nombre,
        apellidos=apellidos,
        ci=ci,
        pabellon_id=pabellon_id,
        delito=delito,
        edad=edad,
        face_encoding=json.dumps(encoding) # Convertimos el vector a texto JSON
    )
    
    db.add(nuevo_recluso)
    db.commit()
    return {"message": "Recluso registrado y enrolado facialmente"}


# 4. ACTUALIZAR RECLUSO
@router.put("/{id_recluso}")
async def update_recluso(
    id_recluso: int,
    nombre: str = Form(...),
    apellidos: str = Form(...),
    ci: str = Form(...),
    pabellon_id: int = Form(...),
    edad: int = Form(...),
    delito: str = Form(...),
    file: UploadFile = File(None), # La foto es opcional en la edición
    db: Session = Depends(get_db)
):
    recluso = db.query(Recluso).filter(Recluso.id_recluso == id_recluso).first()
    if not recluso:
        raise HTTPException(status_code=404, detail="Recluso no encontrado")

    # Validar si el CI nuevo ya existe en otro recluso
    ci_existente = db.query(Recluso).filter(Recluso.ci == ci, Recluso.id_recluso != id_recluso).first()
    if ci_existente:
        raise HTTPException(status_code=400, detail="El CI ya pertenece a otro interno")

    recluso.nombre = nombre
    recluso.apellidos = apellidos
    recluso.ci = ci.upper().strip()
    recluso.pabellon_id = pabellon_id
    recluso.edad = edad
    recluso.delito = delito

    # Si se subió una nueva foto, actualizar biometría
    if file:
        image_bytes = await file.read()
        encoding = FaceEngine.generate_encoding(image_bytes)
        if encoding is not None:
            recluso.face_encoding = json.dumps(encoding)
        else:
            raise HTTPException(status_code=400, detail="No se detectó rostro en la nueva imagen")

    db.commit()
    return {"message": "Ficha penal actualizada"}

# 5. ELIMINAR RECLUSO
@router.delete("/{id_recluso}")
async def delete_recluso(id_recluso: int, db: Session = Depends(get_db)):
    recluso = db.query(Recluso).filter(Recluso.id_recluso == id_recluso).first()
    if not recluso:
        raise HTTPException(status_code=404, detail="Registro no encontrado")
    
    db.delete(recluso)
    db.commit()
    return {"message": "Registro eliminado del sistema"}
