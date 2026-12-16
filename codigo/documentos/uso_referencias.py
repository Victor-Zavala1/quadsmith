# -*- coding: utf-8 -*-
"""PDF con el uso de cada referencia del short paper, ordenadas por importancia para la investigación.

Las secciones donde se cita cada referencia se extraen del propio texto de short_paper.py; la
referencia APA sale de la misma base verificada (refs.py), así que ambos documentos coinciden.
"""
import re
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

import refs
import short_paper as sp

SALIDA = r"D:\Master\Seminario de Inv\text to 3D retopo\Uso_de_Referencias_Short_Paper.pdf"

NIVELES = {
    "A": "Núcleo: base directa del modelo, los datos o la comparación",
    "B": "Contexto del problema y del estado del arte",
    "C": "Fundamento metodológico y epistemológico",
    "D": "Fundamento teórico general",
}

# (clave, nivel, uso en el short paper), en orden de importancia
USOS = [
    ("bpt", "A", "Es el pilar técnico de la tesis. Su tokenización por bloques y parches es la base de BPT-Q, la tokenización quad propuesta. "
     "Su arquitectura (codificador de nube y decodificador de 24 capas) y sus pesos preentrenados son el punto de partida del entrenamiento. "
     "Además, es una de las seis líneas base de la Tabla 1 y sustenta la discusión sobre la resolución de cuantización (7 frente a 9 bits)."),
    ("meshanything", "A", "Formuló la retopología como generación de mallas condicionada a una forma, que es exactamente el planteamiento del "
     "problema de esta tesis. Se usa para justificar teóricamente la extensión de triángulos a quads y como antecedente directo en la Tabla 2."),
    ("quadgpt", "A", "Es el antecedente más cercano: el primer modelo autorregresivo quad-dominante de extremo a extremo, con ajuste por "
     "preferencias. Se usa para delimitar la brecha (no publica pesos y usa nubes limpias), como referencia de recompensas específicas de quads "
     "y para la idea de distinguir triángulos y cuadriláteros en la tokenización."),
    ("meshtron", "A", "Fundamenta la estrategia de entrenamiento por ventanas truncadas y la generación con ventana deslizante, necesarias porque "
     "más de la mitad de las mallas supera el contexto de 8 192 tokens. Es antecedente directo en la Tabla 2."),
    ("lato2", "A", "Es el competidor abierto más reciente y fuerte (julio de 2026, licencia MIT): reconstruye la malla con un flujo de vértices y "
     "otro de topología y supera en fidelidad a BPT y DeepMesh. Acota la brecha de la tesis (no mide calidad quad ni usa entradas image-to-3D), "
     "aparece en la situación problemática y en la Tabla 2, y se incorpora como línea base."),
    ("deepmesh", "A", "Introdujo el alineamiento por preferencias (DPO) en la generación de mallas. Sustenta la fase 2 del entrenamiento propuesto "
     "y la justificación teórica sobre recompensas topológicas; es antecedente en la Tabla 2."),
    ("dpo", "A", "Define la optimización directa de preferencias, el método de la fase 2 de entrenamiento. Se usa para la formulación matemática "
     "de la sección 2.3.5 y para la justificación teórica."),
    ("meshrft", "A", "Propone un DPO enmascarado por cara y métricas topológicas (Boundary Edge Ratio, Topology Score). Se usa como referencia de "
     "recompensas topológicas para el DPO y de métricas de evaluación."),
    ("objaverse", "A", "Fuente de los objetos 3D con los que se construyó el dataset de 6 770 pares. Se cita en la Figura 1, que muestra pares "
     "del dataset."),
    ("instantmeshes", "A", "Remallador quad clásico y línea base de la Tabla 1, la única que logra quads regulares. Sustenta la descripción de "
     "los métodos por campos de orientación en las bases teóricas."),
    ("qem", "A", "Método de simplificación por error cuádrico y línea base de la Tabla 1, la más fiel geométricamente. Se usa para mostrar que "
     "simplificar reduce caras pero no crea estructura."),
    ("meshanythingv2", "A", "Generador neuronal abierto y línea base de la Tabla 1, limitado a unas 1 600 caras. Ilustra el avance de las "
     "tokenizaciones comprimidas en los antecedentes."),
    ("rawobs", "A", "Antecedente sobre generación de mallas de artista desde nubes ruidosas, el más cercano a la brecha de dominio que aborda la "
     "tesis (entradas reales de generadores frente a nubes limpias). Se usa en la justificación teórica y en la Tabla 2."),
    ("tripodocs", "A", "Documentación oficial de Tripo: sustenta que Tripo Smart Mesh, la referencia comercial cerrada con la que se comparará "
     "el artefacto (OE4), genera mallas quad en un rango de caras dado."),
    ("digitalproduction", "A", "Reseña técnica del lanzamiento de Tripo P2.0 (septiembre de 2026). Fecha y describe la solución comercial que "
     "motiva la necesidad de una alternativa abierta."),
    ("quadriflow", "A", "Remallador quad clásico robusto y algoritmo del modo quad de Blender. Es línea base de la Tabla 1: logra quads "
     "regulares y mallas manifold con el presupuesto del artista, pero con menor fidelidad; también se usa en las bases teóricas."),
    ("bimdf", "A", "Solver Bi-MDF que acelera y mejora la cuantización de QuadWild; es la versión que usa QRemeshify y la línea base QuadWild-BiMDF de la Tabla 1, que no depende del optimizador comercial Gurobi."),
    ("quadwild", "B", "Remallador quad que respeta líneas de rasgo. Se usa para los criterios de calidad de una retopología y como método clásico; "
     "es línea base pendiente."),
    ("blenderremesh", "B", "Manual de Blender: documenta sus modos de remallado (vóxeles y QuadriFlow) y la limitación de que el modo quad no corrige geometría autointersectada. Sustenta que la herramienta libre más usada no resuelve el caso de las mallas image-to-3D."),
    ("qremeshify", "B", "Complemento libre de Blender que empaqueta QuadWild con Bi-MDF. Representa la retopología automática libre que usan los artistas; se compara a través de QuadWild-BiMDF."),
    ("quadremesher", "B", "Herramienta comercial de retopología automática (Exoside) para Blender, Maya, 3ds Max y Houdini. Ejemplo del estándar práctico de la industria, cerrado y de pago."),
    ("zremesher", "B", "Retopología automática de ZBrush (Maxon). Otro estándar comercial cerrado; delimita el espacio que busca cubrir una solución abierta."),
    ("quadlink", "B", "Modelo neuronal quad-dominante reciente con un operador Tri-to-Quad. Delimita el estado del arte de quads nativos."),
    ("qmagic", "B", "Modelo neuronal que genera mallas solo de quads. Completa el panorama de quads nativos en la situación problemática y los "
     "antecedentes."),
    ("meshflow", "B", "Generador de mallas por flujo, no autorregresivo. Representa el paradigma alternativo al de la tesis en los antecedentes."),
    ("polyflow", "B", "Generador de mallas poligonales por flujo. Completa el paradigma no secuencial en los antecedentes."),
    ("point2quad", "B", "Generación de quads desde nubes de puntos por predicción de caras. Antecedente de los enfoques neuronales de topología quad."),
    ("bommes2013", "B", "Revisión de referencia sobre generación de mallas quad. Sustenta los conceptos de valencia y singularidad y los criterios "
     "de calidad de una retopología."),
    ("marchingcubes", "B", "Algoritmo de extracción de isosuperficies. Explica por qué las salidas de los generadores image-to-3D son densas e "
     "irregulares: su conectividad se hereda de la rejilla."),
    ("trellis", "B", "Generador image-to-3D con latentes estructurados. Ejemplo del estado del arte que produce las mallas densas a retopologizar."),
    ("trellis2", "B", "Generador image-to-3D abierto de gran escala (2025). Muestra que los modelos abiertos actuales siguen entregando mallas densas."),
    ("hunyuan20", "B", "Generador image-to-3D por difusión a gran escala. Ejemplo del contexto tecnológico de la situación problemática."),
    ("hunyuan21", "B", "Generador image-to-3D con materiales PBR. Ejemplo de modelo abierto reciente en la situación problemática."),
    ("triposg", "B", "Generador image-to-3D por flujo rectificado. Ejemplo del contexto y de las bases teóricas de la generación 3D."),
    ("clay", "B", "Modelo generativo 3D sobre latentes. Se usa para describir el esquema generativo latente en antecedentes y bases teóricas."),
    ("vecset", "B", "Representación de formas como conjuntos de vectores. Sustenta el tipo de codificador de forma que resume la nube de puntos "
     "de entrada del modelo."),
    ("meshgpt", "B", "Generación de mallas como secuencias de tokens con un decodificador tipo GPT. Antecedente del enfoque autorregresivo."),
    ("polygen", "B", "Primer modelo autorregresivo de mallas. Origen histórico de la línea de investigación."),
    ("botsch", "B", "Libro de referencia de procesamiento de mallas. Sustenta las definiciones formales de malla, manifold y característica de Euler."),
    ("miq", "B", "Cuadrangulación por enteros mixtos. Fundamento de la cuadrangulación por campos de cruz en las bases teóricas."),
    ("polygennews", "B", "Nota de prensa sobre Hunyuan3D-PolyGen. Evidencia de que la industria desarrolla soluciones cerradas de mallas de artista."),
    ("lrm", "B", "Modelo de reconstrucción a gran escala desde una imagen. Primera generación de modelos image-to-3D en el contexto."),
    ("instantmesh", "B", "Modelo image-to-3D eficiente por reconstrucción. Ejemplo de la primera generación de modelos abiertos."),
    ("triposr", "B", "Modelo image-to-3D rápido y abierto. Ejemplo en los antecedentes de generación 3D."),
    ("hevner", "C", "Define Design Science Research, el enfoque metodológico de la tesis."),
    ("peffers", "C", "Aporta el proceso de seis actividades de DSR que estructura la investigación (Figura 2)."),
    ("gregorjones", "C", "Define qué es una teoría de diseño; sustenta que los principios de diseño (tokenización quad, recompensas) son un aporte teórico."),
    ("gregor", "C", "Sustenta cómo posicionar y presentar el aporte de una investigación en Ciencia del Diseño."),
    ("simon", "C", "Fundamento epistemológico: las ciencias de lo artificial, orientadas a diseñar artefactos con un propósito."),
    ("krippendorff", "C", "Define el alfa de Krippendorff, usado para medir la concordancia entre artistas en la evaluación de calidad percibida."),
    ("popper", "C", "Fundamenta la postura falsacionista: hipótesis contrastables con mediciones y pruebas estadísticas."),
    ("vaswani", "D", "Define la arquitectura transformer en la que se basa el modelo autorregresivo."),
    ("ddpm", "D", "Define los modelos de difusión, base de los generadores image-to-3D descritos en las bases teóricas."),
    ("flowmatching", "D", "Define el flujo rectificado (flow matching), base de varios generadores image-to-3D recientes."),
]


def secciones_por_clave():
    sec, uso = "Resumen", {}
    for k in re.findall(r"\{([a-z0-9_]+)(?::n)?\}", sp.RESUMEN):
        uso.setdefault(k, []).append("Resumen")
    for b in sp.CUERPO:
        if b[0] == "h2":
            sec = b[1].split(" ")[0].rstrip(".")
            continue
        if b[0] in ("h1", "h3"):
            continue
        for k in re.findall(r"\{([a-z0-9_]+)(?::n)?\}", str(b[1:])):
            if sec not in uso.setdefault(k, []):
                uso[k].append(sec)
    return uso


NOMBRE = {
    "bpt": "BPT", "bimdf": "Bi-MDF", "blenderremesh": "Blender Remesh", "qremeshify": "QRemeshify", "quadremesher": "Quad Remesher", "zremesher": "ZRemesher", "lato2": "LATO.2", "meshflow": "MeshFlow", "polyflow": "PolyFlow", "meshanything": "MeshAnything", "quadgpt": "QuadGPT", "meshtron": "Meshtron", "deepmesh": "DeepMesh",
    "dpo": "DPO", "meshrft": "Mesh-RFT", "objaverse": "Objaverse", "instantmeshes": "Instant Meshes", "qem": "QEM",
    "meshanythingv2": "MeshAnything V2", "rawobs": "Mallas desde observaciones crudas", "tripodocs": "Tripo (documentación)",
    "digitalproduction": "Tripo P2.0 (reseña)", "quadriflow": "QuadriFlow", "quadwild": "QuadWild", "quadlink": "QuadLink",
    "qmagic": "Q-MAGIC", "point2quad": "Point2Quad", "bommes2013": "Revisión de mallas quad", "marchingcubes": "Marching cubes",
    "trellis": "TRELLIS", "trellis2": "TRELLIS.2", "hunyuan20": "Hunyuan3D 2.0", "hunyuan21": "Hunyuan3D 2.1", "triposg": "TripoSG",
    "clay": "CLAY", "vecset": "3DShape2VecSet", "meshgpt": "MeshGPT", "polygen": "PolyGen", "botsch": "Polygon Mesh Processing",
    "miq": "Mixed-integer quadrangulation", "polygennews": "Hunyuan3D-PolyGen (prensa)", "lrm": "LRM", "instantmesh": "InstantMesh",
    "triposr": "TripoSR", "hevner": "Design Science Research", "peffers": "Proceso DSR", "gregorjones": "Teoría de diseño",
    "gregor": "Posicionamiento de DSR", "simon": "Ciencias de lo artificial", "krippendorff": "Alfa de Krippendorff",
    "popper": "Falsacionismo", "vaswani": "Transformer", "ddpm": "Modelos de difusión", "flowmatching": "Flow matching",
}


def main():
    for nombre, archivo in (("TNR", "times.ttf"), ("TNR-B", "timesbd.ttf"), ("TNR-I", "timesi.ttf")):
        pdfmetrics.registerFont(TTFont(nombre, rf"C:\Windows\Fonts\{archivo}"))
    pdfmetrics.registerFontFamily("TNR", normal="TNR", bold="TNR-B", italic="TNR-I")
    base = ParagraphStyle("b", fontName="TNR", fontSize=10.5, leading=13.5, alignment=TA_JUSTIFY)
    peq = ParagraphStyle("p", parent=base, fontSize=9, leading=11.5, alignment=0)
    tit = ParagraphStyle("t", parent=base, fontName="TNR-B", fontSize=15, leading=19, alignment=TA_CENTER)
    h = ParagraphStyle("h", parent=base, fontName="TNR-B", fontSize=12.5, leading=16, spaceBefore=10, spaceAfter=4)

    uso = secciones_por_clave()
    claves = [u[0] for u in USOS]
    assert sorted(claves) == sorted(uso), (set(claves) ^ set(uso))

    e = [Paragraph("Uso de las referencias del short paper", tit),
         Paragraph("<i>QuadSmith: hacia un modelo abierto de retopología quad-dominante · Avance de tesis · Noviembre de 2026</i>",
                   ParagraphStyle("s", parent=base, alignment=TA_CENTER)), Spacer(1, 10),
         Paragraph(f"Este documento explica para qué se usó cada una de las {len(USOS)} referencias del short paper. Las referencias están "
                   "ordenadas por su importancia para la investigación, en cuatro niveles; dentro de cada nivel, de mayor a menor peso. Las "
                   "secciones indican dónde se cita cada una (1.1 situación problemática, 1.4 justificación teórica, 2.1 marco filosófico, "
                   "2.2 antecedentes, 2.3 bases teóricas).", base), Spacer(1, 6)]
    filas = [[Paragraph(f"<b>Nivel {n}</b>", peq), Paragraph(d, peq),
              Paragraph(str(sum(1 for u in USOS if u[1] == n)), peq)] for n, d in NIVELES.items()]
    t = Table([[Paragraph("<b>Nivel</b>", peq), Paragraph("<b>Criterio</b>", peq), Paragraph("<b>N.º</b>", peq)]] + filas,
              colWidths=[2.2 * cm, 12.3 * cm, 1.5 * cm])
    estilo = TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D9E2F3")),
                         ("VALIGN", (0, 0), (-1, -1), "TOP")])
    t.setStyle(estilo)
    e += [t, Spacer(1, 10), Paragraph("Resumen por importancia", h)]

    filas = [[Paragraph(f"<b>{x}</b>", peq) for x in ("N.º", "Cita", "Nivel", "Secciones")]]
    for i, (k, n, _) in enumerate(USOS, 1):
        filas.append([Paragraph(str(i), peq), Paragraph(f"<b>{escape(NOMBRE[k])}</b> · " + escape(refs.resolver("{" + k + "}", set()).strip("()")), peq),
                      Paragraph(n, peq), Paragraph(", ".join(uso[k]), peq)])
    t = Table(filas, colWidths=[1.1 * cm, 9.4 * cm, 1.4 * cm, 4.1 * cm], repeatRows=1)
    t.setStyle(estilo)
    e += [t]

    nivel = None
    for i, (k, n, texto) in enumerate(USOS, 1):
        if n != nivel:
            nivel = n
            e.append(Paragraph(f"Nivel {n}. {NIVELES[n]}", h))
        apa = escape(refs.lista_referencias({k})[0])
        bloque = [Paragraph(f"<b>{i}. {escape(NOMBRE[k])} ({escape(refs.resolver('{' + k + '}', set()).strip('()'))})</b> · secciones {', '.join(uso[k])}", base),
                  Paragraph(f"<b>Uso:</b> {texto}", base),
                  Paragraph(f"<font color='#444444'>{apa}</font>",
                            ParagraphStyle("r", parent=peq, leftIndent=0.6 * cm, firstLineIndent=-0.6 * cm)), Spacer(1, 7)]
        e.append(KeepTogether(bloque))

    def pie(c, d):
        c.setFont("TNR", 8.5)
        c.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Página {d.page}")

    SimpleDocTemplate(SALIDA, pagesize=A4, leftMargin=2.5 * cm, rightMargin=2.5 * cm, topMargin=2.2 * cm, bottomMargin=2 * cm,
                      title="Uso de las referencias del short paper", author=sp.AUTOR).build(e, onFirstPage=pie, onLaterPages=pie)
    print("referencias", len(USOS))


if __name__ == "__main__":
    main()
