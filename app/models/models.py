from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Date, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base_class import Base

# 1. Personal (La entidad física de los oficiales)
class Personal(Base):
    __tablename__ = "personal"
    id_personal = Column(Integer, primary_key=True, index=True)
    ci = Column(String(20), unique=True, nullable=False)
    nombre = Column(String(100), nullable=False)
    apellidos = Column(String(100), nullable=False)
    sexo = Column(String(10))
    fecha_nacimiento_cargo = Column(String(100)) # Guardamos el cargo/rango aquí
    
    user = relationship("User", back_populates="personal", uselist=False)
    asignaciones = relationship("Asignacion", back_populates="personal")
    visitas_registradas = relationship("RegistroVisita", back_populates="oficial")

# 2. Usuarios (Cuentas de acceso al sistema)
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

# 3. Pabellones
class Pabellon(Base):
    __tablename__ = "pabellones"
    id_pabellon = Column(Integer, primary_key=True, index=True)
    nombre_pb = Column(String(100), nullable=False)
    
    reclusos = relationship("Recluso", back_populates="pabellon")
    asignaciones = relationship("Asignacion", back_populates="pabellon")
    registros_visitas = relationship("RegistroVisita", back_populates="pabellon")

# 4. Reclusos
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
    face_encoding = Column(Text) # Vector biométrico
    
    pabellon = relationship("Pabellon", back_populates="reclusos")
    visitantes_asignados = relationship("Visitante", back_populates="recluso")

# 5. Asignación (Oficiales asignados a pabellones)
class Asignacion(Base):
    __tablename__ = "asignaciones"
    id_asignacion = Column(Integer, primary_key=True, index=True)
    id_personal = Column(Integer, ForeignKey("personal.id_personal"))
    id_pabellon = Column(Integer, ForeignKey("pabellones.id_pabellon"))
    
    personal = relationship("Personal", back_populates="asignaciones")
    pabellon = relationship("Pabellon", back_populates="asignaciones")

# 6. Visitantes (Padrón de visitantes frecuentes)
class Visitante(Base):
    __tablename__ = "visitantes"
    id = Column(Integer, primary_key=True, index=True)
    nombre_completo = Column(String(200))
    ci = Column(String(20), unique=True)
    edad = Column(Integer)
    parentesco = Column(String(50))
    nombre_privado_libertad = Column(String(200))
    id_pabellon = Column(Integer, ForeignKey("pabellones.id_pabellon"))
    id_recluso = Column(Integer, ForeignKey("reclusos.id_recluso"))
    imagen = Column(Text) # Ruta de la foto biométrica
    estado = Column(String(20), default="activo")
    id_personal = Column(Integer, ForeignKey("personal.id_personal")) # Quien lo enroló
    con_ninos = Column(Boolean, default=False)
    
    recluso = relationship("Recluso", back_populates="visitantes_asignados")
    historial_visitas = relationship("RegistroVisita", back_populates="visitante")
    autorizacion = relationship("Autorizado", back_populates="visitante", uselist=False)

# 7. Registro de Visitas (Entradas y Salidas Reales)
class RegistroVisita(Base):
    __tablename__ = "registro_visitas"
    id_registro = Column(Integer, primary_key=True, index=True)
    id_visitante = Column(Integer, ForeignKey("visitantes.id"))
    id_pabellon = Column(Integer, ForeignKey("pabellones.id_pabellon"))
    id_personal = Column(Integer, ForeignKey("personal.id_personal")) # Oficial de guardia
    fecha_entrada = Column(DateTime, server_default=func.now())
    fecha_salida = Column(DateTime, nullable=True) # Se llena al marcar la salida
    
    visitante = relationship("Visitante", back_populates="historial_visitas")
    pabellon = relationship("Pabellon", back_populates="registros_visitas")
    oficial = relationship("Personal", back_populates="visitas_registradas")

# 8. Autorizados (Historial de aprobaciones legales para visitar)
class Autorizado(Base):
    __tablename__ = "autorizados"
    id_autorizado = Column(Integer, primary_key=True, index=True)
    id_visitante = Column(Integer, ForeignKey("visitantes.id"))
    id_pabellon = Column(Integer, ForeignKey("pabellones.id_pabellon"))
    fecha_de_autorizacion = Column(DateTime, server_default=func.now())
    
    visitante = relationship("Visitante", back_populates="autorizacion")