from fastapi import APIRouter, Depends, HTTPException, status, File, UploadFile # Agregados File y UploadFile
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User
from app.models.facial_data import FacialData # Importante para guardar la foto
from app.schemas.user import UserCreate, UserResponse, Token
from app.core.security import get_password_hash, verify_password, create_access_token
from app.services.face_engine import FaceEngine # Tu motor de IA

# 1. PRIMERO DEFINIMOS EL ROUTER (Esto evita el NameError)
router = APIRouter()

# 2. RUTAS EXISTENTES (Login y Registro de datos)
@router.post("/register", response_model=UserResponse)
def register_user(user_in: UserCreate, db: Session = Depends(get_db)):
    # ... tu código de registro de usuario que ya tenías ...
    user_exists = db.query(User).filter(User.username == user_in.username).first()
    if user_exists:
        raise HTTPException(status_code=400, detail="Usuario ya existe")
    
    new_user = User(
        username=user_in.username,
        full_name=user_in.full_name,
        role=user_in.role,
        hashed_password=get_password_hash(user_in.password),
        is_active=True
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@router.post("/login", response_model=Token)
def login(db: Session = Depends(get_db), form_data: OAuth2PasswordRequestForm = Depends()):
    # ... tu código de login que ya tenías ...
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Credenciales incorrectas")
    
    access_token = create_access_token(data={"sub": user.username, "role": user.role})
    return {"access_token": access_token, "token_type": "bearer"}

# 3. NUEVA RUTA DE REGISTRO FACIAL (Debe ir después de 'router = APIRouter()')
@router.post("/register-face/{user_id}")
async def register_face(
    user_id: int, 
    file: UploadFile = File(...), 
    db: Session = Depends(get_db)
):
    """Ruta para recibir la foto y guardar el encoding biométrico"""
    image_bytes = await file.read()
    
    # Usamos tu FaceEngine
    encoding_list = FaceEngine.generate_encoding(image_bytes)
    
    if not encoding_list:
        raise HTTPException(
            status_code=400, 
            detail="No se detectó ningún rostro. Intente de nuevo."
        )
    
    # Guardar en PostgreSQL
    new_facial_data = FacialData(
        user_id=user_id,
        encoding=encoding_list
    )
    
    db.add(new_facial_data)
    db.commit()
    
    return {"message": "Biometría facial registrada con éxito"}