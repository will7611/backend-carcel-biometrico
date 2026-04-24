from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, File, UploadFile, Form
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.models import User, Personal, Recluso, Visitante
from app.schemas.user import StaffCreate, UserResponse, Token, ReclusoCreate, VisitanteCreate
from app.core.security import get_password_hash, verify_password, create_access_token
from app.services.face_engine import FaceEngine
import json
import numpy as np
from app.api.deps import role_required, get_current_user

router = APIRouter()

# 1. REGISTRO DE PERSONAL (Usando JSON Body)
@router.post("/register-staff", response_model=UserResponse)
async def register_staff(staff_in: StaffCreate, db: Session = Depends(get_db)):
    # Verificar si el usuario o CI ya existen
    if db.query(User).filter(User.username == staff_in.username).first():
        raise HTTPException(status_code=400, detail="El nombre de usuario ya existe")
    if db.query(Personal).filter(Personal.ci == staff_in.ci).first():
        raise HTTPException(status_code=400, detail="La Cédula de Identidad ya está registrada")

    # A. Crear registro en tabla Personal
    new_personal = Personal(
        ci=staff_in.ci,
        nombre=staff_in.nombre,
        apellidos=staff_in.apellidos,
        fecha_nacimiento_cargo=staff_in.cargo
    )
    db.add(new_personal)
    db.flush() 

    # B. Crear cuenta de Usuario vinculada
    new_user = User(
        id_personal=new_personal.id_personal,
        username=staff_in.username,
        password=get_password_hash(staff_in.password),
        rol=staff_in.rol,
        estado=True
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    return new_user

# 2. REGISTRO DE RECLUSO (Form + File para permitir subir foto)
@router.post("/register-recluso")
async def register_recluso(
    nombre: str = Form(...),
    apellidos: str = Form(...),
    ci: str = Form(...),
    pabellon_id: int = Form(...),
    edad: int = Form(...),
    delito: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    image_bytes = await file.read()
    encoding = FaceEngine.generate_encoding(image_bytes)
    
    if encoding is None:
        raise HTTPException(status_code=400, detail="No se detectó rostro en la imagen")

    new_recluso = Recluso(
        nombre=nombre,
        apellidos=apellidos,
        ci=ci,
        pabellon_id=pabellon_id,
        edad=edad,
        delito=delito,
        face_encoding=json.dumps(encoding.tolist())
    )
    db.add(new_recluso)
    db.commit()
    return {"message": "Recluso registrado con éxito"}

# 3. REGISTRO DE VISITANTE
@router.post("/register-visitante")
async def register_visitante(
    nombre_completo: str = Form(...),
    ci: str = Form(...),
    edad: int = Form(...),
    parentesco: str = Form(...),
    id_recluso: int = Form(...),
    id_personal_enrola: int = Form(...),
    con_ninos: bool = Form(False),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    image_bytes = await file.read()
    encoding = FaceEngine.generate_encoding(image_bytes)
    
    if encoding is None:
        raise HTTPException(status_code=400, detail="No se detectó rostro")

    recluso = db.query(Recluso).filter(Recluso.id_recluso == id_recluso).first()
    if not recluso:
        raise HTTPException(status_code=404, detail="Recluso de referencia no encontrado")

    new_visitante = Visitante(
        nombre_completo=nombre_completo,
        ci=ci,
        edad=edad,
        parentesco=parentesco,
        id_recluso=id_recluso,
        nombre_privado_libertad=f"{recluso.nombre} {recluso.apellidos}",
        id_pabellon=recluso.pabellon_id,
        id_personal=id_personal_enrola,
        imagen=json.dumps(encoding.tolist()),
        con_ninos=con_ninos,
        estado="activo"
    )
    db.add(new_visitante)
    db.commit()
    return {"message": "Visitante registrado y vinculado"}

# 4. LOGIN
@router.post("/login", response_model=Token)
def login(db: Session = Depends(get_db), form_data: OAuth2PasswordRequestForm = Depends()):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.password):
        raise HTTPException(status_code=401, detail="Credenciales incorrectas")
    
    if not user.estado:
        raise HTTPException(status_code=403, detail="Usuario inactivo")

    access_token = create_access_token(data={
        "sub": user.username, 
        "role": user.rol, 
        "id_personal": user.id_personal
    })
    return {"access_token": access_token, "token_type": "bearer"}

# 5. LISTAR PERSONAL (Añadir al final del archivo)
@router.get("/staff", response_model=List[dict])
def get_staff_list(db: Session = Depends(get_db)):
    # Hacemos un Join para obtener los datos de User y su info física de Personal
    staff_query = db.query(User, Personal).join(
        Personal, User.id_personal == Personal.id_personal
    ).all()
    
    # Formateamos la respuesta para que el frontend la lea fácil
    return [
        {
            "id": u.id,
            "id_personal": p.id_personal,
            "username": u.username,
            "rol": u.rol,
            "estado": u.estado,
            "nombre": p.nombre,
            "apellidos": p.apellidos,
            "ci": p.ci,
            "cargo": p.fecha_nacimiento_cargo  # Mapeado a tu columna de cargo
        } for u, p in staff_query
    ]

# 6. ACTUALIZAR PERSONAL
@router.put("/staff/{user_id}")
async def update_staff(user_id: int, staff_in: StaffCreate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    
    persona = db.query(Personal).filter(Personal.id_personal == user.id_personal).first()
    
    # Actualizar datos físicos
    persona.nombre = staff_in.nombre
    persona.apellidos = staff_in.apellidos
    persona.ci = staff_in.ci
    persona.fecha_nacimiento_cargo = staff_in.cargo
    
    # Actualizar cuenta
    user.username = staff_in.username
    user.rol = staff_in.rol
    if staff_in.password: # Solo actualizar si se envía una nueva
        user.password = get_password_hash(staff_in.password)
    
    db.commit()
    return {"message": "Datos actualizados correctamente"}

# 7. ELIMINAR PERSONAL (Baja lógica o física)
@router.delete("/staff/{user_id}")
async def delete_staff(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    
    # Opción A: Borrado físico (Cuidado con las relaciones en cascada)
    id_p = user.id_personal
    db.delete(user)
    db.query(Personal).filter(Personal.id_personal == id_p).delete()
    
    db.commit()
    return {"message": "Funcionario eliminado del sistema"}


def RoleChecker(allowed_roles: list): # <-- Revisa que el nombre sea exacto
    def role_checker(current_user=Depends(get_current_user)):
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="DENEGADO: No tiene los permisos necesarios."
            )
        return current_user
    return role_checker