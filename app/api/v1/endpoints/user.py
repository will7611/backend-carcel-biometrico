from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.models import User, Personal, Asignacion
from app.api.deps import get_current_user # Tu dependencia de JWT

router = APIRouter()

@router.get("/me")
def get_my_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retorna el perfil completo del oficial logueado"""
    # Buscamos los datos en la tabla Personal vinculada
    staff_data = db.query(Personal).filter(Personal.id_personal == current_user.id_personal).first()
    
    return {
        "username": current_user.username,
        "rol": current_user.rol,
        "nombre_completo": f"{staff_data.nombre} {staff_data.apellidos}",
        "cargo": staff_data.fecha_nacimiento_cargo, # Donde guardamos el rango
        "ci": staff_data.ci
    }

@router.get("/panel-seguridad")
def get_security_data(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Datos sensibles solo para Administradores o Comandantes"""
    # Verificación de rol manual si no usas el decorador role_required
    if current_user.rol != "admin":
        raise HTTPException(status_code=403, detail="Acceso denegado: Se requieren privilegios de Administrador")

    staff = db.query(Personal).filter(Personal.id_personal == current_user.id_personal).first()
    
    return {
        "status": "authorized",
        "mensaje": f"Bienvenido Comandante {staff.nombre}. Datos de la cárcel cargados.",
        "configuracion_sistema": "Activa",
        "logs_criticos": "Sin novedades"
    }

@router.get("/mi-asignacion")
def get_my_assignment(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retorna el pabellón que tiene asignado el oficial actual"""
    asignacion = db.query(Asignacion).filter(Asignacion.id_personal == current_user.id_personal).first()
    
    if not asignacion:
        return {"mensaje": "No tienes un pabellón asignado actualmente"}
        
    return {
        "pabellon": asignacion.pabellon.nombre_pb,
        "id_pabellon": asignacion.id_pabellon
    }