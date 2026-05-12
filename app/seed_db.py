import sys
import os
import random
from datetime import date
from sqlalchemy.orm import Session
from passlib.context import CryptContext

# Configuración de rutas
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.session import SessionLocal
from app.models.models import Base, Pabellon, Personal, User, Recluso

# Usamos el motor de encriptación directamente aquí para asegurar compatibilidad 100%
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def seed_data():
    """
    Puebla la base de datos con los sectores y usuarios iniciales.
    Si los usuarios ya existen, actualiza sus contraseñas para evitar bloqueos.
    """
    print("\n" + "="*60)
    print("👮 SISTEMA DE CONTROL BIOMÉTRICO - POLICÍA BOLIVIANA")
    print("🚀 Iniciando Proceso de Seeding de Datos...")
    print("="*60)
    
    db = SessionLocal()
    try:
        # --- 1. SEED PABELLONES (Sectores) ---
        print("⏳ Configurando sectores: PABELLÓN 4, POBLACIÓN, MUJERES...")
        pabellones_nombres = ["PABELLÓN 4", "POBLACIÓN", "MUJERES"]
        pabellones_db = []

        for nombre in pabellones_nombres:
            pab = db.query(Pabellon).filter(Pabellon.nombre_pb == nombre).first()
            if not pab:
                pab = Pabellon(nombre_pb=nombre)
                db.add(pab)
                db.flush() 
            pabellones_db.append(pab)

        # --- 2. SEED PERSONAL Y USUARIOS ---
        print("⏳ Generando y verificando credenciales operativas...")
        
        oficiales_data = [
            {
                "ci": "7704701", "nom": "Luis", "ape": "Oficial", 
                "cargo": "Director de Seguridad", "user": "admin", 
                "pass": "admin123", "rol": "admin"
            },
            {
                "ci": "8805602", "nom": "Juan", "ape": "Técnico", 
                "cargo": "Encargado Biometría", "user": "tecnico", 
                "pass": "tec123", "rol": "tecnico"
            },
            {
                "ci": "9906503", "nom": "Carlos", "ape": "Sargento", 
                "cargo": "Jefe de Guardia", "user": "policia", 
                "pass": "pol123", "rol": "policia"
            }
        ]

        for o in oficiales_data:
            # Buscar si existe el Personal
            pers = db.query(Personal).filter(Personal.ci == o["ci"]).first()
            if not pers:
                pers = Personal(
                    ci=o["ci"],
                    nombre=o["nom"],
                    apellidos=o["ape"],
                    cargo_rango=o["cargo"],
                    sexo="M"
                )
                db.add(pers)
                db.flush() # Generar ID

            # Buscar si existe el Usuario vinculado
            usr = db.query(User).filter(User.username == o["user"]).first()
            if not usr:
                nuevo_user = User(
                    id_personal=pers.id_personal,
                    username=o["user"],
                    password=get_password_hash(o["pass"]),
                    rol=o["rol"],
                    estado=True
                )
                db.add(nuevo_user)
                print(f"✅ NUEVO Oficial: {o['nom']} -> Usuario: {o['user']}")
            else:
                # ¡AQUÍ ESTÁ LA REPARACIÓN! Si el usuario ya existe, le arreglamos la contraseña
                usr.password = get_password_hash(o["pass"])
                print(f"⚡ ACTUALIZADO: Contraseña restablecida para -> {o['user']}")

        # --- 3. SEED RECLUSOS DE PRUEBA ---
        if db.query(Recluso).count() < 3:
            print("⏳ Generando internos de prueba...")
            nombres_p = ["MARIO", "JORGE", "RENE"]
            apellidos_p = ["MAMANI", "QUISPE", "VARGAS"]
            
            for i in range(3):
                recluso = Recluso(
                    ci=f"10000{i}",
                    nombre=random.choice(nombres_p),
                    apellidos=random.choice(apellidos_p),
                    pabellon_id=pabellones_db[0].id_pabellon,
                    edad=random.randint(25, 55),
                    delito="INVESTIGACIÓN PREVENTIVA",
                    fecha_ingreso=date.today()
                )
                db.add(recluso)

        db.commit()
        print("\n" + "="*60)
        print("✨ SEEDING FINALIZADO CORRECTAMENTE")
        print("="*60 + "\n")

    except Exception as e:
        db.rollback()
        print(f"❌ ERROR EN SEEDING: {str(e)}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_data()