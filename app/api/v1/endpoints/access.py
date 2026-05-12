from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, cast, String
import pandas as pd
import io
import json
import numpy as np
import face_recognition
from datetime import datetime, timedelta

# Librerías para PDF
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
except ImportError:
    pass

from app.db.session import get_db
from app.models.models import Visitante, RegistroVisita, Recluso, Pabellon

router = APIRouter()

# ==============================================================================
# FUNCIÓN DE APOYO: VALIDACIÓN DE HORARIO INSTITUCIONAL
# ==============================================================================
def verificar_horario_oficial(fecha_registro: datetime):
    """
    MARTES, JUEVES, SÁBADO, DOMINGO
    Mañana: 08:30 a 12:30 | Tarde: 14:00 a 16:30
    """
    # 0=Lun, 1=Mar, 2=Mie, 3=Jue, 4=Vie, 5=Sab, 6=Dom
    dias_permitidos = [1, 3, 5, 6] 
    dia_semana = fecha_registro.weekday()
    hora_actual = fecha_registro.time()

    if dia_semana not in dias_permitidos:
        return False

    # Definición de rangos
    m_inicio = datetime.strptime("08:30", "%H:%M").time()
    m_fin = datetime.strptime("12:30", "%H:%M").time()
    t_inicio = datetime.strptime("14:00", "%H:%M").time()
    t_fin = datetime.strptime("16:30", "%H:%M").time()

    dentro_mañana = m_inicio <= hora_actual <= m_fin
    dentro_tarde = t_inicio <= hora_actual <= t_fin

    return dentro_mañana or dentro_tarde

# ==============================================================================
# 1. ESTADÍSTICAS Y DASHBOARD
# ==============================================================================
@router.get("/estadisticas")
async def get_estadisticas(db: Session = Depends(get_db)):
    return {
        "total_reclusos": db.query(Recluso).count(),
        "total_visitantes": db.query(Visitante).count(),
        "en_recinto": db.query(RegistroVisita).filter(RegistroVisita.fecha_salida == None).count()
    }

@router.get("/reporte-general")
async def get_reporte_general(db: Session = Depends(get_db)):
    try:
        resumen = db.query(Pabellon.nombre_pb, func.count(Recluso.id_recluso).label("cnt"))\
            .join(Recluso).group_by(Pabellon.nombre_pb).all()
        
        movs = db.query(RegistroVisita).order_by(desc(RegistroVisita.id_registro)).limit(10).all()
        ultimos = []
        for m in movs:
            v = db.query(Visitante).filter(Visitante.id == m.id_visitante).first()
            ultimos.append({
                "id": m.id_registro,
                "visitante": v.nombre_completo if v else "S/N",
                "ci": v.ci if v else "S/N",
                "hora": m.fecha_entrada.strftime("%H:%M") if m.fecha_entrada else "S/N",
                "tipo": "SALIDA" if m.fecha_salida else "INGRESO",
                "cumple_horario": verificar_horario_oficial(m.fecha_entrada) if m.fecha_entrada else False
            })

        return {
            "grafico_pabellones": [{"name": r.nombre_pb, "value": r.cnt} for r in resumen],
            "ultimos_movimientos": ultimos
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ==============================================================================
# 2. LIBRO DE GUARDIA (Auditado con Horarios)
# ==============================================================================
@router.get("/reporte-detallado")
async def get_reporte_detallado(
    rango: str = Query("todos"), 
    busqueda: str = Query(""), 
    fecha_inicio: str = Query(None),
    fecha_fin: str = Query(None),
    db: Session = Depends(get_db)
):
    try:
        query = db.query(RegistroVisita)
        ahora = datetime.now()

        if fecha_inicio and fecha_inicio != "undefined" and fecha_fin and fecha_fin != "undefined":
            try:
                f_i = datetime.strptime(fecha_inicio, "%Y-%m-%d")
                f_f = datetime.strptime(fecha_fin, "%Y-%m-%d") + timedelta(days=1)
                query = query.filter(RegistroVisita.fecha_entrada >= f_i, RegistroVisita.fecha_entrada < f_f)
            except ValueError: pass
        elif rango == "hoy":
            query = query.filter(RegistroVisita.fecha_entrada >= ahora.replace(hour=0, minute=0, second=0))
        elif rango == "semana":
            query = query.filter(RegistroVisita.fecha_entrada >= ahora - timedelta(days=7))
        elif rango == "mes":
            query = query.filter(RegistroVisita.fecha_entrada >= ahora - timedelta(days=30))

        visitas = query.order_by(desc(RegistroVisita.fecha_entrada)).all()
        resultado = []
        termino = busqueda.lower() if busqueda and busqueda != "undefined" else ""

        for m in visitas:
            v = db.query(Visitante).filter(Visitante.id == m.id_visitante).first()
            if not v: continue 

            v_nom = str(v.nombre_completo) if v.nombre_completo else "S/N"
            v_ci = str(v.ci) if v.ci else "S/N"

            if termino and (termino not in v_nom.lower() and termino not in v_ci.lower()):
                continue

            rec = db.query(Recluso).filter(Recluso.id_recluso == v.id_recluso).first() if hasattr(v, 'id_recluso') else None
            pab = db.query(Pabellon).filter(Pabellon.id_pabellon == m.id_pabellon).first() if hasattr(m, 'id_pabellon') else None

            r_nom = f"{rec.nombre} {rec.apellidos}" if rec else "VISITA GENERAL"
            p_nom = pab.nombre_pb if pab else "S/N"

            ent = m.fecha_entrada.strftime("%d/%m/%Y %H:%M") if m.fecha_entrada else "S/N"
            sal = m.fecha_salida.strftime("%H:%M") if m.fecha_salida else "DENTRO"

            # Verificación de auditoría
            cumple = verificar_horario_oficial(m.fecha_entrada) if m.fecha_entrada else False

            resultado.append({
                "id": m.id_registro,
                "visitante": v_nom,
                "ci": v_ci,
                "recluso": r_nom,
                "pabellon": p_nom,
                "entrada": ent,
                "salida": sal,
                "esta_dentro": m.fecha_salida is None,
                "cumple_horario": cumple # <--- Nuevo campo para el Frontend
            })

        return resultado
    except Exception as e:
        print(f"Error CRÍTICO en Reporte: {str(e)}") 
        raise HTTPException(status_code=500, detail="Error interno del servidor")

# ==============================================================================
# 3. EXPORTACIONES
# ==============================================================================
@router.get("/exportar-excel")
async def exportar_excel(rango: str = "todos", busqueda: str = "", fecha_inicio: str = None, fecha_fin: str = None, db: Session = Depends(get_db)):
    data = await get_reporte_detallado(rango, busqueda, fecha_inicio, fecha_fin, db)
    df = pd.DataFrame(data)
    if not df.empty:
        # Renombrar para que el Excel se entienda
        df['cumple_horario'] = df['cumple_horario'].apply(lambda x: 'SI' if x else 'NO (INFRACCION)')
        if 'esta_dentro' in df.columns: df = df.drop(columns=['esta_dentro', 'id'])
    
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='LibroDeGuardia')
    output.seek(0)
    return StreamingResponse(output, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', headers={'Content-Disposition': 'attachment; filename="Libro_Guardia.xlsx"'})

@router.get("/exportar-pdf")
async def exportar_pdf(rango: str = "todos", busqueda: str = "", fecha_inicio: str = None, fecha_fin: str = None, db: Session = Depends(get_db)):
    data = await get_reporte_detallado(rango, busqueda, fecha_inicio, fecha_fin, db)
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(200, 750, "POLICIA BOLIVIANA - REPORTE BIOMETRICO")
    c.setFont("Helvetica", 9)
    y = 700
    for r in data[:35]:
        status = "OK" if r['cumple_horario'] else "ALERTA"
        c.drawString(50, y, f"[{status}] {r['entrada']} | {r['visitante']} (CI: {r['ci']}) -> Pab: {r['pabellon']}")
        y -= 20
    c.save()
    buffer.seek(0)
    return StreamingResponse(buffer, media_type='application/pdf', headers={'Content-Disposition': 'attachment; filename="Reporte.pdf"'})

# ==============================================================================
# 4. MOTOR BIOMÉTRICO (Actualizado con validación de horario en el registro)
# ==============================================================================
@router.post("/verify")
async def verify_entry(file: UploadFile = File(...), db: Session = Depends(get_db)):
    return await biometric_engine(file, db, "entry")

@router.post("/verify-exit")
async def verify_exit(file: UploadFile = File(...), db: Session = Depends(get_db)):
    return await biometric_engine(file, db, "exit")

async def biometric_engine(file, db, mode):
    contents = await file.read()
    img = face_recognition.load_image_file(io.BytesIO(contents))
    encs = face_recognition.face_encodings(img)
    if not encs: return {"status": "error", "message": "Rostro no detectado"}
    
    target = encs[0]
    sujetos = db.query(Visitante).filter(Visitante.estado == "activo").all() if mode == "entry" else [db.query(Visitante).filter(Visitante.id == r.id_visitante).first() for r in db.query(RegistroVisita).filter(RegistroVisita.fecha_salida == None).all()]

    for s in sujetos:
        if s and s.imagen:
            db_enc = np.array(json.loads(s.imagen))
            if face_recognition.compare_faces([db_enc], target, tolerance=0.5)[0]:
                ahora = datetime.now()
                if mode == "entry":
                    if db.query(RegistroVisita).filter(RegistroVisita.id_visitante == s.id, RegistroVisita.fecha_salida == None).first():
                        return {"status": "info", "nombre": s.nombre_completo, "message": "YA EN RECINTO"}
                    
                    # Validar horario para el reporte de auditoría
                    cumple = verificar_horario_oficial(ahora)
                    
                    reg = RegistroVisita(
                        id_visitante=s.id, 
                        id_pabellon=s.id_pabellon, 
                        id_personal=s.id_personal_enrolador, 
                        fecha_entrada=ahora,
                        cumple_horario=cumple # <--- Se guarda el estado real en la BD
                    )
                    db.add(reg); db.commit(); 
                    
                    return {
                        "status": "success", 
                        "nombre": s.nombre_completo, 
                        "horario_legal": cumple,
                        "message": "INGRESO REGISTRADO" if cumple else "INGRESO FUERA DE HORARIO"
                    }
                else:
                    reg = db.query(RegistroVisita).filter(RegistroVisita.id_visitante == s.id, RegistroVisita.fecha_salida == None).first()
                    if reg:
                        reg.fecha_salida = ahora
                        db.commit()
                        return {"status": "success", "nombre": s.nombre_completo, "message": "SALIDA REGISTRADA"}
                    
    return {"status": "error", "message": "NO IDENTIFICADO"}