from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
import json
from datetime import datetime

from app.db.session import get_db
from app.models.models import Visitante, RegistroVisita
from app.services.face_engine import FaceEngine

router = APIRouter()

@router.post("/verify")
async def verify_access(file: UploadFile = File(...), db: Session = Depends(get_db)):
    # 1. Procesar imagen
    image_bytes = await file.read()

    # 2. Obtener visitantes activos
    visitantes_db = db.query(Visitante).filter(Visitante.estado == "activo").all()
    
    if not visitantes_db:
        return {"status": "unknown", "message": "No hay visitantes registrados."}

    # 3. Preparar lista para el motor
    known_people = []
    for v in visitantes_db:
        try:
            known_people.append({
                "id": v.id,
                "encoding": json.loads(v.imagen),
                "obj": v 
            })
        except: continue

    # 4. Comparación Biométrica
    match, error = FaceEngine.match_face_in_db(image_bytes, known_people, tolerance=0.5)

    if not match:
        return {"status": "unknown", "message": "Sujeto no identificado."}

    v = match["obj"]

    # 5. Guardar el registro (Solo con los campos que tiene tu tabla)
    try:
        nuevo_registro = RegistroVisita(
            id_visitante=v.id,
            id_personal=v.id_personal or 1,
            fecha_entrada=datetime.now()
            # No enviamos id_pabellon ni con_ninos aquí porque tu tabla no los tiene
        )
        db.add(nuevo_registro)
        db.commit()
        db.refresh(nuevo_registro)

        # 6. Respuesta completa para el Dashboard y Biométrico
        return {
            "status": "success",
            "id_registro": nuevo_registro.id_registro,
            "nombre": v.nombre_completo,
            "visitando_a": v.nombre_privado_libertad,
            "pabellon": v.id_pabellon,  # Viene del modelo Visitante
            "con_ninos": v.con_ninos,   # Viene del modelo Visitante
            "parentesco": v.parentesco,
            "fecha_entrada": nuevo_registro.fecha_entrada.strftime("%H:%M:%S")
        }
    except Exception as e:
        db.rollback()
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al crear registro")

# NUEVO: Endpoint para marcar la salida
@router.put("/out/{id_registro}")
async def register_exit(id_registro: int, db: Session = Depends(get_db)):
    registro = db.query(RegistroVisita).filter(RegistroVisita.id_registro == id_registro).first()
    if not registro:
        raise HTTPException(status_code=404, detail="Registro no encontrado")
    
    registro.fecha_salida = datetime.now()
    db.commit()
    return {"status": "success", "message": "Salida registrada"}

@router.get("/historial")
def obtener_historial(db: Session = Depends(get_db)):
    # Hacemos una consulta uniendo las tablas necesarias
    registros = db.query(RegistroVisita).all()
    resultado = []
    
    for r in registros:
        # Obtenemos el objeto visitante relacionado
        v = db.query(Visitante).filter(Visitante.id == r.id_visitante).first()
        resultado.append({
            "id_registro": r.id_registro,
            "visitante_nombre": v.nombre_completo if v else "Desconocido",
            "recluso_nombre": v.nombre_privado_libertad if v else "N/A",
            "pabellon_id": v.id_pabellon if v else "N/A",
            "con_ninos": v.con_ninos if v else False,
            "fecha_entrada": r.fecha_entrada.strftime("%Y-%m-%d %H:%M"),
            "fecha_salida": r.fecha_salida.strftime("%Y-%m-%d %H:%M") if r.fecha_salida else None
        })
    return resultado
@router.post("/verify-exit")
async def verify_exit(file: UploadFile = File(...), db: Session = Depends(get_db)):
    # 1. Identificar quién está frente a la cámara
    image_bytes = await file.read()
    visitantes_db = db.query(Visitante).all()
    known_people = [{"id": v.id, "encoding": json.loads(v.imagen), "obj": v} for v in visitantes_db]
    
    match, error = FaceEngine.match_face_in_db(image_bytes, known_people, tolerance=0.5)
    
    if not match:
        return {"status": "unknown", "message": "No se reconoce al visitante para la salida."}

    v = match["obj"]

    # 2. Buscar si tiene una entrada activa (sin fecha_salida)
    registro_activo = db.query(RegistroVisita).filter(
        RegistroVisita.id_visitante == v.id,
        RegistroVisita.fecha_salida == None
    ).order_by(RegistroVisita.fecha_entrada.desc()).first()

    if not registro_activo:
        return {
            "status": "error", 
            "message": f"El visitante {v.nombre_completo} no tiene una entrada activa registrada."
        }

    # 3. Marcar la salida
    try:
        registro_activo.fecha_salida = datetime.now()
        db.commit()
        
        return {
            "status": "success",
            "nombre": v.nombre_completo,
            "mensaje": "SALIDA REGISTRADA EXITOSAMENTE",
            "hora_entrada": registro_activo.fecha_entrada.strftime("%H:%M"),
            "hora_salida": registro_activo.fecha_salida.strftime("%H:%M")
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/reporte-general")
def obtener_reporte(db: Session = Depends(get_db)):
    # Traemos todos los registros cruzando datos con Visitante
    registros = db.query(RegistroVisita).order_by(RegistroVisita.fecha_entrada.desc()).all()
    
    reporte = []
    for r in registros:
        v = db.query(Visitante).filter(Visitante.id == r.id_visitante).first()
        if v:
            reporte.append({
                "id": r.id_registro,
                "visitante": v.nombre_completo,
                "ci": v.ci,
                "recluso": v.nombre_privado_libertad,
                "pabellon": v.id_pabellon,
                "con_ninos": v.con_ninos,
                "entrada": r.fecha_entrada.strftime("%d/%m/%Y %H:%M"),
                "salida": r.fecha_salida.strftime("%H:%M") if r.fecha_salida else "DENTRO",
                "estado": "Finalizado" if r.fecha_salida else "En Curso"
            })
    return reporte

@router.get("/estadisticas")
def obtener_stats(db: Session = Depends(get_db)):
    # Conteos rápidos para los cuadros del Dashboard
    total_hoy = db.query(RegistroVisita).filter(RegistroVisita.fecha_entrada >= datetime.now().date()).count()
    dentro_ahora = db.query(RegistroVisita).filter(RegistroVisita.fecha_salida == None).count()
    con_menores = db.query(RegistroVisita).join(Visitante).filter(
        RegistroVisita.fecha_salida == None, 
        Visitante.con_ninos == True
    ).count()
    
    return {
        "total_hoy": total_hoy,
        "dentro_ahora": dentro_ahora,
        "con_menores": con_menores
    }
    
@router.get("/reporte-detallado")
def obtener_reporte_filtrado(
    rango: str = "todos", # hoy, semana, mes, todos
    db: Session = Depends(get_db)
):
    query = db.query(RegistroVisita)
    hoy = datetime.now()

    if rango == "hoy":
        query = query.filter(RegistroVisita.fecha_entrada >= hoy.date())
    elif rango == "semana":
        inicio_semana = hoy - timedelta(days=hoy.weekday())
        query = query.filter(RegistroVisita.fecha_entrada >= inicio_semana.date())
    elif rango == "mes":
        query = query.filter(RegistroVisita.fecha_entrada >= hoy.replace(day=1).date())

    registros = query.order_by(RegistroVisita.fecha_entrada.desc()).all()
    
    # ... (mismo mapeo de datos que el anterior para 'resultado') ...
    return resultado

@router.get("/exportar-excel")
def exportar_excel(db: Session = Depends(get_db)):
    data = obtener_reporte_filtrado(rango="todos", db=db)
    df = pd.DataFrame(data)
    
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Reporte_Visitas')
    
    output.seek(0)
    headers = {'Content-Disposition': 'attachment; filename="reporte_visitas.xlsx"'}
    return StreamingResponse(output, headers=headers, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')