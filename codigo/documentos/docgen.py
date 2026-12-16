"""Utilidades para escribir los laboratorios y la tesis con el formato de los entregables previos."""
import copy
import glob
import os

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

import refs

PREV = r"D:\Master\Seminario de Inv\deteccion de noticias falsas"
LAB_BASE = glob.glob(os.path.join(PREV, "Laboratorios_Corregidos", "Laboratorio_01_*.docx"))[0]
FIG = r"D:\Master\Seminario de Inv\text to 3D retopo\figuras"


class Escritor:
    """Agrega bloques a un documento resolviendo citas y numerando tablas y figuras."""

    def __init__(self, doc, estilo_h2="Heading 2", estilo_h3="Heading 3"):
        self.doc = doc
        self.usadas = set()
        self.n_tab = 0
        self.n_fig = 0
        self.h2 = estilo_h2
        self.h3 = estilo_h3

    def t(self, texto):
        return refs.resolver(texto, self.usadas)

    def _runs(self, par, texto):
        # **negrita** simple
        partes = texto.split("**")
        for i, s in enumerate(partes):
            if s:
                r = par.add_run(s)
                r.bold = i % 2 == 1
        return par

    def heading(self, texto, estilo):
        return self.doc.add_paragraph(self.t(texto), style=estilo)

    def p(self, texto, centrado=False):
        par = self._runs(self.doc.add_paragraph(), self.t(texto))
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER if centrado else WD_ALIGN_PARAGRAPH.JUSTIFY
        return par

    def lista(self, items, numerada=False):
        estilo = "List Number" if numerada else "List Bullet"
        for it in items:
            self._runs(self.doc.add_paragraph(style=estilo), self.t(it))

    def codigo(self, texto):
        for linea in texto.strip("\n").split("\n"):
            par = self.doc.add_paragraph()
            par.paragraph_format.space_after = Pt(0)
            r = par.add_run(linea if linea else " ")
            r.font.name = "Consolas"
            r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
            r.font.size = Pt(8.5)

    def leyenda_tabla(self, titulo):
        cap = self.doc.add_paragraph()
        r = cap.add_run(f"Tabla {self.n_tab}. ")
        r.bold = True
        cap.add_run(self.t(titulo)).italic = True
        cap.paragraph_format.keep_with_next = True

    def tabla(self, titulo, cabecera, filas, nota=None, anchos=None):
        self.n_tab += 1
        self.leyenda_tabla(titulo)
        tb =self.doc.add_table(rows=1, cols=len(cabecera))
        tb.style = "Table Grid"
        tb.alignment = WD_TABLE_ALIGNMENT.CENTER
        for c, h in zip(tb.rows[0].cells, cabecera):
            c.text = ""
            run = c.paragraphs[0].add_run(h)
            run.bold = True
            run.font.size = Pt(9)
            sombra = OxmlElement("w:shd")
            sombra.set(qn("w:val"), "clear")
            sombra.set(qn("w:fill"), "D9E2F3")
            c._tc.get_or_add_tcPr().append(sombra)
        for fila in filas:
            celdas = tb.add_row().cells
            for c, v in zip(celdas, fila):
                c.text = ""
                self._runs(c.paragraphs[0], self.t(str(v)))
                c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT
                c.paragraphs[0].paragraph_format.first_line_indent = Pt(0)
                for run in c.paragraphs[0].runs:
                    run.font.size = Pt(9)
        if anchos:
            for fila in tb.rows:
                for c, w in zip(fila.cells, anchos):
                    c.width = Inches(w)
        if nota:
            n = self.doc.add_paragraph()
            n.add_run("Nota. ").italic = True
            rr = n.add_run(self.t(nota))
            rr.font.size = Pt(9)
        else:
            self.doc.add_paragraph()
        return tb

    def figura(self, archivo, titulo, ancho=6.0, nota=None):
        self.n_fig += 1
        par = self.doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.add_run().add_picture(os.path.join(FIG, archivo), width=Inches(ancho))
        cap = self.doc.add_paragraph()
        r = cap.add_run(f"Figura {self.n_fig}. ")
        r.bold = True
        cap.add_run(self.t(titulo)).italic = True
        if nota:
            n = self.doc.add_paragraph()
            n.add_run("Nota. ").italic = True
            n.add_run(self.t(nota)).font.size = Pt(9)

    def bloques(self, bloques):
        for b in bloques:
            tipo = b[0]
            if tipo == "h2":
                self.heading(b[1], self.h2)
            elif tipo == "h3":
                self.heading(b[1], self.h3)
            elif tipo == "p":
                self.p(b[1])
            elif tipo == "bul":
                self.lista(b[1])
            elif tipo == "num":
                self.lista(b[1], numerada=True)
            elif tipo == "tab":
                self.tabla(*b[1:])
            elif tipo == "fig":
                self.figura(*b[1:])
            elif tipo == "code":
                self.codigo(b[1])
            else:
                raise ValueError(tipo)

    def referencias(self, titulo="Referencias", estilo="Heading 1"):
        if not self.usadas:
            return
        self.doc.add_paragraph(titulo, style=estilo)
        for ref in refs.lista_referencias(self.usadas):
            par = self.doc.add_paragraph(ref)
            pf = par.paragraph_format
            pf.left_indent = Inches(0.5)
            pf.first_line_indent = Inches(-0.5)
            par.alignment = WD_ALIGN_PARAGRAPH.LEFT


def nuevo_lab(numero, titulo, proyecto, objetivo, encabezado):
    doc = Document(LAB_BASE)
    body = doc.element.body
    for el in list(body):
        if el.tag != qn("w:sectPr"):
            body.remove(el)
    for sec in doc.sections:
        for par in sec.header.paragraphs:
            if par.text.strip():
                for r in par.runs[1:]:
                    r.text = ""
                par.runs[0].text = encabezado
    p = doc.add_paragraph()
    r = p.add_run(f"LABORATORIO {numero}")
    r.bold = True
    r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
    doc.add_paragraph(titulo, style="Title")
    tb = doc.add_table(rows=1, cols=2)
    tb.style = "Table Grid"
    tb.rows[0].cells[0].text, tb.rows[0].cells[1].text = "Campo", "Detalle"
    for c in tb.rows[0].cells:
        c.paragraphs[0].runs[0].bold = True
    for k, v in (("Proyecto", proyecto), ("Objetivo del laboratorio", objetivo),
                 ("Versión", "1.0 (noviembre de 2026). Fase de diseño: no incluye entrenamiento ni resultados experimentales.")):
        fila = tb.add_row().cells
        fila[0].text, fila[1].text = k, v
    for fila in tb.rows:
        fila.cells[0].width, fila.cells[1].width = Inches(1.8), Inches(4.7)
    doc.add_paragraph()
    doc.add_paragraph("Desarrollo", style="Heading 1")
    return doc, Escritor(doc)
