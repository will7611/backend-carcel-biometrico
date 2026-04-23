from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import time

# Importamos la configuración y la conexión
from app.core.config import settings
from app.db.session import engine
# Es vital importar Base desde .db.base para que reconozca los modelos User y FacialData
from app.db.base import Base 

# Importamos los controladores de las rutas
from app.api.v1.endpoints import auth, access, pabellones, reclusos, visitantes 

# 1. Sincronización con PostgreSQL
# Intentamos crear las tablas. Si Postgres no está listo, lanzará un error descriptivo.
try:
    print("⏳ Conectando con la base de datos PostgreSQL...")
    Base.metadata.create_all(bind=engine)
    print("✅ Tablas sincronizadas exitosamente en PostgreSQL.")
    print("📋 Tablas detectadas:", list(Base.metadata.tables.keys()))
except Exception as e:
    print("❌ ERROR: No se pudo conectar a PostgreSQL.")
    print(f"🔍 Detalle: {e}")
    print("👉 Asegúrate de que Postgres esté corriendo y las credenciales en .env sean correctas.")

# 2. Inicialización de la APP
app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="Sistema de Control Penitenciario con Reconocimiento Facial - Policía Boliviana"
)

# 3. Configuración de Seguridad CORS
# Permite que el frontend (Vue.js) consuma los servicios del backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # En producción, usar una lista de dominios permitidos
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 4. Registro de Rutas (Routers)
# Rutas para Login, Registro de Personal y Gestión de Usuarios
app.include_router(auth.router, prefix="/auth", tags=["Autenticación"])

# Rutas para el Motor Biométrico (Escaneo y Verificación Facial)
app.include_router(access.router, prefix="/access", tags=["Biometría"])
# 👇 AGREGA ESTA LÍNEA QUE FALTA PARA QUE VUE PUEDA VER LOS PABELLONES
app.include_router(pabellones.router, prefix="/pabellones", tags=["Infraestructura"])
# 2. AHORA SÍ FUNCIONARÁ ESTA LÍNEA
app.include_router(reclusos.router, prefix="/reclusos", tags=["Reclusos"])

app.include_router(visitantes.router, prefix="/visitantes", tags=["Visitantes"])
# 5. Punto de verificación de estado (Health Check)
@app.get("/", tags=["General"])
def read_root():
    return {
        "status": "online",
        "message": f"Sistema BIO-CONTROL {settings.PROJECT_NAME} operativo",
        "docs": "/docs",
        "institution": "Policía Boliviana",
        "db_engine": "PostgreSQL"
    }