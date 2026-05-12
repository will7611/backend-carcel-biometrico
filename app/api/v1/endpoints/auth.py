from fastapi import APIRouter, Depends, HTTPException, Form, status
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from pydantic import BaseModel
import traceback
from datetime import datetime, timedelta

from app.db.session import get_db
from app.models.models import Personal, User
from app.core.security import get_password_hash

# Intentar importar la creación de tokens reales del proyecto
try:
    from app.core.security import create_access_token
except ImportError:
    # Fallback de seguridad si no encuentra el módulo
    from jose import jwt
    SECRET_KEY = "secreto_policial_boliviana_seguridad_maxima"
    ALGORITHM = "HS256"
    def create_access_token(data: dict):
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(hours=12)
        to_encode.update({"exp": expire})
        return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

router = APIRouter()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Esquema para la actualización de estado
class StatusUpdate(BaseModel):
    estado: bool

# ==============================================================================
# 0. LOGIN DE SISTEMA (Acceso de Oficiales y Administradores)
# ==============================================================================
@router.post("/login")
async def login(
    username: str = Form(None),
    usuario: str = Form(None),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        usuario_input = username or usuario
        if not usuario_input:
            raise HTTPException(status_code=400, detail="Usuario requerido")

        user_db = db.query(User).filter(User.username == usuario_input).first()
        if not user_db:
            raise HTTPException(status_code=401, detail="El usuario no existe")

        # Validación dual: Texto plano (admin inicial) o Hash (nuevos oficiales)
        password_valida = False
        if user_db.password == password:
            password_valida = True
        else:
            try:
                password_valida = pwd_context.verify(password, user_db.password)
            except Exception:
                password_valida = False 

        if not password_valida:
            raise HTTPException(status_code=401, detail="Credenciales incorrectas")

        if not user_db.estado:
            raise HTTPException(status_code=403, detail="Oficial inactivo/suspendido")

        personal_db = db.query(Personal).filter(Personal.id_personal == user_db.id_personal).first()
        nombre_oficial = f"{personal_db.nombre} {personal_db.apellidos}".strip() if personal_db else "Comando Central"

        # Generación de Token JWT Real para evitar el error 401 en otras rutas
        token_payload = {"sub": user_db.username, "role": user_db.rol}
        token_jwt = create_access_token(data=token_payload)

        return {
            "status": "success",
            "message": "Acceso Autorizado",
            "access_token": token_jwt,
            "token": token_jwt,
            "token_type": "bearer",
            "user": {
                "id": user_db.id,
                "username": user_db.username,
                "rol": user_db.rol,
                "id_personal": user_db.id_personal,
                "nombre": nombre_oficial
            }
        }
    except HTTPException as he:
        raise he
    except Exception as e:
        print(f"Error CRÍTICO en Login: {str(e)}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

# ==============================================================================
# 1. REGISTRO DE PERSONAL (OFICIALES, TÉCNICOS Y ADMINS)
# ==============================================================================
@router.post("/register-staff")
async def register_staff(data: dict, db: Session = Depends(get_db)):
    try:
        ci_input = data.get("ci")
        if not ci_input:
            return {"status": "error", "message": "El CI es obligatorio."}

        nombre_completo = data.get("nombre_completo") or data.get("nombre", "Oficial")
        apellidos_input = data.get("apellidos", "")
        
        # Lógica para separar nombres y apellidos si vienen juntos
        if not apellidos_input and " " in nombre_completo:
            partes = nombre_completo.split(" ", 1)
            nombre_input = partes[0]
            apellidos_input = partes[1] if len(partes) > 1 else ""
        else:
            nombre_input = nombre_completo

        cargo_input = data.get("cargo") or "Oficial"
        usuario_input = data.get("usuario") or ci_input
        password_plano = data.get("password", "123456")
        rol_sistema = data.get("rol", "policia") # admin, tecnico, policia
        
        if db.query(Personal).filter(Personal.ci == ci_input).first():
            return {"status": "error", "message": f"El CI {ci_input} ya está registrado."}

        # Crear registro físico
        nuevo_personal = Personal(
            ci=ci_input,
            nombre=nombre_input,
            apellidos=apellidos_input,
            sexo=data.get("sexo", "M"),
            cargo_rango=cargo_input
        )
        db.add(nuevo_personal)
        db.flush() 

        # Crear cuenta de acceso
        nuevo_user = User(
            id_personal=nuevo_personal.id_personal,
            username=usuario_input,
            password=get_password_hash(password_plano),
            rol=rol_sistema,
            estado=True
        )
        db.add(nuevo_user)
        db.commit() 
        db.refresh(nuevo_personal)

        return {
            "status": "success", 
            "message": "Funcionario registrado exitosamente.",
            "id_personal": nuevo_personal.id_personal
        }
    except Exception as e:
        db.rollback()
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Error al registrar personal")

# ==============================================================================
# 2. LISTAR PERSONAL COMPLETO
# ==============================================================================
@router.get("/staff")
async def get_staff_list(db: Session = Depends(get_db)):
    try:
        resultados = db.query(Personal, User).outerjoin(User, Personal.id_personal == User.id_personal).order_by(Personal.id_personal.desc()).all()
        
        lista = []
        for personal, user in resultados:
            lista.append({
                "id": personal.id_personal,
                "nombre": f"{personal.nombre} {personal.apellidos}".strip(),
                "ci": personal.ci,
                "cargo": personal.cargo_rango or "Oficial",
                "usuario": user.username if user else "Sin Cuenta",
                "estado": "Activo" if user and user.estado else "Inactivo",
                "rol": user.rol if user else "N/A"
            })
        return lista
    except Exception as e:
        raise HTTPException(status_code=500, detail="Error al cargar personal")

# ==============================================================================
# 3. CAMBIAR ESTADO (Inhabilitar / Habilitar Acceso)
# ==============================================================================
@router.patch("/staff/{id_personal}/status")
async def toggle_staff_status(id_personal: int, update_data: StatusUpdate, db: Session = Depends(get_db)):
    try:
        user_db = db.query(User).filter(User.id_personal == id_personal).first()
        if not user_db:
            raise HTTPException(status_code=404, detail="Usuario no encontrado")
            
        user_db.estado = update_data.estado
        db.commit()
        
        return {
            "status": "success", 
            "message": f"Estado actualizado a {'Activo' if update_data.estado else 'Inactivo'}"
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail="Error al actualizar estado")