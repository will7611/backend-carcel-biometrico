from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import sys

from app.core.config import settings
from app.db.session import engine
from app.models.models import Base 
from app.seed_db import seed_data
from app.api.v1.endpoints import auth, access, pabellones, reclusos, visitantes

def init_db():
    print("\n" + "="*60)
    print("INICIANDO CONEXION: PostgreSQL + Sistema Bioprison")
    print("="*60)
    try:
        Base.metadata.create_all(bind=engine)
        print("STATUS: Tablas sincronizadas exitosamente.")
        tablas = list(Base.metadata.tables.keys())
        print(f"MODELOS DETECTADOS: {', '.join(tablas)}")
    except Exception as e:
        print("ERROR CRITICO: No se pudo conectar a la base de datos.")
        error_msg = str(e).encode('ascii', 'ignore').decode('ascii')
        print(f"DETALLE: {error_msg}")
        print("="*60 + "\n")

init_db()

app = FastAPI(
    title=f"{settings.PROJECT_NAME}",
    version="1.0.0",
    description="Backend de Control Biométrico - Policía Boliviana"
)

# === CORRECCIÓN CRÍTICA DE CORS ===
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/auth", tags=["Seguridad"])
app.include_router(pabellones.router, prefix="/pabellones", tags=["Infraestructura"])
app.include_router(reclusos.router, prefix="/reclusos", tags=["Reclusos"])
app.include_router(visitantes.router, prefix="/visitantes", tags=["Visitantes"])
app.include_router(access.router, prefix="/access", tags=["Biometria"])

@app.on_event("startup")
async def startup_event():
    print("\n" + "*"*60)
    print("SISTEMA BIO-CONTROL OPERATIVO")
    print("INSTITUCION: Policia Boliviana")
    print("DESARROLLADOR: Wilson Fabio Flores Taboada")
    print("*"*60)
    
    try:
        print(">> Ejecutando proceso de Seeding...")
        seed_data()
        print(">> STATUS: Seeding completado o verificado con éxito.")
    except Exception as e:
        # AHORA SÍ VEREMOS EL ERROR EN LA CONSOLA
        print(f">> ADVERTENCIA EN EL SEEDING: {str(e)}")
        
    print("Listo para recibir peticiones en puerto 8000\n")

@app.get("/", tags=["Estado"])
def health_check():
    return {"status": "online", "system": "Bioprison"}