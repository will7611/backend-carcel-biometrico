from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
import json

from app.db.session import get_db
from app.models.models import Visitante, Recluso
from app.services.face_engine import FaceEngine

router = APIRouter()

@router.post("/enrolar")
async def enrolar_visitante(
    nombre_completo: str = Form(...),
    ci: str = Form(...),
    edad: int = Form(0),
    parentesco: str = Form(...),
    id_recluso: int = Form(...),
    id_pabellon: int = Form(...),
    id_personal: int = Form(1),
    con_ninos: str = Form("false"), # Recibimos como string desde FormData
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    # 1. Validar duplicados
    if db.query(Visitante).filter(Visitante.ci == ci).first():
        raise HTTPException(status_code=400, detail="Este documento de identidad ya está registrado.")

    # 2. Verificar existencia del recluso
    recluso = db.query(Recluso).filter(Recluso.id_recluso == id_recluso).first()
    if not recluso:
        raise HTTPException(status_code=404, detail="El interno seleccionado no existe en la base de datos.")

    # 3. Procesamiento Biométrico
    image_bytes = await file.read()
    encoding = FaceEngine.generate_encoding(image_bytes)
    
    if encoding is None:
        raise HTTPException(status_code=400, detail="No se detectó un rostro. Asegúrese de mirar a la cámara con buena luz.")

    # 4. Preparar dato para DB
    # Convertimos el string "true"/"false" a booleano real
    bool_ninos = con_ninos.lower() == "true"
    
    # Manejo de encoding (asegurar que sea lista para JSON)
    encoding_list = encoding if isinstance(encoding, list) else encoding.tolist()

    try:
        nuevo_visitante = Visitante(
            nombre_completo=nombre_completo,
            ci=ci,
            edad=edad,
            parentesco=parentesco,
            nombre_privado_libertad=f"{recluso.nombre} {recluso.apellidos}",
            id_pabellon=id_pabellon,
            id_recluso=id_recluso,
            id_personal=id_personal,
            con_ninos=bool_ninos,
            imagen=json.dumps(encoding_list),
            estado="activo"
        )

        db.add(nuevo_visitante)
        db.commit()
        db.refresh(nuevo_visitante)
        
        return {"status": "success", "message": "Enrolamiento biométrico completado"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error interno: {str(e)}")

@router.get("/")
def listar_visitantes(db: Session = Depends(get_db)):
    return db.query(Visitante).all()