from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Date, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.session import Base  # Asegúrate de que esta sea la ruta correcta a tu Base

# ==============================================================================
# 1. DATOS FACIALES (Se define antes o se referencia correctamente)
# ==============================================================================
class FacialData(Base):
    __tablename__ = "facial_data"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    encoding = Column(Text)  # Vector del rostro en formato JSON/String
    created_at = Column(DateTime, server_default=func.now())

    user = relationship("User", back_populates="facial_records")

# ==============================================================================
# 2. PERSONAL (Entidad física de los oficiales)
# ==============================================================================
class Personal(Base):
    __tablename__ = "personal"
    id_personal = Column(Integer, primary_key=True, index=True)
    ci = Column(String(20), unique=True, nullable=False)
    nombre = Column(String(100), nullable=False)
    apellidos = Column(String(100), nullable=False)
    sexo = Column(String(10))
    cargo_rango = Column(String(100)) 
    
    user = relationship("User", back_populates="personal", uselist=False)
    asignaciones = relationship("Asignacion", back_populates="personal")
    visitas_registradas = relationship("RegistroVisita", back_populates="oficial")
    visitantes_enrolados = relationship("Visitante", back_populates="oficial_enrolador")

# ==============================================================================
# 3. USUARIOS (Cuentas de acceso y Roles)
# ==============================================================================
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    id_personal = Column(Integer, ForeignKey("personal.id_personal"))
    username = Column(String(50), unique=True, index=True, nullable=False)
    password = Column(String(255), nullable=False)
    rol = Column(String(20), default="policia") 
    estado = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    
    personal = relationship("Personal", back_populates="user")
    # Ahora FacialData existe, por lo que este mapeo no fallará
    facial_records = relationship("FacialData", back_populates="user", cascade="all, delete-orphan")

# ==============================================================================
# 4. PABELLONES
# ==============================================================================
class Pabellon(Base):
    __tablename__ = "pabellones"
    id_pabellon = Column(Integer, primary_key=True, index=True)
    nombre_pb = Column(String(100), nullable=False)
    
    reclusos = relationship("Recluso", back_populates="pabellon")
    asignaciones = relationship("Asignacion", back_populates="pabellon")
    registros_visitas = relationship("RegistroVisita", back_populates="pabellon")

# ==============================================================================
# 5. RECLUSOS
# ==============================================================================
class Recluso(Base):
    __tablename__ = "reclusos"
    id_recluso = Column(Integer, primary_key=True, index=True)
    ci = Column(String(20), unique=True)
    nombre = Column(String(100))
    apellidos = Column(String(100))
    pabellon_id = Column(Integer, ForeignKey("pabellones.id_pabellon"))
    edad = Column(Integer)
    delito = Column(Text)
    fecha_ingreso = Column(Date)
    face_encoding = Column(Text)
    
    pabellon = relationship("Pabellon", back_populates="reclusos")
    visitantes_asignados = relationship("Visitante", back_populates="recluso")

# ==============================================================================
# 6. VISITANTES
# ==============================================================================
class Visitante(Base):
    __tablename__ = "visitantes"
    id = Column(Integer, primary_key=True, index=True)
    nombre_completo = Column(String(200))
    ci = Column(String(20), unique=True)
    edad = Column(Integer)
    parentesco = Column(String(50))
    id_recluso = Column(Integer, ForeignKey("reclusos.id_recluso"))
    id_personal_enrolador = Column(Integer, ForeignKey("personal.id_personal"))
    id_pabellon = Column(Integer, ForeignKey("pabellones.id_pabellon"))
    
    imagen = Column(Text) 
    con_ninos = Column(Boolean, default=False)
    estado = Column(String(20), default="activo")
    
    recluso = relationship("Recluso", back_populates="visitantes_asignados")
    historial_visitas = relationship("RegistroVisita", back_populates="visitante")
    oficial_enrolador = relationship("Personal", back_populates="visitantes_enrolados")

# ==============================================================================
# 7. REGISTRO DE VISITAS
# ==============================================================================
class RegistroVisita(Base):
    __tablename__ = "registro_visitas"
    id_registro = Column(Integer, primary_key=True, index=True)
    id_visitante = Column(Integer, ForeignKey("visitantes.id"))
    id_pabellon = Column(Integer, ForeignKey("pabellones.id_pabellon"))
    id_personal = Column(Integer, ForeignKey("personal.id_personal"))
    
    fecha_entrada = Column(DateTime, server_default=func.now())
    fecha_salida = Column(DateTime, nullable=True)
    cumple_horario = Column(Boolean, default=True) 
    
    visitante = relationship("Visitante", back_populates="historial_visitas")
    pabellon = relationship("Pabellon", back_populates="registros_visitas")
    oficial = relationship("Personal", back_populates="visitas_registradas")

# ==============================================================================
# 8. ASIGNACIONES Y CONTROL
# ==============================================================================
class Autorizado(Base):
    __tablename__ = "autorizados"
    id_autorizado = Column(Integer, primary_key=True, index=True)
    id_visitante = Column(Integer, ForeignKey("visitantes.id"))
    id_pabellon = Column(Integer, ForeignKey("pabellones.id_pabellon"))
    fecha_de_autorizacion = Column(DateTime, server_default=func.now())
    
    visitante = relationship("Visitante")

class Asignacion(Base):
    __tablename__ = "asignaciones"
    id_asignacion = Column(Integer, primary_key=True, index=True)
    id_personal = Column(Integer, ForeignKey("personal.id_personal"))
    id_pabellon = Column(Integer, ForeignKey("pabellones.id_pabellon"))
    
    personal = relationship("Personal", back_populates="asignaciones")
    pabellon = relationship("Pabellon", back_populates="asignaciones")