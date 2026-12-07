import io
from datetime import datetime, date
from html import escape
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
from app.services.pdf_estilo import (
    estilos, encabezado, pie_de_pagina, humano, AZUL, BORDE, FONDO_AZUL, FONDO_DORADO, FONDO_GUINDA, FONDO_FILA, GUINDA,
)
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

from sqlalchemy.orm import Session
from app.models.entities import (
    Inscripcion, Usuario, Programa, Convocatoria, CursoPreparatorio,
    ActividadCurso, AsignacionCurso, EntregaEvidencia, EvaluacionEvidencia,
    SeguimientoPostulante
)
from app.services.tutoria import nombres_tutores
from app.services.progress_service import calcular_avance, asignaciones_del_postulante

def generate_individual_pdf_report(db: Session, inscripcion_id: int) -> io.BytesIO:
    """Informe individual del postulante: logo UIDE, colores de la marca y Times New Roman 12."""
    inscripcion = db.query(Inscripcion).filter(Inscripcion.id == inscripcion_id).first()
    if not inscripcion:
        raise ValueError("Inscripción no encontrada.")

    postulante = inscripcion.postulante
    convocatoria = inscripcion.convocatoria
    programa = convocatoria.programa

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=50, leftMargin=50, topMargin=42, bottomMargin=54,
        title=f"Informe individual - {postulante.nombre_completo}",
        author="UIDE - Dirección General de Posgrados",
    )
    ancho_util = letter[0] - 100  # 512 pt
    est = estilos()
    story = []
    encabezado(story, est, "INFORME INDIVIDUAL DEL POSTULANTE")

    tutor_nombre = nombres_tutores(db, inscripcion, "No asignado")
    avance = calcular_avance(db, inscripcion)
    perfil = postulante.perfil
    P = lambda t, e="celda": Paragraph(escape(str(t)) if t not in (None, "") else "-", est[e])

    def tabla(filas, anchos, cabecera=True):
        t = Table(filas, colWidths=anchos, repeatRows=1 if cabecera else 0)
        estilo = [
            ('GRID', (0, 0), (-1, -1), 0.5, BORDE),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 5),
            ('RIGHTPADDING', (0, 0), (-1, -1), 5),
        ]
        if cabecera:
            estilo += [('BACKGROUND', (0, 0), (-1, 0), AZUL),
                       ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, FONDO_FILA])]
        t.setStyle(TableStyle(estilo))
        return t

    def ficha(pares, fondo):
        """Tabla de dos columnas (dato: valor)."""
        filas = [[P(etq, "etiqueta"), P(valor)] for etq, valor in pares]
        t = Table(filas, colWidths=[150, ancho_util - 150])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), fondo),
            ('GRID', (0, 0), (-1, -1), 0.5, BORDE),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('TOPPADDING', (0, 0), (-1, -1), 4), ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 6), ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ]))
        return t

    # Datos personales y del programa
    story.append(Paragraph("Datos personales y del programa", est["seccion"]))
    story.append(ficha([
        ("Postulante", postulante.nombre_completo),
        ("Cédula", postulante.cedula),
        ("Correo", postulante.email),
        ("Teléfono", postulante.telefono),
        ("Fecha de nacimiento", perfil.fecha_nacimiento.strftime("%d/%m/%Y") if perfil and perfil.fecha_nacimiento else None),
        ("Ciudad", perfil.ciudad if perfil else None),
        ("Título", perfil.titulo_tercer_nivel if perfil else None),
        ("Universidad", perfil.universidad_origen if perfil else None),
        ("Programa", f"{programa.codigo} - {programa.nombre}"),
        ("Convocatoria", convocatoria.nombre),
        ("Tutor(es)", tutor_nombre),
        ("Fecha de inscripción", inscripcion.fecha_inscripcion.strftime("%d/%m/%Y")),
    ], FONDO_AZUL))

    # Estado y cumplimiento
    story.append(Paragraph("Estado y cumplimiento", est["seccion"]))
    riesgo = {"ALTO": "Alto (rojo)", "MEDIO": "Medio (amarillo)", "BAJO": "Al día (verde)"}.get(inscripcion.nivel_riesgo, inscripcion.nivel_riesgo)
    story.append(ficha([
        ("Estado del proceso", humano(inscripcion.estado_proceso)),
        ("Nivel de riesgo", riesgo),
        ("Cumplimiento", f"{avance['porcentaje']}% ({avance['actividades_aprobadas']} de {avance['total_actividades']} actividades aprobadas)"),
        ("Avance de la maestría", f"{avance['porcentaje_maestria']}% ({avance['certificados_aprobados']} de {avance['total_cursos']} certificados verificados)"),
    ], FONDO_DORADO))

    # 1. Cursos
    story.append(Paragraph("1. Cursos preparatorios", est["seccion"]))
    filas = [[P(h, "cabecera") for h in ("Curso", "Tutor", "Avance", "Nota /100", "Resultado", "Certificado")]]
    for c in avance["cursos"]:
        nota = f"{c['nota_final']:g}" if c["nota_final"] is not None else "-"
        filas.append([P(f"{c['codigo']} - {c['nombre']}"), P(c["tutor_nombre"] or "Sin tutor"), P(f"{c['porcentaje']}%"),
                      P(f"{nota} (mín. {c['nota_minima']:g})"), P(humano(c["estado_aprobacion"] or "EN_CURSO")),
                      P(humano(c["certificado_estado"]))])
    story.append(tabla(filas, [140, 100, 52, 70, 75, 75]))

    # 2. Actividades y evidencias
    story.append(Paragraph("2. Actividades, evidencias y calificaciones", est["seccion"]))
    filas = [[P(h, "cabecera") for h in ("Actividad", "Pts", "Estado", "Evidencia entregada", "Nota", "Observación del tutor")]]
    observaciones = []
    for asig_curso in asignaciones_del_postulante(db, inscripcion):
        actividades = db.query(ActividadCurso).filter(
            ActividadCurso.curso_id == asig_curso.curso_id,
            ActividadCurso.estado == 'ACTIVO'
        ).order_by(ActividadCurso.fecha_limite).all()
        for act in actividades:
            entrega = db.query(EntregaEvidencia).filter(
                EntregaEvidencia.asignacion_curso_id == asig_curso.id,
                EntregaEvidencia.actividad_id == act.id
            ).first()
            ultima = entrega.versiones[-1] if entrega and entrega.versiones else None
            ev = ultima.evaluacion if ultima else None
            evidencia = (f"{ultima.nombre_archivo_original} (v{ultima.numero_version}, {ultima.fecha_entrega.strftime('%d/%m/%Y %H:%M')}"
                         + (", tardía" if ultima.es_tardia else "") + ")") if ultima else "Sin entrega"
            if ev and ev.observaciones:
                observaciones.append(f"{act.titulo}: {ev.observaciones}")
            filas.append([
                P(f"{asig_curso.curso.codigo}: {act.titulo}"),
                P(f"{float(act.ponderacion):g}"),
                P(humano(entrega.estado_entrega if entrega else "PENDIENTE")),
                P(evidencia),
                P(f"{float(ev.puntaje_obtenido):g}" if ev else "S/N"),
                P((ev.observaciones or humano(ev.resultado)) if ev else "-"),
            ])
    if len(filas) > 1:
        story.append(tabla(filas, [140, 34, 78, 120, 40, 100]))
    else:
        story.append(Paragraph("No hay actividades registradas en sus cursos.", est["cursiva"]))

    # 3. Seguimientos: una ficha por contacto, para que se lea bien en tamaño 12
    story.append(Paragraph("3. Seguimientos del tutor", est["seccion"]))
    seguimientos = db.query(SeguimientoPostulante).filter(
        SeguimientoPostulante.inscripcion_id == inscripcion.id
    ).order_by(SeguimientoPostulante.fecha_contacto.asc(), SeguimientoPostulante.id.asc()).all()
    if seguimientos:
        from app.services.history_service import TIPO_CONTACTO
        for n, s_ in enumerate(seguimientos, 1):
            numero = s_.numero_seguimiento or n
            compromisos = "; ".join(f"{c.descripcion} ({c.fecha_compromiso:%d/%m/%Y}{', cumplido' if c.cumplido else ''})" for c in s_.compromisos)
            proxima = (s_.proxima_accion or "") + (f" ({s_.fecha_proxima_accion:%d/%m/%Y})" if s_.fecha_proxima_accion else "")
            titulo = Paragraph(f"Seguimiento N.º {numero} · {s_.fecha_contacto.strftime('%d/%m/%Y %H:%M')}", est["etiqueta"])
            filas = [[titulo, ""]] + [[P(etq, "etiqueta"), P(valor)] for etq, valor in [
                ("Responsable", s_.tutor.nombre_completo),
                ("Medio", TIPO_CONTACTO.get(s_.tipo_contacto, s_.tipo_contacto) + (f" ({s_.dato_contacto})" if s_.dato_contacto else "")),
                ("Resultado", s_.resultado),
                ("Respuesta del postulante", s_.respuesta_postulante or ("Respondió" if s_.hubo_respuesta else "Sin respuesta")),
                ("Compromisos", compromisos or None),
                ("Próxima acción", proxima or None),
                ("Estado del caso", humano(s_.estado_caso)),
            ]]
            t = Table(filas, colWidths=[150, ancho_util - 150])
            t.setStyle(TableStyle([
                ('SPAN', (0, 0), (-1, 0)),
                ('BACKGROUND', (0, 0), (-1, 0), FONDO_GUINDA),
                ('LINEBELOW', (0, 0), (-1, 0), 1, GUINDA),
                ('BOX', (0, 0), (-1, -1), 0.5, BORDE),
                ('LINEBELOW', (0, 1), (-1, -2), 0.3, BORDE),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                ('LEFTPADDING', (0, 0), (-1, -1), 6), ('RIGHTPADDING', (0, 0), (-1, -1), 6),
            ]))
            story.append(KeepTogether([t, Spacer(1, 8)]))
            if s_.observaciones:
                observaciones.append(f"Seguimiento N.º {numero}: {s_.observaciones}")
            if s_.recomendaciones:
                observaciones.append(f"Recomendación (seguimiento N.º {numero}): {s_.recomendaciones}")
    else:
        story.append(Paragraph("No se registran contactos de seguimiento a la fecha.", est["cursiva"]))

    # 4. Observaciones
    story.append(Paragraph("4. Observaciones y recomendaciones", est["seccion"]))
    if inscripcion.nivel_riesgo != "BAJO" and inscripcion.motivo_riesgo:
        observaciones.insert(0, f"Riesgo: {inscripcion.motivo_riesgo}")
    if observaciones:
        for o in observaciones:
            story.append(Paragraph(escape(o), est["cuerpo"], bulletText="•"))
            story.append(Spacer(1, 3))
    else:
        story.append(Paragraph("Sin observaciones registradas.", est["cursiva"]))

    pie = pie_de_pagina("Informe individual del postulante")
    doc.build(story, onFirstPage=pie, onLaterPages=pie)
    buffer.seek(0)
    return buffer

COLUMNAS_MATRIZ = [
    "Postulante", "Cédula", "Programa", "Convocatoria", "Fecha Inscripción",
    "% Avance", "Actividades Pendientes", "Días Pendientes", "Tutor Asignado",
    "# Seguimientos", "Estado", "Nivel de Riesgo"
]


def inscripciones_matriz(db: Session, programa_id: int = None, convocatoria_id: int = None, programa_ids: list = None,
                         inscripcion_ids: list = None):
    """
    Inscripciones de la matriz según los filtros y el alcance: programa_ids para el coordinador,
    inscripcion_ids para el tutor (solo sus postulantes).
    """
    query = db.query(Inscripcion)
    if inscripcion_ids is not None:
        query = query.filter(Inscripcion.id.in_(inscripcion_ids))
    if convocatoria_id:
        query = query.filter(Inscripcion.convocatoria_id == convocatoria_id)
    elif programa_id:
        query = query.filter(Inscripcion.convocatoria_id.in_(
            db.query(Convocatoria.id).filter(Convocatoria.programa_id == programa_id)
        ))
    if programa_ids is not None:
        query = query.filter(Inscripcion.convocatoria_id.in_(
            db.query(Convocatoria.id).filter(Convocatoria.programa_id.in_(programa_ids))
        ))
    return query.order_by(Inscripcion.convocatoria_id, Inscripcion.id).all()


def dias_pendientes(inscripcion: Inscripcion) -> int:
    """Días que faltan para el fin del preparatorio (0 si ya terminó)."""
    fin = inscripcion.convocatoria.fecha_fin_preparatorio
    return max(0, (fin - date.today()).days) if fin else 0


def filas_matriz(db: Session, inscripciones) -> list:
    """Mismas columnas para la matriz en Excel y en PDF."""
    filas = []
    for insc in inscripciones:
        post = insc.postulante
        conv = insc.convocatoria
        avance = calcular_avance(db, insc)
        filas.append([
            post.nombre_completo,
            post.cedula,
            conv.programa.codigo,
            conv.codigo,
            insc.fecha_inscripcion.strftime("%Y-%m-%d"),
            f"{avance['porcentaje']}%",
            avance["actividades_pendientes"],
            dias_pendientes(insc),
            nombres_tutores(db, insc, "Sin tutor"),
            db.query(SeguimientoPostulante).filter(SeguimientoPostulante.inscripcion_id == insc.id).count(),
            insc.estado_proceso,
            insc.nivel_riesgo,
        ])
    return filas


def generate_consolidated_excel_report(db: Session, programa_id: int = None, convocatoria_id: int = None, programa_ids: list = None,
                                       inscripcion_ids: list = None) -> io.BytesIO:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Matriz de Seguimiento"

    # Estilos UIDE
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="002D72", end_color="002D72", fill_type="solid")
    title_font = Font(name="Calibri", size=14, bold=True, color="002D72")
    subtitle_font = Font(name="Calibri", size=10, italic=True, color="4B5563")
    border_thin = Border(
        left=Side(style='thin', color='CBD5E1'),
        right=Side(style='thin', color='CBD5E1'),
        top=Side(style='thin', color='CBD5E1'),
        bottom=Side(style='thin', color='CBD5E1')
    )

    headers = COLUMNAS_MATRIZ
    ultima = openpyxl.utils.get_column_letter(len(headers))

    # Título
    ws.merge_cells(f"A1:{ultima}1")
    ws["A1"] = "UNIVERSIDAD INTERNACIONAL DEL ECUADOR - DIRECCIÓN DE POSGRADOS"
    ws["A1"].font = title_font
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")

    ws.merge_cells(f"A2:{ultima}2")
    ws["A2"] = f"Matriz Consolidada de Seguimiento Académico - Cursos Preparatorios (Generado: {datetime.now().strftime('%Y-%m-%d %H:%M')})"
    ws["A2"].font = subtitle_font
    ws["A2"].alignment = Alignment(horizontal="center", vertical="center")

    for col_idx, h in enumerate(headers, 1):
        cell = ws.cell(row=4, column=col_idx, value=h)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border_thin

    inscripciones = inscripciones_matriz(db, programa_id, convocatoria_id, programa_ids, inscripcion_ids)
    col_riesgo = headers.index("Nivel de Riesgo") + 1

    row_num = 5
    for fila in filas_matriz(db, inscripciones):
        for col_idx, val in enumerate(fila, 1):
            cell = ws.cell(row=row_num, column=col_idx, value=val)
            cell.border = border_thin
            if col_idx > 1:
                cell.alignment = Alignment(horizontal="center")
            # Pintar riesgo
            if col_idx == col_riesgo:
                if val == "ALTO":
                    cell.fill = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")
                    cell.font = Font(color="991B1B", bold=True)
                elif val == "MEDIO":
                    cell.fill = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
                    cell.font = Font(color="92400E", bold=True)
                else:
                    cell.fill = PatternFill(start_color="D1FAE5", end_color="D1FAE5", fill_type="solid")
                    cell.font = Font(color="065F46", bold=True)
        row_num += 1

    # Autoajuste de columnas
    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = openpyxl.utils.get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer
