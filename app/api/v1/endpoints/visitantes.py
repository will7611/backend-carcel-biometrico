from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
import json
from typing import List

from app.db.session import get_db
from app.models.models import Visitante, Recluso
from app.services.face_engine import FaceEngine
from app.api.v1.endpoints.auth import RoleChecker, get_current_user

router = APIRouter(
    #dependencies=[Depends(RoleChecker(["admin", "policia"]))]
)

# 1. ENROLAR VISITANTE (POST)
@router.post("/enrolar")
async def enrolar_visitante(
    nombre_completo: str = Form(...),
    ci: str = Form(...),
    edad: int = Form(0),
    parentesco: str = Form(...),
    id_recluso: int = Form(...),
    id_pabellon: int = Form(...),
    id_personal: int = Form(1),
    con_ninos: str = Form("false"), 
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    # Validar duplicados de CI
    ci_clean = ci.upper().strip()
    if db.query(Visitante).filter(Visitante.ci == ci_clean).first():
        raise HTTPException(status_code=400, detail="Este CI ya está registrado.")

    # Verificar recluso
    recluso = db.query(Recluso).filter(Recluso.id_recluso == id_recluso).first()
    if not recluso:
        raise HTTPException(status_code=404, detail="Interno no encontrado.")

    # Biometría
    image_bytes = await file.read()
    encoding = FaceEngine.generate_encoding(image_bytes)
    if encoding is None:
        raise HTTPException(status_code=400, detail="No se detectó rostro en la imagen.")

    encoding_list = encoding.tolist() if hasattr(encoding, 'tolist') else encoding

    try:
        nuevo = Visitante(
            nombre_completo=nombre_completo.upper().strip(),
            ci=ci_clean,
            edad=edad,
            parentesco=parentesco,
            nombre_privado_libertad=f"{recluso.nombre} {recluso.apellidos}",
            id_pabellon=id_pabellon,
            id_recluso=id_recluso,
            id_personal=id_personal,
            con_ninos=(con_ninos.lower() == "true"),
            imagen=json.dumps(encoding_list),
            estado="activo"
        )
        db.add(nuevo)
        db.commit()
        return {"status": "success", "message": "Visitante enrolado correctamente"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

# 2. LISTAR (GET)
@router.get("/")
def listar_visitantes(db: Session = Depends(get_db)):
    return db.query(Visitante).all()

# 3. ACTUALIZAR (PUT)
@router.put("/{id_visitante}")
async def actualizar_visitante(
    id_visitante: int,
    nombre_completo: str = Form(...),
    ci: str = Form(...),
    edad: int = Form(...),
    parentesco: str = Form(...),
    id_recluso: int = Form(...),
    con_ninos: str = Form("false"),
    file: UploadFile = File(None),
    db: Session = Depends(get_db)
):
    visitante = db.query(Visitante).filter(Visitante.id == id_visitante).first()
    if not visitante:
        raise HTTPException(status_code=404, detail="No encontrado")

    recluso = db.query(Recluso).filter(Recluso.id_recluso == id_recluso).first()
    
    visitante.nombre_completo = nombre_completo.upper().strip()
    visitante.ci = ci.upper().strip()
    visitante.edad = edad
    visitante.parentesco = parentesco
    visitante.id_recluso = id_recluso
    visitante.id_pabellon = recluso.pabellon_id if recluso else visitante.id_pabellon
    visitante.nombre_privado_libertad = f"{recluso.nombre} {recluso.apellidos}" if recluso else visitante.nombre_privado_libertad
    visitante.con_ninos = (con_ninos.lower() == "true")

    if file:
        img = await file.read()
        enc = FaceEngine.generate_encoding(img)
        if enc is not None:
            visitante.imagen = json.dumps(enc.tolist() if hasattr(enc, 'tolist') else enc)

    db.commit()
    return {"message": "Actualizado"}

# 4. ELIMINAR (DELETE)
@router.delete("/{id_visitante}")
def eliminar_visitante(id_visitante: int, db: Session = Depends(get_db)):
    v = db.query(Visitante).filter(Visitante.id == id_visitante).first()
    if v:
        db.delete(v)
        db.commit()
    return {"message": "Eliminado"}