"""
Matriz consolidada en PDF e informe de trazabilidad (PDF y Excel).

La matriz usa las mismas filas que el Excel (filas_matriz), así las cifras coinciden.
La trazabilidad lista cada seguimiento del tutor con su número, responsable, acción,
resultado, respuesta del postulante, compromisos, próxima acción y estado final.
"""
import io
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from html import escape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from app.services.pdf_estilo import estilos, encabezado, pie_de_pagina, humano, AZUL, DORADO, BORDE, FONDO_FILA
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from sqlalchemy.orm import Session
from app.models.entities import SeguimientoPostulante
from app.services.history_service import TIPO_CONTACTO
from app.services.report_generator import COLUMNAS_MATRIZ, filas_matriz

COLUMNAS_TRAZABILIDAD = [
    "Postulante", "Cédula", "N.º", "Fecha", "Responsable", "Tipo de contacto", "Motivo",
    "Acción realizada", "Resultado", "Respuesta del postulante", "Compromisos",
    "Próxima acción", "Estado final", "Evidencia asociada"
]

# Hoja horizontal con márgenes de 30 pt: 732 pt de ancho útil
MARGEN = 30


def _tabla(filas, cabeceras, anchos, est, resaltar_col=None, humanizar_cols=()):
    datos = [[Paragraph(escape(h), est["cabecera"]) for h in cabeceras]]
    for f in filas:
        datos.append([
            Paragraph(escape(humano(v) if i in humanizar_cols else (str(v) if v is not None else "")), est["celda"])
            for i, v in enumerate(f)
        ])
    tabla = Table(datos, colWidths=anchos, repeatRows=1)
    estilo = [
        ('BACKGROUND', (0, 0), (-1, 0), AZUL),
        ('LINEBELOW', (0, 0), (-1, 0), 1.5, DORADO),
        ('GRID', (0, 0), (-1, -1), 0.4, BORDE),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, FONDO_FILA]),
    ]
    if resaltar_col is not None:
        for i, f in enumerate(filas, 1):
            color = {"ALTO": '#FEE2E2', "MEDIO": '#FEF3C7'}.get(f[resaltar_col], '#D1FAE5')
            estilo.append(('BACKGROUND', (resaltar_col, i), (resaltar_col, i), colors.HexColor(color)))
    tabla.setStyle(TableStyle(estilo))
    return tabla


def _pdf(story_builder, nombre_informe: str) -> io.BytesIO:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter), rightMargin=MARGEN, leftMargin=MARGEN,
                            topMargin=32, bottomMargin=48, title=nombre_informe, author="UIDE - Dirección General de Posgrados")
    pie = pie_de_pagina(nombre_informe)
    doc.build(story_builder(), onFirstPage=pie, onLaterPages=pie)
    buffer.seek(0)
    return buffer


# ---------- Matriz consolidada en PDF ----------

def generate_consolidated_pdf(db: Session, inscripciones, filtro: str = None) -> io.BytesIO:
    est = estilos()
    filas = filas_matriz(db, inscripciones)

    def construir():
        story = []
        encabezado(story, est, "MATRIZ CONSOLIDADA DE SEGUIMIENTO - CURSOS PREPARATORIOS", filtro)
        if not filas:
            story.append(Paragraph("No hay postulantes para los filtros seleccionados.", est["cursiva"]))
        else:
            # Mismas columnas que el Excel, con títulos cortos para que quepan en tamaño 12
            cabeceras = ["Postulante", "Cédula", "Programa", "Convocatoria", "Inscripción", "Avance", "Act. pend.",
                         "Días pend.", "Tutor", "Seguim.", "Estado", "Riesgo"]
            anchos = [96, 68, 60, 78, 72, 46, 42, 42, 72, 52, 58, 46]  # 732 pt
            col_estado, col_riesgo = COLUMNAS_MATRIZ.index("Estado"), COLUMNAS_MATRIZ.index("Nivel de Riesgo")
            story.append(_tabla(filas, cabeceras, anchos, est, resaltar_col=col_riesgo, humanizar_cols=(col_estado, col_riesgo)))
            altos = sum(1 for f in filas if f[-1] == "ALTO")
            story.append(Spacer(1, 10))
            story.append(Paragraph(f"<b>Total:</b> {len(filas)} postulantes · <b>Riesgo alto:</b> {altos}", est["cuerpo"]))
        return story

    return _pdf(construir, "Matriz consolidada de seguimiento")


# ---------- Informe de trazabilidad ----------

def filas_trazabilidad(db: Session, inscripciones) -> list:
    filas = []
    for insc in inscripciones:
        seguimientos = db.query(SeguimientoPostulante).filter(
            SeguimientoPostulante.inscripcion_id == insc.id
        ).order_by(SeguimientoPostulante.fecha_contacto.asc(), SeguimientoPostulante.id.asc()).all()
        for n, s in enumerate(seguimientos, 1):
            compromisos = "; ".join(
                f"{c.descripcion} ({c.fecha_compromiso.strftime('%Y-%m-%d')}{', cumplido' if c.cumplido else ''})"
                for c in s.compromisos
            )
            proxima = s.proxima_accion or ""
            if s.fecha_proxima_accion:
                proxima += f" ({s.fecha_proxima_accion.strftime('%Y-%m-%d')})"
            filas.append([
                insc.postulante.nombre_completo,
                insc.postulante.cedula,
                s.numero_seguimiento or n,
                s.fecha_contacto.strftime("%Y-%m-%d %H:%M"),
                s.tutor.nombre_completo,
                TIPO_CONTACTO.get(s.tipo_contacto, s.tipo_contacto) + (f" ({s.dato_contacto})" if s.dato_contacto else ""),
                s.motivo,
                s.accion_realizada,
                s.resultado,
                s.respuesta_postulante or ("Respondió" if s.hubo_respuesta else "SIN RESPUESTA"),
                compromisos or "-",
                proxima or "-",
                s.estado_caso,
                s.evidencia_nombre_original or "-",
            ])
    return filas


def generate_traceability_pdf(db: Session, inscripciones, filtro: str = None) -> io.BytesIO:
    """Un bloque por postulante (nombre y cédula como subtítulo) con la tabla de sus seguimientos."""
    est = estilos()
    cabeceras = ["N.º", "Fecha", "Responsable", "Medio", "Motivo y acción", "Resultado",
                 "Respuesta del postulante", "Compromisos y próxima acción", "Estado final"]
    anchos = [26, 66, 82, 80, 128, 100, 88, 110, 52]  # 732 pt

    def construir():
        story = []
        encabezado(story, est, "INFORME DE TRAZABILIDAD DEL SEGUIMIENTO ACADÉMICO", filtro)
        total = sin_resp = 0
        for insc in inscripciones:
            filas = filas_trazabilidad(db, [insc])
            if not filas:
                continue
            total += len(filas)
            sin_resp += sum(1 for f in filas if f[9] == "SIN RESPUESTA")
            story.append(Paragraph(f"{escape(insc.postulante.nombre_completo)} · CI {escape(insc.postulante.cedula)}", est["seccion"]))
            filas_pdf = []
            for f in filas:
                motivo = f"{f[6]}: {f[7]}" + (f" (Evidencia: {f[13]})" if f[13] and f[13] != "-" else "")
                pendientes = " · ".join(x for x in (f[10], f[11]) if x and x != "-") or "-"
                filas_pdf.append([f[2], f[3], f[4], f[5], motivo, f[8], humano(f[9]), pendientes, f[12]])
            story.append(_tabla(filas_pdf, cabeceras, anchos, est, humanizar_cols=(8,)))
        if total == 0:
            story.append(Paragraph("No se registran seguimientos para los filtros seleccionados.", est["cursiva"]))
        else:
            story.append(Spacer(1, 10))
            story.append(Paragraph(f"<b>Total:</b> {total} seguimientos · <b>Sin respuesta:</b> {sin_resp}", est["cuerpo"]))
        return story

    return _pdf(construir, "Informe de trazabilidad")


def generate_traceability_excel(db: Session, inscripciones, filtro: str = None) -> io.BytesIO:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Trazabilidad"
    ultima = openpyxl.utils.get_column_letter(len(COLUMNAS_TRAZABILIDAD))
    borde = Border(*(Side(style='thin', color='CBD5E1'),) * 4)

    ws.merge_cells(f"A1:{ultima}1")
    ws["A1"] = "UNIVERSIDAD INTERNACIONAL DEL ECUADOR - INFORME DE TRAZABILIDAD DEL SEGUIMIENTO"
    ws["A1"].font = Font(size=14, bold=True, color="002D72")
    ws["A1"].alignment = Alignment(horizontal="center")
    ws.merge_cells(f"A2:{ultima}2")
    ws["A2"] = f"{filtro + ' · ' if filtro else ''}Generado: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    ws["A2"].font = Font(size=10, italic=True, color="4B5563")
    ws["A2"].alignment = Alignment(horizontal="center")

    for col, h in enumerate(COLUMNAS_TRAZABILIDAD, 1):
        c = ws.cell(row=4, column=col, value=h)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill(start_color="002D72", end_color="002D72", fill_type="solid")
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = borde

    for r, fila in enumerate(filas_trazabilidad(db, inscripciones), 5):
        for col, val in enumerate(fila, 1):
            c = ws.cell(row=r, column=col, value=val)
            c.border = borde
            c.alignment = Alignment(vertical="top", wrap_text=True)

    anchos = [28, 13, 6, 16, 22, 16, 26, 34, 30, 28, 30, 24, 13, 22]
    for i, w in enumerate(anchos, 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w
    ws.freeze_panes = "A5"

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer
