"""Convierte los documentos Markdown del proyecto a Word con formato APA 7 y logo UIDE.

Uso (desde la carpeta docs): python md2docx.py documento-tecnico.md documento-tecnico.docx img/uide-logo.png
Necesita: pip install python-docx pillow
"""
import re
import sys

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

FUENTE = "Times New Roman"
GUINDA = RGBColor(0x91, 0x00, 0x48)


def leer(md_path):
    texto = open(md_path, encoding="utf-8").read()
    meta = {}
    if texto.startswith("---"):
        _, cab, texto = texto.split("---", 2)
        for linea in cab.strip().splitlines():
            k, v = linea.split(":", 1)
            meta[k.strip()] = v.strip().strip('"')
    return meta, texto.strip().splitlines()


def fuente_run(run, size=12, mono=False):
    nombre = "Courier New" if mono else FUENTE
    run.font.name = nombre
    run.font.size = Pt(size)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(a), nombre)


INLINE = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)")


def texto_inline(par, texto, size=12, bold=False, italic=False):
    for parte in INLINE.split(texto):
        if not parte:
            continue
        b, i, mono = bold, italic, False
        if parte.startswith("**") and parte.endswith("**"):
            parte, b = parte[2:-2], True
        elif parte.startswith("`") and parte.endswith("`"):
            parte, mono = parte[1:-1], True
        elif parte.startswith("*") and parte.endswith("*") and len(parte) > 2:
            parte, i = parte[1:-1], not italic
        run = par.add_run(parte)
        run.bold, run.italic = b, i
        fuente_run(run, size - 1 if mono else size, mono)


def formato(par, sangria=True, doble=True, alineacion=WD_ALIGN_PARAGRAPH.LEFT, antes=0, despues=0, colgante=False):
    pf = par.paragraph_format
    pf.alignment = alineacion
    pf.space_before = Pt(antes)
    pf.space_after = Pt(despues)
    pf.line_spacing_rule = WD_LINE_SPACING.DOUBLE if doble else WD_LINE_SPACING.SINGLE
    if colgante:
        pf.left_indent = Inches(0.5)
        pf.first_line_indent = Inches(-0.5)
    else:
        pf.first_line_indent = Inches(0.5) if sangria else Inches(0)


def campo_pagina(par):
    run = par.add_run()
    fuente_run(run)
    for tipo, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        if tipo:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tipo)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = txt
        run._r.append(el)


def bordes_tabla(tabla):
    """Estilo APA: solo líneas horizontales arriba, bajo el encabezado y al final."""
    tblpr = tabla._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for lado in ("top", "bottom"):
        e = OxmlElement(f"w:{lado}")
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "8"); e.set(qn("w:color"), "000000")
        borders.append(e)
    for lado in ("left", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{lado}")
        e.set(qn("w:val"), "nil")
        borders.append(e)
    tblpr.append(borders)
    for celda in tabla.rows[0].cells:
        tcpr = celda._tc.get_or_add_tcPr()
        tb = OxmlElement("w:tcBorders")
        b = OxmlElement("w:bottom")
        b.set(qn("w:val"), "single"); b.set(qn("w:sz"), "6"); b.set(qn("w:color"), "000000")
        tb.append(b)
        tcpr.append(tb)


def repetir_encabezado(fila):
    trpr = fila._tr.get_or_add_trPr()
    e = OxmlElement("w:tblHeader")
    e.set(qn("w:val"), "true")
    trpr.append(e)


class Conversor:
    def __init__(self, meta, lineas, logo):
        self.meta, self.lineas, self.logo = meta, lineas, logo
        self.doc = Document()
        self.n_tabla = 0
        self.n_figura = 0
        self.en_referencias = False
        self.configurar()

    def configurar(self):
        st = self.doc.styles["Normal"]
        st.font.name = FUENTE
        st.font.size = Pt(12)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), FUENTE)
        sec = self.doc.sections[0]
        sec.page_width, sec.page_height = Inches(8.5), Inches(11)
        for m in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
            setattr(sec, m, Inches(1))
        sec.header_distance = Inches(0.5)
        # Encabezado: logo a la izquierda y número de página a la derecha
        enc = sec.header.paragraphs[0]
        enc.paragraph_format.tab_stops.add_tab_stop(Inches(3.25), WD_TAB_ALIGNMENT.CLEAR)
        enc.paragraph_format.tab_stops.add_tab_stop(Inches(6.5), WD_TAB_ALIGNMENT.RIGHT)
        enc.add_run().add_picture(self.logo, height=Inches(0.42))
        enc.add_run("\t")
        campo_pagina(enc)
        self.doc.core_properties.title = self.meta.get("titulo", "")
        self.doc.core_properties.author = self.meta.get("autores", "")
        self.doc.core_properties.language = "es-EC"

    # ---------- portada ----------
    def portada(self):
        d = self.doc
        p = d.add_paragraph(); formato(p, sangria=False, alineacion=WD_ALIGN_PARAGRAPH.CENTER, doble=False, despues=36)
        p.add_run().add_picture(self.logo, width=Inches(2.6))
        for _ in range(2):
            formato(d.add_paragraph(), sangria=False)
        p = d.add_paragraph(); formato(p, sangria=False, alineacion=WD_ALIGN_PARAGRAPH.CENTER)
        texto_inline(p, self.meta.get("titulo", ""), bold=True)
        formato(d.add_paragraph(), sangria=False)
        for clave in ("autores", "institucion", "curso", "docente", "fecha"):
            if self.meta.get(clave):
                p = d.add_paragraph(); formato(p, sangria=False, alineacion=WD_ALIGN_PARAGRAPH.CENTER)
                texto_inline(p, self.meta[clave])
        self.salto()

    def salto(self):
        p = self.doc.add_paragraph(); formato(p, sangria=False, doble=False)
        p.add_run().add_break(WD_BREAK.PAGE)

    # ---------- bloques ----------
    def titulo(self, nivel, texto):
        p = self.doc.add_paragraph()
        centrado = nivel == 1
        formato(p, sangria=False, alineacion=WD_ALIGN_PARAGRAPH.CENTER if centrado else WD_ALIGN_PARAGRAPH.LEFT)
        p.paragraph_format.keep_with_next = True
        texto_inline(p, texto, bold=True, italic=(nivel == 3))
        self.en_referencias = (nivel == 1 and texto == "Referencias")

    def parrafo(self, texto):
        p = self.doc.add_paragraph()
        if self.en_referencias:
            formato(p, sangria=False, colgante=True)
        elif texto.startswith("*Palabras clave:*"):
            formato(p, sangria=True)
        else:
            formato(p)
        texto_inline(p, texto)

    def lista(self, items, numerada=False):
        for i, it in enumerate(items, 1):
            p = self.doc.add_paragraph()
            formato(p, sangria=False)
            p.paragraph_format.left_indent = Inches(0.75)
            p.paragraph_format.first_line_indent = Inches(-0.25)
            p.paragraph_format.tab_stops.add_tab_stop(Inches(0.75))
            marca = f"{i}.\t" if numerada else "•\t"
            r = p.add_run(marca); fuente_run(r)
            texto_inline(p, it)

    def codigo(self, lineas):
        for ln in lineas:
            p = self.doc.add_paragraph()
            formato(p, sangria=False, doble=False)
            p.paragraph_format.left_indent = Inches(0.5)
            r = p.add_run(ln or " "); fuente_run(r, 10, mono=True)
        formato(self.doc.add_paragraph(), sangria=False, doble=False)

    def tabla(self, titulo, filas):
        self.n_tabla += 1
        p = self.doc.add_paragraph(); formato(p, sangria=False); p.paragraph_format.keep_with_next = True
        texto_inline(p, f"Tabla {self.n_tabla}", bold=True)
        p = self.doc.add_paragraph(); formato(p, sangria=False); p.paragraph_format.keep_with_next = True
        texto_inline(p, titulo, italic=True)
        celdas = [[c.strip() for c in f.strip().strip("|").split("|")] for f in filas]
        celdas = [f for f in celdas if not all(re.fullmatch(r":?-{3,}:?", c) for c in f)]
        ncol = len(celdas[0])
        t = self.doc.add_table(rows=len(celdas), cols=ncol)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = True
        for i, fila in enumerate(celdas):
            for j in range(ncol):
                c = t.cell(i, j)
                par = c.paragraphs[0]
                formato(par, sangria=False, doble=False, antes=2, despues=2)
                par.paragraph_format.keep_with_next = len(celdas) <= 20 and i < len(celdas) - 1
                texto_inline(par, fila[j] if j < len(fila) else "", size=10, bold=(i == 0))
        repetir_encabezado(t.rows[0])
        bordes_tabla(t)
        # espacio después de la tabla
        formato(self.doc.add_paragraph(), sangria=False, doble=False)

    def figura(self, titulo, ruta, nota):
        self.n_figura += 1
        p = self.doc.add_paragraph(); formato(p, sangria=False); p.paragraph_format.keep_with_next = True
        texto_inline(p, f"Figura {self.n_figura}", bold=True)
        p = self.doc.add_paragraph(); formato(p, sangria=False); p.paragraph_format.keep_with_next = True
        texto_inline(p, titulo, italic=True)
        from PIL import Image
        w, h = Image.open(ruta).size
        ancho = 6.5
        if h / w * ancho > 7.0:          # que quepa en la página
            ancho = 7.0 * w / h
        if w < 900 and h > w:            # páginas verticales de reportes, más chicas
            ancho = min(ancho, 4.2)
        p = self.doc.add_paragraph(); formato(p, sangria=False, doble=False, alineacion=WD_ALIGN_PARAGRAPH.CENTER)
        p.paragraph_format.keep_with_next = bool(nota)
        p.add_run().add_picture(ruta, width=Inches(ancho))
        if nota:
            p = self.doc.add_paragraph(); formato(p, sangria=False)
            r = p.add_run("Nota."); r.italic = True; fuente_run(r)
            texto_inline(p, " " + nota)

    # ---------- recorrido ----------
    def convertir(self, salida):
        self.portada()
        L = self.lineas
        i = 0
        primero = True
        while i < len(L):
            ln = L[i]
            s = ln.strip()
            if not s:
                i += 1; continue
            m = re.match(r"^(#{1,3})\s+(.*)$", s)
            if m:
                nivel, texto = len(m.group(1)), m.group(2)
                # Resumen en su página; el cuerpo empieza en página nueva con el título repetido (APA 7)
                if nivel == 1 and not primero and texto in ("Introducción", "Método", "Referencias"):
                    self.salto()
                    if texto in ("Introducción", "Método"):
                        p = self.doc.add_paragraph(); formato(p, sangria=False, alineacion=WD_ALIGN_PARAGRAPH.CENTER)
                        texto_inline(p, self.meta.get("titulo", ""), bold=True)
                primero = False
                self.titulo(nivel, texto)
                i += 1; continue
            if s.startswith("Tabla:"):
                titulo = s[len("Tabla:"):].strip()
                i += 1
                while i < len(L) and not L[i].strip():
                    i += 1
                filas = []
                while i < len(L) and L[i].strip().startswith("|"):
                    filas.append(L[i]); i += 1
                self.tabla(titulo, filas); continue
            m = re.match(r'^!\[(.*?)\]\((\S+)(?:\s+"(.*)")?\)$', s)
            if m:
                self.figura(m.group(1), m.group(2), m.group(3)); i += 1; continue
            if s.startswith("```"):
                i += 1; bloque = []
                while i < len(L) and not L[i].strip().startswith("```"):
                    bloque.append(L[i]); i += 1
                self.codigo(bloque); i += 1; continue
            if re.match(r"^[-*]\s+", s):
                items = []
                while i < len(L) and re.match(r"^[-*]\s+", L[i].strip()):
                    items.append(re.sub(r"^[-*]\s+", "", L[i].strip())); i += 1
                self.lista(items); continue
            if re.match(r"^\d+\.\s+", s):
                items = []
                while i < len(L) and re.match(r"^\d+\.\s+", L[i].strip()):
                    items.append(re.sub(r"^\d+\.\s+", "", L[i].strip())); i += 1
                self.lista(items, numerada=True); continue
            # párrafo (une líneas seguidas)
            partes = [s]; i += 1
            while i < len(L) and L[i].strip() and not re.match(r"^(#|Tabla:|!\[|```|[-*]\s|\d+\.\s|\|)", L[i].strip()):
                partes.append(L[i].strip()); i += 1
            self.parrafo(" ".join(partes))
        self.doc.save(salida)


if __name__ == "__main__":
    meta, lineas = leer(sys.argv[1])
    Conversor(meta, lineas, sys.argv[3]).convertir(sys.argv[2])
    print("ok", sys.argv[2])
