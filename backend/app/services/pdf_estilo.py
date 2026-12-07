"""
Estilo común de los reportes en PDF: logo UIDE, colores de la marca y Times New Roman 12.

- Si el equipo tiene la fuente Times New Roman (Windows la trae en C:\\Windows\\Fonts), se usa esa.
- Si no la encuentra (por ejemplo en un servidor Linux), usa Times, la versión estándar de los PDF,
  que tiene las mismas medidas y se ve igual.
"""
import os
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, Spacer, HRFlowable
from app.services.certificado import logo_flowable

# Colores de la marca UIDE
GUINDA = colors.HexColor('#910048')
AZUL = colors.HexColor('#002D72')
DORADO = colors.HexColor('#EAAA00')
TEXTO = colors.HexColor('#1F2937')
GRIS = colors.HexColor('#4B5563')
BORDE = colors.HexColor('#CBD5E1')
FONDO_GUINDA = colors.HexColor('#F7E6EE')
FONDO_DORADO = colors.HexColor('#FDF5DC')
FONDO_AZUL = colors.HexColor('#E6ECF5')
FONDO_FILA = colors.HexColor('#F6F7FA')

TAMANO = 12  # Times New Roman 12 para todo el texto del informe

_CARPETAS_FUENTES = [
    r"C:\Windows\Fonts",
    "/usr/share/fonts/truetype/msttcorefonts",
    "/usr/share/fonts/truetype/ms-fonts",
    "/Library/Fonts",
    "/System/Library/Fonts/Supplemental",
]
_ARCHIVOS = {
    "normal": ["times.ttf", "Times New Roman.ttf", "Times_New_Roman.ttf"],
    "negrita": ["timesbd.ttf", "Times New Roman Bold.ttf", "Times_New_Roman_Bold.ttf"],
    "cursiva": ["timesi.ttf", "Times New Roman Italic.ttf", "Times_New_Roman_Italic.ttf"],
    "negrita_cursiva": ["timesbi.ttf", "Times New Roman Bold Italic.ttf", "Times_New_Roman_Bold_Italic.ttf"],
}


def _buscar(nombres):
    for carpeta in _CARPETAS_FUENTES:
        for n in nombres:
            ruta = os.path.join(carpeta, n)
            if os.path.exists(ruta):
                return ruta
    return None


def _registrar_fuentes():
    rutas = {k: _buscar(v) for k, v in _ARCHIVOS.items()}
    if all(rutas.values()):
        try:
            pdfmetrics.registerFont(TTFont("TNR", rutas["normal"]))
            pdfmetrics.registerFont(TTFont("TNR-Bold", rutas["negrita"]))
            pdfmetrics.registerFont(TTFont("TNR-Italic", rutas["cursiva"]))
            pdfmetrics.registerFont(TTFont("TNR-BoldItalic", rutas["negrita_cursiva"]))
            pdfmetrics.registerFontFamily("TNR", normal="TNR", bold="TNR-Bold", italic="TNR-Italic", boldItalic="TNR-BoldItalic")
            return "TNR", "TNR-Bold", "TNR-Italic"
        except Exception:
            pass
    return "Times-Roman", "Times-Bold", "Times-Italic"


FUENTE, FUENTE_NEGRITA, FUENTE_CURSIVA = _registrar_fuentes()


def estilos(tamano_tabla: float = TAMANO) -> dict:
    """Estilos de párrafo. tamano_tabla permite achicar solo las tablas muy anchas."""
    interlineado = TAMANO * 1.25
    interlineado_tabla = tamano_tabla * 1.2
    return {
        "institucion": ParagraphStyle('Inst', fontName=FUENTE_NEGRITA, fontSize=14, leading=18, textColor=AZUL, alignment=TA_CENTER),
        "dependencia": ParagraphStyle('Dep', fontName=FUENTE, fontSize=TAMANO, leading=interlineado, textColor=GRIS, alignment=TA_CENTER),
        "titulo": ParagraphStyle('Tit', fontName=FUENTE_NEGRITA, fontSize=14, leading=18, textColor=GUINDA, alignment=TA_CENTER, spaceBefore=4),
        "filtro": ParagraphStyle('Fil', fontName=FUENTE_CURSIVA, fontSize=TAMANO, leading=interlineado, textColor=GRIS, alignment=TA_CENTER),
        "seccion": ParagraphStyle('Sec', fontName=FUENTE_NEGRITA, fontSize=13, leading=16, textColor=GUINDA, spaceBefore=14, spaceAfter=6),
        "cuerpo": ParagraphStyle('Cue', fontName=FUENTE, bulletFontName=FUENTE, fontSize=TAMANO, leading=interlineado, textColor=TEXTO, alignment=TA_LEFT),
        "cursiva": ParagraphStyle('Cur', fontName=FUENTE_CURSIVA, fontSize=TAMANO, leading=interlineado, textColor=GRIS),
        "celda": ParagraphStyle('Cel', fontName=FUENTE, fontSize=tamano_tabla, leading=interlineado_tabla, textColor=TEXTO),
        "etiqueta": ParagraphStyle('Eti', fontName=FUENTE_NEGRITA, fontSize=tamano_tabla, leading=interlineado_tabla, textColor=AZUL),
        "cabecera": ParagraphStyle('Cab', fontName=FUENTE_NEGRITA, fontSize=tamano_tabla, leading=interlineado_tabla, textColor=colors.white),
    }


def encabezado(story: list, est: dict, titulo: str, filtro: str = None):
    """Logo, nombre de la universidad, título del informe y una línea dorada."""
    logo = logo_flowable(alto=48)
    if logo:
        story.append(logo)
        story.append(Spacer(1, 8))
    story.append(Paragraph("UNIVERSIDAD INTERNACIONAL DEL ECUADOR", est["institucion"]))
    story.append(Paragraph("Dirección General de Posgrados", est["dependencia"]))
    story.append(Paragraph(titulo, est["titulo"]))
    if filtro:
        story.append(Paragraph(filtro, est["filtro"]))
    story.append(Spacer(1, 6))
    story.append(HRFlowable(width="100%", thickness=2, color=DORADO, spaceAfter=4))
    story.append(HRFlowable(width="100%", thickness=0.6, color=GUINDA, spaceAfter=12))


def pie_de_pagina(nombre_informe: str):
    """Devuelve la función que dibuja el pie en cada página: línea guinda, informe, fecha y número de página."""
    generado = datetime.now().strftime('%d/%m/%Y %H:%M')

    def dibujar(canvas, doc):
        canvas.saveState()
        ancho = doc.pagesize[0]
        y = doc.bottomMargin - 16
        canvas.setStrokeColor(GUINDA)
        canvas.setLineWidth(0.8)
        canvas.line(doc.leftMargin, y + 10, ancho - doc.rightMargin, y + 10)
        canvas.setFont(FUENTE, 10)
        canvas.setFillColor(GRIS)
        canvas.drawString(doc.leftMargin, y, f"UIDE · {nombre_informe} · Generado el {generado}")
        canvas.drawRightString(ancho - doc.rightMargin, y, f"Página {doc.page}")
        canvas.restoreState()

    return dibujar


_CON_TILDE = {
    "REQUIERE_CORRECCION": "Requiere corrección",
    "EN_REVISION": "En revisión",
    "DOCUMENTACION_PENDIENTE": "Documentación pendiente",
    "SIN RESPUESTA": "Sin respuesta",
}


def humano(valor) -> str:
    """Pasa un estado guardado en la base a texto normal: EN_PROCESO -> En proceso."""
    if valor is None or valor == "":
        return "-"
    texto = str(valor)
    if texto in _CON_TILDE:
        return _CON_TILDE[texto]
    if texto.isupper() and " " not in texto:
        texto = texto.replace("_", " ").capitalize()
    return texto
