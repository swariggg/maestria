"""
Certificado de aprobación del curso preparatorio.

Lleva un código de verificación derivado de la inscripción y la clave del sistema: cualquiera
puede comprobarlo en /reportes/certificado/verificar/{codigo} sin iniciar sesión.
"""
import hmac
import hashlib
import io
import os
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.entities import Inscripcion, AsignacionCurso
from app.services.progress_service import asignaciones_del_postulante

AZUL = colors.HexColor('#002D72')
VINO = colors.HexColor('#910048')
DORADO = colors.HexColor('#EAAA00')
GRIS = colors.HexColor('#4B5563')
LOGO = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "uide-logo.png")
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]


def logo_flowable(alto: float = 40):
    """Logo UIDE para encabezados de PDF (platypus), respetando su proporción."""
    from reportlab.platypus import Image
    if not os.path.exists(LOGO):
        return None
    w, h = ImageReader(LOGO).getSize()
    img = Image(LOGO, width=w * alto / h, height=alto)
    img.hAlign = 'CENTER'
    return img


def codigo_verificacion(inscripcion: Inscripcion) -> str:
    firma = hmac.new(settings.SECRET_KEY.encode(), f"CERT-{inscripcion.id}-{inscripcion.postulante_id}".encode(), hashlib.sha256)
    c = firma.hexdigest()[:12].upper()
    return f"{c[:4]}-{c[4:8]}-{c[8:]}"


def codigo_curso(asig: AsignacionCurso) -> str:
    firma = hmac.new(settings.SECRET_KEY.encode(), f"CURSO-{asig.id}-{asig.inscripcion.postulante_id}".encode(), hashlib.sha256)
    c = firma.hexdigest()[:12].upper()
    return f"C{c[:3]}-{c[3:7]}-{c[7:]}"


def buscar_por_codigo(db: Session, codigo: str):
    """Certificado final del preparatorio (inscripción) o de un curso (asignación)."""
    codigo = codigo.strip().upper()
    for insc in db.query(Inscripcion).filter(Inscripcion.estado_proceso == "APROBADO").all():
        if hmac.compare_digest(codigo_verificacion(insc), codigo):
            return insc
    return None


def buscar_curso_por_codigo(db: Session, codigo: str):
    codigo = codigo.strip().upper()
    for asig in db.query(AsignacionCurso).filter(AsignacionCurso.certificado_estado.isnot(None)).all():
        if hmac.compare_digest(codigo_curso(asig), codigo):
            return asig
    return None


def _fecha_larga(d) -> str:
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def _fuentes():
    """Times New Roman (o Times) como en los demás reportes. Se importa aquí para evitar un ciclo de imports."""
    from app.services import pdf_estilo
    return pdf_estilo.FUENTE, pdf_estilo.FUENTE_NEGRITA, pdf_estilo.FUENTE_CURSIVA


def _dibujar_certificado(*, titulo_doc: str, titulo: str, nombre: str, cedula: str, lineas: list,
                         firma_nombre: str, firma_cargo: str, emitido, codigo: str) -> io.BytesIO:
    """
    Un solo diseño para todos los certificados (del curso y del preparatorio completo): marco azul y guinda,
    franja de la marca, logo, título, nombre, texto central, firma y código de verificación.
    Cada certificado solo cambia el título y las líneas centrales.
    `lineas` es una lista de (texto, estilo) con estilo "normal", "negrita", "destacado" o "pequeno".
    """
    normal, negrita, cursiva = _fuentes()
    buf = io.BytesIO()
    ancho, alto = landscape(letter)
    c = canvas.Canvas(buf, pagesize=(ancho, alto))
    c.setTitle(titulo_doc)

    # Marco doble y franja con los colores de la marca (guinda, dorado, azul)
    c.setStrokeColor(AZUL); c.setLineWidth(3); c.rect(28, 28, ancho - 56, alto - 56)
    c.setStrokeColor(VINO); c.setLineWidth(1); c.rect(36, 36, ancho - 72, alto - 72)
    x0, x1, yb = 36, ancho - 36, alto - 36
    tercio = (x1 - x0) / 3
    for i, color in enumerate((VINO, DORADO, AZUL)):
        c.setFillColor(color); c.setStrokeColor(color)
        c.rect(x0 + i * tercio, yb - 7, tercio, 7, stroke=0, fill=1)

    y = alto - 66
    if os.path.exists(LOGO):
        img = ImageReader(LOGO)
        w, h = img.getSize()
        alto_logo = 56
        ancho_logo = w * alto_logo / h
        c.drawImage(img, (ancho - ancho_logo) / 2, y - alto_logo, ancho_logo, alto_logo, mask='auto')
        y -= alto_logo + 20
    c.setFillColor(AZUL); c.setFont(negrita, 15)
    c.drawCentredString(ancho / 2, y, "UNIVERSIDAD INTERNACIONAL DEL ECUADOR")
    c.setFillColor(GRIS); c.setFont(normal, 12)
    c.drawCentredString(ancho / 2, y - 16, "Dirección General de Posgrados")

    y -= 56
    c.setFillColor(VINO); c.setFont(negrita, 26)
    c.drawCentredString(ancho / 2, y, titulo)
    c.setStrokeColor(DORADO); c.setLineWidth(2)
    c.line(ancho / 2 - 70, y - 10, ancho / 2 + 70, y - 10)

    y -= 44
    c.setFillColor(GRIS); c.setFont(cursiva, 12)
    c.drawCentredString(ancho / 2, y, "Se certifica que")
    y -= 28
    c.setFillColor(colors.black); c.setFont(negrita, 22)
    c.drawCentredString(ancho / 2, y, nombre)
    y -= 18
    c.setFillColor(GRIS); c.setFont(normal, 12)
    c.drawCentredString(ancho / 2, y, f"con cédula de identidad N.º {cedula},")

    y -= 42
    for texto, estilo in lineas:
        if estilo == "destacado":
            c.setFillColor(AZUL); c.setFont(negrita, 17); paso = 30
        elif estilo == "negrita":
            c.setFillColor(colors.black); c.setFont(negrita, 12); paso = 24
        elif estilo == "pequeno":
            c.setFillColor(GRIS); c.setFont(normal, 12); paso = 22
        else:
            c.setFillColor(colors.black); c.setFont(normal, 12); paso = 24
        c.drawCentredString(ancho / 2, y, texto)
        y -= paso

    # Firma
    fy = 112
    c.setStrokeColor(colors.black); c.setLineWidth(0.8)
    c.line(ancho / 2 - 120, fy, ancho / 2 + 120, fy)
    c.setFillColor(colors.black); c.setFont(negrita, 12)
    c.drawCentredString(ancho / 2, fy - 15, firma_nombre)
    c.setFont(normal, 12); c.setFillColor(GRIS)
    c.drawCentredString(ancho / 2, fy - 29, firma_cargo)

    # Pie con fecha y código de verificación
    c.setFillColor(GRIS); c.setFont(normal, 12)
    c.drawString(52, 50, f"Emitido el {_fecha_larga(emitido)}")
    c.drawRightString(ancho - 52, 50, f"Código de verificación: {codigo}")
    c.showPage()
    c.save()
    buf.seek(0)
    return buf


def generar_certificado(db: Session, inscripcion: Inscripcion) -> io.BytesIO:
    """Certificado de aprobación del curso preparatorio completo."""
    conv = inscripcion.convocatoria
    periodo = ""
    if conv.fecha_inicio_preparatorio and conv.fecha_fin_preparatorio:
        periodo = f", del {_fecha_larga(conv.fecha_inicio_preparatorio)} al {_fecha_larga(conv.fecha_fin_preparatorio)}"
    lineas = [
        ("aprobó el curso preparatorio de admisión a la", "normal"),
        (conv.programa.nombre, "destacado"),
        (f"Convocatoria {conv.codigo}{periodo}.", "pequeno"),
    ]
    notas = [f"{a.curso.codigo}: {float(a.nota_final):g}" for a in asignaciones_del_postulante(db, inscripcion) if a.nota_final is not None]
    if notas:
        lineas.append(("Calificaciones: " + " · ".join(notas), "pequeno"))
    return _dibujar_certificado(
        titulo_doc=f"Certificado - {inscripcion.postulante.nombre_completo}",
        titulo="CERTIFICADO DE APROBACIÓN",
        nombre=inscripcion.postulante.nombre_completo, cedula=inscripcion.postulante.cedula,
        lineas=lineas,
        firma_nombre="Coordinación del programa", firma_cargo="Dirección General de Posgrados - UIDE",
        emitido=datetime.now(), codigo=codigo_verificacion(inscripcion),
    )


def generar_certificado_curso(db: Session, asig: AsignacionCurso) -> io.BytesIO:
    """Certificado de aprobación de un curso preparatorio, con el mismo diseño que el del preparatorio completo."""
    inscripcion = asig.inscripcion
    curso = asig.curso
    lineas = [
        ("aprobó el curso", "normal"),
        (curso.nombre, "destacado"),
        (f"del preparatorio de la {inscripcion.convocatoria.programa.nombre}", "pequeno"),
    ]
    if asig.nota_final is not None:
        lineas.append((f"con una calificación de {float(asig.nota_final):g} sobre 100.", "pequeno"))
    return _dibujar_certificado(
        titulo_doc=f"Certificado {curso.nombre} - {inscripcion.postulante.nombre_completo}",
        titulo="CERTIFICADO DE CURSO PREPARATORIO",
        nombre=inscripcion.postulante.nombre_completo, cedula=inscripcion.postulante.cedula,
        lineas=lineas,
        firma_nombre=curso.tutor.nombre_completo if curso.tutor else "Tutor(a) del curso",
        firma_cargo="Tutor(a) del curso - UIDE",
        emitido=asig.certificado_emitido_en or datetime.now(), codigo=codigo_curso(asig),
    )
