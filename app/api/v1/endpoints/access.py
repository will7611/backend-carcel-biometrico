from fastapi import APIRouter, Depends, File, UploadFile, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.services.face_engine import FaceEngine
from app.models.facial_data import FacialData
from app.models.user import User
import numpy as np

router = APIRouter()

@router.post("/verify-face")
async def verify_face(file: UploadFile = File(...), db: Session = Depends(get_db)):
    # 1. Leer la imagen que viene de la webcam
    image_bytes = await file.read()
    
    # 2. Generar el vector (encoding) de la cara actual
    current_encoding = FaceEngine.generate_encoding(image_bytes)
    
    if not current_encoding:
        raise HTTPException(status_code=400, detail="No se detecta rostro")

    # 3. Traer todos los rostros conocidos de la base de datos
    known_faces = db.query(FacialData).all()
    
    for face in known_faces:
        # Comparar usando nuestra herramienta FaceEngine
        match = FaceEngine.compare_faces(face.encoding, image_bytes)
        
        if match:
            # Si hay coincidencia, buscamos al usuario
            user = db.query(User).filter(User.id == face.user_id).first()
            return {
                "match": True,
                "user": {
                    "username": user.username,
                    "full_name": user.full_name,
                    "role": user.role
                }
            }
            
    return {"match": False, "detail": "Sujeto no identificado"}