# app/seed_db.py
import sys
import os

# Esto permite que Python encuentre el módulo 'app'
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy.orm import Session
from app.db.session import SessionLocal, engine
from app.db.base import Base  # Importante: Base debe importar todos los modelos
from app.models.models import Pabellon, Personal, User
from app.core.security import get_password_hash

def seed_data():
    # --- PASO 1: CREACIÓN FÍSICA DE TABLAS ---
    print("🚀 Creando tablas en PostgreSQL si no existen...")
    try:
        # Esta línea lee tus modelos y crea las tablas en Postgres
        Base.metadata.create_all(bind=engine)
        print("✅ Tablas verificadas/creadas correctamente.")
    except Exception as e:
        print(f"❌ Error al crear tablas: {e}")
        return

    # --- PASO 2: SIEMBRA DE DATOS ---
    db = SessionLocal()
    try:
        print("⏳ Insertando pabellones...")
        pabellones_nombres = [
            "Pabellón A - Régimen Abierto",
            "Pabellón B - Seguridad Media",
            "Pabellón C - Máxima Seguridad",
            "Sección Femenina"
        ]
        
        for nombre in pabellones_nombres:
            exists = db.query(Pabellon).filter(Pabellon.nombre_pb == nombre).first()
            if not exists:
                db.add(Pabellon(nombre_pb=nombre))
        
        # Crear Admin Maestro
        if not db.query(User).filter(User.username == "admin").first():
            print("⏳ Creando usuario administrador...")
            admin_p = Personal(
                ci="000000", 
                nombre="Admin", 
                apellidos="General", 
                fecha_nacimiento_cargo="Jefe de Sistemas"
            )
            db.add(admin_p)
            db.flush() 

            admin_u = User(
                id_personal=admin_p.id_personal, 
                username="admin", 
                password=get_password_hash("admin123"), 
                rol="admin", 
                estado=True
            )
            db.add(admin_u)

        db.commit()
        print("✅ ¡Proceso de seeding completado con éxito!")

    except Exception as e:
        print(f"❌ Error durante el seeding: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_data()