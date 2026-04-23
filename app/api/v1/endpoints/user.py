from fastapi import APIRouter, Depends
from app.api.deps import role_required
from app.models.user import User

router = APIRouter()

@router.get("/panel-seguridad")
def get_security_data(current_user: User = Depends(role_required(["admin"]))):
    return {"mensaje": f"Bienvenido Comandante {current_user.full_name}. Datos de la cárcel cargados."}