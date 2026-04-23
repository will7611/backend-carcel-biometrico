from fastapi import Depends, HTTPException, status
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.security import oauth2_scheme
from app.db.session import get_db
from app.models.models import User # Cambiado al modelo unificado

def get_current_user(db: Session = Depends(get_db), token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Sesión inválida o expirada",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        # 1. Decodificar el Token
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
        
    # 2. Buscar al usuario en la nueva tabla 'users'
    user = db.query(User).filter(User.username == username).first()
    
    if user is None:
        raise credentials_exception
    
    # 3. Verificar si el usuario está activo
    if not user.estado:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Este usuario ha sido desactivado del sistema"
        )
        
    return user

# El "Portero" de los roles (Modificado para usar 'rol')
def role_required(allowed_roles: list):
    def decorator(current_user: User = Depends(get_current_user)):
        # Cambiado de .role a .rol para coincidir con tu tabla
        if current_user.rol not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Acceso denegado. Se requiere rol: {', '.join(allowed_roles)}"
            )
        return current_user
    return decorator