from fastapi import APIRouter, Depends, HTTPException, UploadFile,  File, status, Query
from sqlalchemy.orm import Session
import json
from datetime import datetime, timedelta
import pandas as pd
import io
from fastapi.responses import StreamingResponse

from app.db.session import get_db
from app.models.models import Visitante, RegistroVisita
from app.services.face_engine import FaceEngine


router = APIRouter()

# --- 1. VERIFICAR ENTRADA (CON VALIDACIÓN DE DUPLICADOS) ---
@router.post("/verify")
async def verify_access(file: UploadFile = File(...), db: Session = Depends(get_db)):
    image_bytes = await file.read()
    visitantes_db = db.query(Visitante).filter(Visitante.estado == "activo").all()
    
    if not visitantes_db:
        return {"status": "unknown", "message": "No hay visitantes registrados."}

    known_people = []
    for v in visitantes_db:
        try:
            known_people.append({"id": v.id, "encoding": json.loads(v.imagen), "obj": v})
        except: continue

    match, error = FaceEngine.match_face_in_db(image_bytes, known_people, tolerance=0.5)

    if not match:
        return {"status": "unknown", "message": "Sujeto no identificado."}

    v = match["obj"]

    # --- VALIDACIÓN CRÍTICA: ¿Ya está adentro? ---
    ya_dentro = db.query(RegistroVisita).filter(
        RegistroVisita.id_visitante == v.id,
        RegistroVisita.fecha_salida == None
    ).first()

    if ya_dentro:
        return {
            "status": "error", 
            "message": f"DENEGADO: {v.nombre_completo} ya tiene un ingreso activo registrado."
        }

    try:
        nuevo_registro = RegistroVisita(
            id_visitante=v.id,
            id_personal=v.id_personal or 1,
            fecha_entrada=datetime.now()
        )
        db.add(nuevo_registro)
        db.commit()
        db.refresh(nuevo_registro)

        return {
            "status": "success",
            "id_registro": nuevo_registro.id_registro,
            "nombre": v.nombre_completo,
            "visitando_a": v.nombre_privado_libertad,
            "pabellon": v.id_pabellon,
            "con_ninos": v.con_ninos,
            "parentesco": v.parentesco,
            "fecha_entrada": nuevo_registro.fecha_entrada.strftime("%H:%M:%S")
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail="Error al crear registro")

# --- 2. VERIFICAR SALIDA ---
@router.post("/verify-exit")
async def verify_exit(file: UploadFile = File(...), db: Session = Depends(get_db)):
    image_bytes = await file.read()
    visitantes_db = db.query(Visitante).all()
    known_people = [{"id": v.id, "encoding": json.loads(v.imagen), "obj": v} for v in visitantes_db]
    
    match, error = FaceEngine.match_face_in_db(image_bytes, known_people, tolerance=0.5)
    
    if not match:
        return {"status": "unknown", "message": "No se reconoce al sujeto para la salida."}

    v = match["obj"]

    registro_activo = db.query(RegistroVisita).filter(
        RegistroVisita.id_visitante == v.id,
        RegistroVisita.fecha_salida == None
    ).order_by(RegistroVisita.fecha_entrada.desc()).first()

    if not registro_activo:
        return {
            "status": "error", 
            "message": f"DENEGADO: No hay ingreso previo activo para {v.nombre_completo}."
        }

    try:
        registro_activo.fecha_salida = datetime.now()
        db.commit()
        return {
            "status": "success",
            "nombre": v.nombre_completo,
            "mensaje": "SALIDA REGISTRADA",
            "hora_salida": registro_activo.fecha_salida.strftime("%H:%M")
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

# --- 3. REPORTES Y ESTADÍSTICAS ---
@router.get("/reporte-general")
def obtener_reporte(db: Session = Depends(get_db)):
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
    hoy = datetime.now().date()
    total_hoy = db.query(RegistroVisita).filter(RegistroVisita.fecha_entrada >= hoy).count()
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
    
# --- REPORTE DETALLADO CON FILTROS ---
@router.get("/reporte-detallado")
def obtener_reporte_filtrado(
    rango: str = Query("todos", enum=["hoy", "semana", "mes", "todos"]),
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
    
    resultado = []
    for r in registros:
        v = db.query(Visitante).filter(Visitante.id == r.id_visitante).first()
        if v:
            resultado.append({
                "id": r.id_registro,
                "visitante": v.nombre_completo,
                "ci": v.ci,
                "recluso": v.nombre_privado_libertad,
                "pabellon": v.id_pabellon,
                "con_ninos": "SÍ" if v.con_ninos else "NO",
                "entrada": r.fecha_entrada.strftime("%d/%m/%Y %H:%M"),
                "salida": r.fecha_salida.strftime("%H:%M") if r.fecha_salida else "EN RECINTO",
                "duracion": str(r.fecha_salida - r.fecha_entrada).split('.')[0] if r.fecha_salida else "---"
            })
    return resultado

# --- EXPORTAR A EXCEL ---
@router.get("/exportar-excel")
def exportar_excel(db: Session = Depends(get_db)):
    data = obtener_reporte_filtrado(rango="todos", db=db)
    if not data:
        raise HTTPException(status_code=404, detail="No hay datos para exportar")
    
    df = pd.DataFrame(data)
    # Renombrar columnas para el Excel
    df.columns = ["ID", "VISITANTE", "CI", "INTERNO", "PABELLÓN", "MENORES", "INGRESO", "SALIDA", "DURACIÓN"]
    
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Bitácora_Biométrica')
    
    output.seek(0)
    headers = {'Content-Disposition': 'attachment; filename="REPORTE_BIO_PRISON.xlsx"'}
    return StreamingResponse(output, headers=headers, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')