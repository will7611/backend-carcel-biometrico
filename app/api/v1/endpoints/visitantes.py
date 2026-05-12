from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.models import Visitante
import face_recognition
import numpy as np
import json
import io

router = APIRouter()

@router.post("/enrolar")
async def enrolar_visitante(
    nombre_completo: str = Form(...),
    ci: str = Form(...),
    edad: int = Form(...),
    parentesco: str = Form(...),
    id_recluso: int = Form(...),
    id_pabellon: int = Form(...),
    con_ninos: str = Form(...),  # Se recibe como string "true"/"false"
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    try:
        # 1. Procesamiento Facial
        contents = await file.read()
        image = face_recognition.load_image_file(io.BytesIO(contents))
        encodings = face_recognition.face_encodings(image)

        if not encodings:
            raise HTTPException(status_code=400, detail="No se detecto rostro en la imagen")
        
        # Convertimos el vector a lista JSON para la DB
        face_vector = json.dumps(encodings[0].tolist())

        # 2. Mapeo de datos
        es_menor = con_ninos.lower() == "true"

        nuevo_visitante = Visitante(
            nombre_completo=nombre_completo.upper(),
            ci=ci,
            edad=edad,
            parentesco=parentesco,
            id_recluso=id_recluso,
            id_pabellon=id_pabellon,
            con_ninos=es_menor,
            imagen=face_vector, # Guardamos el vector JSON
            estado="activo",
            id_personal_enrolador=1 # ID por defecto del admin creado en seed
        )

        db.add(nuevo_visitante)
        db.commit()
        db.refresh(nuevo_visitante)

        return {"status": "success", "message": "Visitante enrolado exitosamente"}

    except Exception as e:
        db.rollback()
        print(f"Error interno: {e}")
        raise HTTPException(status_code=500, detail=str(e))