# -*- coding: utf-8 -*-
"""Tesis (capítulos I a III) sobre la plantilla UNMSM del proyecto anterior."""
import copy
import os

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches

import docgen

PLANTILLA = r"D:\Master\Seminario de Inv\deteccion de noticias falsas\plantilla_tesis.docx"
SALIDA = r"D:\Master\Seminario de Inv\text to 3D retopo\Tesis_Retopologia_Image_to_3D.docx"
TITULO = ("Modelo abierto de retopología quad-dominante para mallas 3D generadas a partir de imágenes "
          "mediante transformers autorregresivos")
AUTOR = "Victor Leandro ZAVALA CULIS"


class EscritorTesis(docgen.Escritor):
    """Leyendas con los estilos numerados de la plantilla (combinado1 = tablas, comb_fig = figuras)."""

    def lista(self, items, numerada=False):
        # la plantilla no trae estilos de lista; los ítems ya llevan su código (PE1, OE1…)
        for it in items:
            par = self._runs(self.doc.add_paragraph(), self.t(it if numerada else "• " + it))
            par.paragraph_format.left_indent = Inches(0.4)
            par.paragraph_format.first_line_indent = Inches(-0.3) if not numerada else None
            par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    def leyenda_tabla(self, titulo):
        cap = self.doc.add_paragraph("\t" + self.t(titulo), style="combinado1")
        cap.paragraph_format.keep_with_next = True

    def figura(self, archivo, titulo, ancho=6.0, nota=None):
        self.n_fig += 1
        self.doc.add_paragraph("\t" + self.t(titulo), style="comb_fig").paragraph_format.keep_with_next = True
        par = self.doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.add_run().add_picture(os.path.join(docgen.FIG, archivo), width=Inches(ancho))
        if nota:
            n = self.doc.add_paragraph()
            n.add_run("Nota. ").italic = True
            n.add_run(self.t(nota))


def campo_toc(par, instr, texto):
    def fld(tipo):
        r = OxmlElement("w:r")
        f = OxmlElement("w:fldChar")
        f.set(qn("w:fldCharType"), tipo)
        r.append(f)
        return r
    par._p.append(fld("begin"))
    r = OxmlElement("w:r")
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = instr
    r.append(it)
    par._p.append(r)
    par._p.append(fld("separate"))
    par.add_run(texto)
    par._p.append(fld("end"))


def preparar_plantilla():
    doc = Document(PLANTILLA)
    body = doc.element.body
    els = list(body)
    texto = lambda el: "".join(t.text or "" for t in el.iter(qn("w:t")))

    # portada
    for el in els[:20]:
        if texto(el) == "Título Tesis":
            runs = el.findall(qn("w:r"))
            runs[0].find(qn("w:t")).text = TITULO
            for r in runs[1:]:
                el.remove(r)
        if texto(el) == "Luis Antonio BRAVO ROLDAN":
            runs = el.findall(qn("w:r"))
            runs[0].find(qn("w:t")).text = AUTOR
            for r in runs[1:]:
                el.remove(r)

    idx = {texto(el).strip(): i for i, el in enumerate(els)}
    i_ig, i_if, i_it = idx["INDICE GENERAL"], idx["INDICE DE FIGURAS"], idx["ÍNDICE DE TABLAS"]
    i_res, i_abs, i_cap1 = idx["RESUMEN"], idx["ABSTRACT"], idx["CAPÍTULO I. INTRODUCCIÓN"]

    # Índices: se conservan los títulos y los campos TOC de la plantilla, sin las entradas estáticas.
    # Se deja un único párrafo de campo por índice para que Word lo regenere (F9 / Actualizar campo).
    def reemplazar_indice(ini, fin, instr):
        for el in els[ini + 1:fin]:
            body.remove(el)
        par = doc.add_paragraph()
        campo_toc(par, instr, "Clic derecho → Actualizar campo para generar el índice.")
        els[ini].addnext(par._p)

    reemplazar_indice(i_ig, i_if, ' TOC \\o "2-2" \\h \\z \\t "Título 1;1;Título 3;2;Título 4;3;Título;1" ')
    reemplazar_indice(i_if, i_it, ' TOC \\h \\z \\t "comb_fig;1" ')
    # índice de tablas: hasta el salto de página previo a RESUMEN
    reemplazar_indice(i_it, i_res, ' TOC \\h \\z \\t "combinado1;1" ')

    # salto de página antes de RESUMEN se pierde al borrar; se pone page_break_before en los títulos
    for i in (i_if, i_it, i_res, i_abs):
        pPr = els[i].get_or_add_pPr()
        pb = OxmlElement("w:pageBreakBefore")
        pPr.insert(0, pb)

    # RESUMEN / ABSTRACT: borrar relleno, se insertan luego
    for el in els[i_res + 1:i_abs]:
        body.remove(el)
    i_sect = next(i for i in range(i_abs, len(els)) if els[i].find(".//" + qn("w:sectPr")) is not None and i < i_cap1)
    for el in els[i_abs + 1:i_sect]:
        body.remove(el)
    # cuerpo de la plantilla (capítulo I vacío)
    for el in els[i_cap1:]:
        if el.tag != qn("w:sectPr"):
            body.remove(el)
    # índices actualizados después con Word (ver verificación)
    return doc, els[i_res], els[i_abs]


def _update_fields():
    u = OxmlElement("w:updateFields")
    u.set(qn("w:val"), "true")
    return u


def insertar_despues(ancla, doc, parrafos, estilo=None):
    for texto in reversed(parrafos):
        par = doc.add_paragraph(texto, style=estilo) if estilo else doc.add_paragraph(texto)
        par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        ancla.addnext(par._p)


RESUMEN = [
    "Los modelos abiertos de generación 3D a partir de imágenes (image-to-3D), como TRELLIS.2, Hunyuan3D 2.1 y TripoSG, producen geometría "
    "detallada, pero sus mallas son triangulaciones densas e irregulares que no pueden animarse, texturizarse ni usarse en tiempo real sin "
    "una retopología manual costosa. Las soluciones comerciales que automatizan este paso, como Tripo Smart Mesh, son cerradas. Esta tesis "
    "propone QuadSmith, un modelo abierto de retopología basado en un transformer autorregresivo con arquitectura hourglass, una tokenización "
    "unificada de triángulos y cuadriláteros con control del presupuesto de caras y un ajuste fino por preferencias topológicas (DPO). La "
    "investigación es aplicada, cuantitativa y sigue la metodología de Ciencia del Diseño. Se construirá un conjunto abierto de pares malla "
    "densa–malla de artista a partir de Objaverse y de salidas reales de generadores image-to-3D, y el modelo se evaluará frente a remalladores "
    "clásicos (QEM, Instant Meshes, QuadriFlow), generadores neuronales abiertos (MeshAnything V2, BPT, DeepMesh) y Tripo Smart Mesh, con "
    "métricas de fidelidad geométrica (distancia de Chamfer, Hausdorff, F-score) y de calidad topológica (proporción de quads, vértices "
    "regulares, jacobiano escalado, validez manifold), pruebas no paramétricas pareadas y un estudio ciego con artistas 3D. Esta versión presenta la introducción, el marco teórico y la metodología. Los avances experimentales (un conjunto de 6 770 pares, la tokenización BPT-Q, seis líneas "
    "base evaluadas, el ajuste fino de la fase 1 y una primera generación que aún cae en bucles de repetición) se documentan en los "
    "laboratorios y se incorporarán en los capítulos de resultados.",
    "Palabras clave: retopología, malla quad-dominante, generación de mallas, image-to-3D, transformer autorregresivo, optimización por preferencias.",
]
ABSTRACT = [
    "Open image-to-3D models such as TRELLIS.2, Hunyuan3D 2.1 and TripoSG produce detailed geometry, but their outputs are dense, irregular "
    "triangulations that cannot be animated, textured or used in real time without costly manual retopology. Commercial tools that automate "
    "this step, such as Tripo Smart Mesh, are closed. This thesis proposes QuadSmith, an open retopology model based on an autoregressive "
    "hourglass transformer, a unified triangle/quad tokenization with face-budget control, and preference fine-tuning with topology-aware "
    "rewards (DPO). The research is applied and quantitative and follows Design Science Research. An open dataset of dense/artist mesh pairs "
    "will be built from Objaverse and real outputs of image-to-3D generators, and the model will be compared with classical remeshers (QEM, "
    "Instant Meshes, QuadriFlow), open neural generators (MeshAnything V2, BPT, DeepMesh) and Tripo Smart Mesh, using geometric fidelity "
    "metrics (Chamfer distance, Hausdorff distance, F-score), topological quality metrics (quad ratio, regular vertices, scaled Jacobian, "
    "manifoldness), paired non-parametric tests and a blind study with 3D artists. This version covers the introduction, the theoretical "
    "framework and the methodology. Experimental progress (a dataset of 6,770 pairs, the BPT-Q tokenization, six evaluated baselines, phase-1 fine-tuning and a "
    "first generation run that still falls into repetition loops) is documented in the lab reports and will be added to the results chapters.",
    "Keywords: retopology, quad-dominant mesh, mesh generation, image-to-3D, autoregressive transformer, preference optimization.",
]

C1 = "Heading 3"
C2 = "Heading 4"

CAP1 = [
    ("h1", "CAPÍTULO I. INTRODUCCIÓN"),
    ("h3", "Situación problemática"),
    ("p", "La creación de contenido 3D es un cuello de botella en videojuegos, animación, comercio electrónico, realidad extendida y gemelos digitales. "
          "Modelar un objeto con calidad de producción exige horas de trabajo especializado, y una parte considerable de ese tiempo se dedica a la "
          "retopología: reconstruir la malla con una distribución de polígonos limpia, con bucles de aristas que sigan la forma y con la densidad justa "
          "para deformarse, texturizarse y renderizarse en tiempo real {botsch}; {bommes2013}."),
    ("p", "Entre 2023 y 2026 los modelos generativos de imagen a 3D cambiaron el panorama. Los modelos de reconstrucción a gran escala {lrm}; {triposr}; "
          "{instantmesh} y, después, los modelos de difusión y flujo rectificado sobre latentes 3D {clay}; {trellis}; {hunyuan20}; {triposg}; {step1x} "
          "generan un objeto texturizado a partir de una sola imagen en segundos. Muchos se publican con código y pesos abiertos: TRELLIS.2 alcanza "
          "resoluciones de 1536³ con 4 000 millones de parámetros {trellis2} y Hunyuan3D 2.1 añade materiales PBR listos para producción {hunyuan21}."),
    ("p", "Sin embargo, todos estos modelos extraen la superficie de un campo implícito o volumétrico mediante algoritmos como marching cubes {marchingcubes}. "
          "El resultado es una triangulación densa, isotrópica e irregular, con cientos de miles de caras, sin bucles de aristas, con vértices de valencia "
          "arbitraria y, a menudo, con pequeños agujeros o discontinuidades, como reconoce la propia documentación de TRELLIS.2 {trellis2}. Una malla así "
          "es adecuada para una vista previa, pero no para animar un personaje, desplegar UV con pocas costuras ni cumplir los presupuestos de polígonos "
          "de un motor de juego. La simplificación por colapso de aristas {qem} reduce el número de caras, pero no crea estructura; los remalladores "
          "quad clásicos {instantmeshes}; {quadriflow}; {quadwild} generan cuadriláteros, pero ignoran la semántica del objeto y producen flujos de aristas "
          "que un artista rara vez aceptaría sin corregir."),
    ("p", "En la práctica, los artistas recurren a herramientas de remallado automático. Blender ofrece un modo por vóxeles, que produce "
          "una topología uniforme pero sin flujo de aristas, y un modo quad basado en QuadriFlow {blenderremesh}; {quadriflow}. El complemento "
          "libre QRemeshify {qremeshify} integra en Blender QuadWild con el solver Bi-MDF {quadwild}; {bimdf}, y las herramientas comerciales "
          "Quad Remesher {quadremesher} y ZRemesher {zremesher} son el estándar de la industria. Las libres se basan en campos de orientación y "
          "optimización geométrica, no aprenden convenciones de artista y, según el propio manual de Blender, su modo quad no corrige la "
          "geometría que se autointersecta, frecuente en las salidas de los generadores; las comerciales son cerradas y de pago."),
    ("p", "La industria ha empezado a cerrar esta brecha con productos propietarios. Tripo AI lanzó Smart Mesh P1.0 en marzo de 2026, con mallas "
          "triangulares de baja poligonización, y P2.0 en septiembre de 2026, con generación nativa de mallas quad de 500 a 25 000 caras "
          "{digitalproduction}; {tripodocs}. Tencent presentó Hunyuan3D-PolyGen, basado en la tokenización BPT, para mallas de «grado artístico» "
          "{polygennews}. Ninguno de estos sistemas publica pesos, datos de entrenamiento ni detalles reproducibles, de modo que la comunidad académica "
          "y los estudios pequeños dependen de servicios de pago y no pueden auditar, adaptar ni extender la tecnología."),
    ("p", "En paralelo, la investigación abierta avanzó en la generación de mallas tipo artista mediante transformers autorregresivos, que tratan la "
          "malla como una secuencia de tokens {polygen}; {meshgpt}. MeshAnything {meshanything} formuló la retopología como generación condicionada a "
          "una forma, y trabajos posteriores escalaron el número de caras mediante tokenizaciones comprimidas {meshanythingv2}; {bpt}; {silksong}, "
          "arquitecturas jerárquicas {meshtron} y alineamiento por preferencias {deepmesh}; {meshrft}. Casi todos generan solo triángulos. Los primeros "
          "métodos de topología quad nativa aparecieron entre 2025 y 2026 {quadgpt}; {quadlink}; {qmagic}, pero o no publican pesos, o se entrenan y "
          "evalúan con nubes de puntos limpias muestreadas de mallas de artista, no con las salidas ruidosas de los generadores image-to-3D. "
          "El generador abierto más reciente, LATO.2 {lato2}, mejora la fidelidad geométrica, pero se evalúa solo con distancias y normales."),
    ("p", "En el Perú, la producción de contenido 3D crece en la industria de videojuegos, la publicidad, la arquitectura y la digitalización del "
          "patrimonio, pero los equipos son pequeños y tienen poco acceso a herramientas comerciales costosas. La búsqueda preliminar en repositorios "
          "nacionales no encontró investigaciones sobre retopología automática. La situación problemática, por tanto, es la falta de un método abierto, "
          "reproducible y evaluado con rigor que convierta las mallas densas de los generadores image-to-3D en mallas quad-dominantes utilizables en producción."),
    ("h3", "Formulación del problema"),
    ("h4", "Problema General"),
    ("p", "¿En qué medida un modelo abierto de retopología basado en transformers autorregresivos puede convertir las mallas densas generadas por modelos "
          "image-to-3D en mallas quad-dominantes de baja poligonización con una calidad comparable a la de las soluciones comerciales cerradas?"),
    ("h4", "Problemas Específicos"),
    ("num", [
        "PE1. ¿Cómo construir un conjunto de datos abierto de pares (malla densa, malla de artista quad-dominante) que represente los errores reales de los generadores image-to-3D?",
        "PE2. ¿Qué efecto tienen una tokenización unificada de triángulos y cuadriláteros y el ajuste por preferencias topológicas en la calidad de la malla generada?",
        "PE3. ¿Cómo se compara el modelo propuesto con los remalladores clásicos y los generadores neuronales abiertos en fidelidad geométrica y calidad topológica?",
        "PE4. ¿Es la calidad percibida por artistas 3D del artefacto desplegado comparable a la de Tripo Smart Mesh?",
    ]),
    ("h3", "Justificación de la investigación"),
    ("h4", "Justificación Teórica"),
    ("p", "La investigación contribuye a la teoría de la generación de mallas poligonales en tres aspectos. Primero, extiende la formulación de la "
          "retopología como generación condicionada {meshanything} desde los triángulos hacia la topología quad-dominante, en diálogo con los primeros "
          "trabajos de quad nativo {quadgpt}; {qmagic}. Segundo, estudia si las recompensas topológicas explícitas (proporción de quads, regularidad de "
          "valencia, aristas de frontera) son una señal suficiente para el alineamiento por preferencias {dpo}, que hasta ahora se ha aplicado con "
          "puntajes humanos o métricas de triángulos {deepmesh}; {meshrft}. Tercero, analiza la brecha de dominio entre las nubes de puntos limpias "
          "con que se entrenan los generadores de mallas y las salidas reales de los modelos image-to-3D, un problema apenas abordado {rawobs}. "
          "Desde la Ciencia del Diseño, el estudio aporta un artefacto y principios de diseño evaluados empíricamente {gregorjones}."),
    ("h4", "Justificación práctica"),
    ("p", "En la práctica, un modelo abierto de retopología reduce el tiempo y el costo de llevar un activo generado por IA a producción y elimina la "
          "dependencia de servicios de pago por crédito. Al publicar código, pesos y dataset con licencias claras, permite que estudios independientes, "
          "universidades y desarrolladores peruanos adapten la herramienta a sus propios estilos (por ejemplo, low-poly para móviles o mallas de "
          "personajes para animación). Su integración en Blender, software libre de uso extendido, y en una API facilita la adopción. Además, "
          "el protocolo de evaluación con métricas topológicas y pruebas estadísticas puede servir como referencia para comparar futuros métodos."),
    ("h3", "Objetivos de la investigación"),
    ("h4", "Objetivo General"),
    ("p", "Desarrollar y evaluar un modelo abierto de retopología quad-dominante, basado en un transformer autorregresivo con ajuste por preferencias "
          "topológicas, que convierta las mallas densas generadas por modelos image-to-3D en mallas de baja poligonización utilizables en producción."),
    ("h4", "Objetivos Específicos"),
    ("num", [
        "OE1. Construir y documentar un conjunto de datos abierto de pares (malla densa, malla de artista quad-dominante) a partir de Objaverse/Objaverse-XL y de salidas reales de modelos image-to-3D.",
        "OE2. Diseñar una tokenización unificada de triángulos y cuadriláteros con control del presupuesto de caras y entrenar el modelo mediante preentrenamiento y optimización directa de preferencias con recompensas topológicas.",
        "OE3. Evaluar el modelo frente a remalladores clásicos y generadores neuronales abiertos mediante métricas de fidelidad geométrica y calidad topológica, con pruebas estadísticas pareadas.",
        "OE4. Integrar el modelo en un artefacto desplegable (API y complemento de Blender), evaluar su calidad percibida frente a Tripo Smart Mesh con artistas 3D y seleccionar la configuración de producción mediante AHP.",
    ]),
    ("h3", "Proposiciones e hipótesis"),
    ("h4", "Hipótesis general"),
    ("p", "HG. El modelo propuesto produce mallas quad-dominantes con una calidad topológica significativamente superior a la de los remalladores "
          "clásicos y los generadores abiertos de triángulos, sin pérdida significativa de fidelidad geométrica, a partir de las mallas densas de "
          "los generadores image-to-3D."),
    ("h4", "Proposiciones, hipótesis específicas y criterios de éxito"),
    ("p", "Siguiendo la plantilla, los objetivos que producen un artefacto se expresan como proposiciones, verificadas por demostración con un "
          "criterio de éxito, y los que comparan desempeños se expresan como hipótesis refutables."),
    ("num", [
        "P1 (OE1). Es posible construir un conjunto de datos abierto y documentado de pares (malla densa, malla de artista quad-dominante) adecuado "
        "para entrenar el modelo. CE1: al menos 50 000 pares con proporción de quads recuperada ≥ 0,80 y sin fuga de objetos ni casi-duplicados entre particiones.",
        "HE1 (OE2). El ajuste por preferencias con recompensas topológicas aumenta significativamente el Topology Score y reduce la razón de aristas "
        "de frontera frente al modelo solo ajustado por máxima verosimilitud.",
        "HE2 (OE3). Con el mismo presupuesto de caras, la proporción de vértices regulares del modelo es significativamente mayor que la de QuadriFlow "
        "y su distancia de Chamfer no es inferior a la de QuadriFlow con un margen de 10 %.",
        "P2 (OE4). El modelo puede integrarse en un artefacto desplegable (API y complemento de Blender) que procese de extremo a extremo una malla "
        "densa de cada generador abierto considerado. CE2: el artefacto devuelve una malla válida y sus métricas para las salidas de TRELLIS.2, "
        "Hunyuan3D 2.1 y TripoSG.",
        "HE3 (OE4). La puntuación media que asignan artistas 3D a las mallas del modelo no es inferior a la de Tripo Smart Mesh con un margen de 0,5 "
        "puntos en una escala de 1 a 5.",
    ]),
]

CAP2 = [
    ("h1", "CAPÍTULO II. MARCO TEÓRICO"),
    ("h3", "Marco filosófico o epistemológico de la investigación"),
    ("p", "La investigación se inscribe en el paradigma de las ciencias de lo artificial de {simon:n}, que distingue entre las ciencias naturales, "
          "orientadas a describir cómo son las cosas, y las ciencias del diseño, orientadas a concebir cómo deberían ser para alcanzar un propósito. "
          "El objeto de estudio no es un fenómeno natural, sino un artefacto, un modelo de retopología, cuya utilidad se juzga por su desempeño frente "
          "a un problema práctico."),
    ("p", "Sobre esta base se adopta Design Science Research {hevner}; {gregor}, que combina la construcción de artefactos con su evaluación rigurosa, "
          "y el proceso de seis actividades de {peffers:n}: identificar el problema, definir los objetivos de la solución, diseñar y desarrollar, "
          "demostrar, evaluar y comunicar. El conocimiento producido tiene dos niveles: la instanciación (el modelo entrenado) y los principios de diseño "
          "que explican por qué funciona (la tokenización quad y las recompensas topológicas), que constituyen una teoría de diseño en el sentido de "
          "{gregorjones:n}."),
    ("p", "En el plano epistemológico, la evaluación sigue una postura pospositivista y falsacionista {popper}: las hipótesis se formulan de manera que "
          "puedan ser refutadas por mediciones objetivas (distancias geométricas, indicadores topológicos) y por pruebas estadísticas con niveles de "
          "significancia fijados de antemano. El juicio de artistas 3D se incorpora como evidencia intersubjetiva controlada (evaluación ciega y "
          "concordancia entre evaluadores), reconociendo que la calidad de una retopología tiene un componente experto que las métricas no capturan por completo."),
    ("fig", "fig_ciclo_dsr.png", "Actividades de Design Science Research aplicadas a la investigación", 6.2),
    ("h3", "Antecedentes de investigación"),
    ("h4", "Antecedentes internacionales"),
    ("p", "**Generación 3D a partir de imágenes.** {lrm:n} propusieron LRM, un transformer que predice un campo neural (triplano) a partir de una imagen "
          "en segundos. TripoSR {triposr} e InstantMesh {instantmesh} hicieron estos modelos abiertos y eficientes, y SF3D {sf3d} añadió despliegue UV "
          "y desacople de iluminación. Una segunda generación aprendió espacios latentes 3D nativos: CLAY {clay} y 3DShape2VecSet {vecset} codifican la "
          "forma como conjuntos de vectores; TRELLIS {trellis} introdujo latentes estructurados sobre vóxeles dispersos; Hunyuan3D 2.0 {hunyuan20}, "
          "TripoSG {triposg} y Step1X-3D {step1x} escalaron la difusión y el flujo rectificado a millones de objetos; y TRELLIS.2 {trellis2} propuso el "
          "O-Voxel para representar topologías arbitrarias. En todos los casos la salida final es una malla densa sin estructura de artista."),
    ("p", "**Mallas tipo artista mediante modelos autorregresivos.** PolyGen {polygen} generó vértices y caras con transformers, y MeshGPT {meshgpt} "
          "aprendió un vocabulario de caras para un decodificador tipo GPT. {meshanything:n} formularon la retopología como generación condicionada a "
          "una forma, limitada a 800 caras; MeshAnything V2 {meshanythingv2} redujo la secuencia a la mitad con su Adjacent Mesh Tokenization y llegó "
          "a 1 600 caras. BPT {bpt} redujo la longitud de secuencia cerca de 75 % mediante índices por bloques y parches y superó las 8 000 caras; "
          "Meshtron {meshtron} alcanzó 64 000 caras con una arquitectura hourglass, entrenamiento por secuencias truncadas e inferencia con ventana "
          "deslizante. Otros trabajos optimizaron la serialización: Nautilus {nautilus} preserva la localidad, TreeMeshGPT {treemeshgpt} usa un árbol "
          "dinámico de adyacencias, Mesh Silksong {silksong} visita cada vértice una sola vez, FastMesh {fastmesh} desacopla vértices y caras, FACE "
          "{face} usa un token por cara y HiFi-Mesh {hifimesh} reorganiza las dependencias autorregresivas. MeshMosaic {meshmosaic} supera los 100 000 "
          "triángulos ensamblando parches. MeshFlow {meshflow} y PolyFlow {polyflow} abandonan la decodificación secuencial con modelos de flujo. "
          "LATO.2 {lato2}, publicado en julio de 2026 con código y pesos abiertos (licencia MIT), factoriza la generación en un flujo de vértices "
          "y otro de topología, permite fijar entre 200 y 5 000 vértices y, con nubes de puntos como condición, reporta una distancia de Chamfer "
          "L1 de 0,0596 frente a 0,0862 de BPT y 0,0765 de DeepMesh; su evaluación no incluye métricas de calidad topológica ni entradas "
          "generadas por modelos image-to-3D."),
    ("p", "**Alineamiento por preferencias.** DeepMesh {deepmesh} introdujo DPO {dpo} en la generación de mallas, con pares de preferencia construidos "
          "con evaluación humana y métricas 3D. Mesh-RFT {meshrft} propuso un DPO enmascarado que corrige caras concretas y definió dos métricas "
          "topológicas, Boundary Edge Ratio y Topology Score; reportó una reducción de 24,6 % en la distancia de Hausdorff respecto del modelo preentrenado."),
    ("p", "**Topología quad.** La cuadrangulación clásica se basa en campos de cruz y parametrizaciones {miq}; {bommes2013}. Instant Meshes {instantmeshes} "
          "y QuadriFlow {quadriflow} ofrecen remallado rápido y robusto, y QuadWild {quadwild} respeta líneas de rasgo. Los enfoques neuronales recientes "
          "aprenden el campo de cruz, como NeurCross {neurcross} y CrossGen {crossgen}, o generan quads directamente: Point2Quad {point2quad} selecciona caras "
          "candidatas a partir de una nube de puntos; QuadGPT {quadgpt} es el primer modelo autorregresivo de mallas quad-dominantes extremo a extremo, "
          "con tokenización mixta y ajuste tDPO; QuadLink {quadlink} enlaza vértices y centroides de cara e introduce un operador Tri-to-Quad para "
          "obtener datos de entrenamiento; y Q-MAGIC {qmagic} genera mallas solo quad serializando desde las singularidades."),
    ("p", "**Entradas ruidosas.** {rawobs:n} generan mallas tipo artista a partir de nubes de puntos ruidosas o incompletas, reformulando el refinamiento "
          "como un problema de inpainting 2D; es el antecedente más cercano a la brecha de dominio que aborda esta tesis, aunque produce solo triángulos."),
    ("fig", "fig_corpus_por_anio.png", "Antecedentes verificados por año y categoría", 6.0,
     "Selección curada de 37 estudios con metadatos verificados en arXiv; no es un conteo bibliométrico."),
    ("tab", "Síntesis de antecedentes internacionales más cercanos",
     ["Autor (año)", "Entrada → salida", "Método", "Aporte / límite"], [
         ["{meshanything:n}", "Forma → triángulos", "VQ-VAE + transformer AR", "Retopología como generación; ≤ 800 caras"],
         ["{bpt:n}", "Nube/imagen → triángulos", "Tokenización por bloques y parches", "> 8 000 caras; solo triángulos"],
         ["{meshtron:n}", "Nube + n.º de caras → triángulos", "Hourglass, ventana deslizante", "64 000 caras; control de densidad"],
         ["{deepmesh:n}", "Nube/imagen → triángulos", "AR + DPO", "Alineamiento con preferencias; solo triángulos"],
         ["{lato2:n}", "Nube/imagen → malla (200–5 000 vértices)", "Flujo de vértices + flujo de topología", "Abierto; sin métricas topológicas"],
         ["{meshrft:n}", "Nube → triángulos", "DPO enmascarado por cara", "Métricas BER y TS"],
         ["{quadgpt:n}", "Nube → quad-dominante", "AR + tokenización mixta + tDPO", "Quad nativo; pesos no publicados"],
         ["{quadlink:n}", "Nube → quad-dominante", "Anclas y enlaces + verificación", "Operador Tri-to-Quad para datos"],
         ["{qmagic:n}", "Nube → solo quads", "Serialización por singularidades", "Solo quads; preprint"],
         ["{rawobs:n}", "Nube ruidosa → triángulos", "Inpainting 2D + generación", "Entradas reales; resultados preliminares"],
     ], None, [1.5, 1.5, 1.7, 1.8]),
    ("h4", "Antecedentes nacionales"),
    ("p", "La búsqueda preliminar en ALICIA, RENATI y los repositorios de la PUCP y la UTEC no localizó tesis ni artículos peruanos sobre retopología "
          "automática, generación de mallas tipo artista o modelos image-to-3D. Los trabajos más cercanos aplican reconstrucción 3D al patrimonio "
          "cultural: una tesis de la PUCP desarrolló una aplicación de visión artificial para reconstruir objetos a partir de fotografías, entrenada con "
          "piezas arqueológicas escaneadas, y equipos de la UTEC y la UNSA han trabajado en el emparejamiento y el completado de fragmentos con redes "
          "neuronales sobre nubes de puntos. Estos trabajos muestran capacidad local en geometría computacional y aprendizaje profundo, pero no abordan "
          "la calidad topológica de la malla. Sus datos bibliográficos completos se registrarán tras verificarlos en ALICIA y RENATI, por lo que en esta "
          "versión no se incluyen en la lista de referencias."),
    ("h3", "Bases teóricas"),
    ("h4", "Mallas poligonales y topología"),
    ("p", "Una malla poligonal M = (V, F) está formada por un conjunto de vértices V ⊂ ℝ³ y un conjunto de caras F, cada una definida por una lista "
          "ordenada de vértices {botsch}. Las aristas se derivan de las caras. Una malla es manifold en aristas si cada arista pertenece a una o dos caras, "
          "y es cerrada (watertight) si todas pertenecen exactamente a dos. Para una superficie cerrada y orientable de género g se cumple la característica "
          "de Euler V − E + F = 2 − 2g. La valencia de un vértice es el número de aristas incidentes; en una malla de cuadriláteros, los vértices interiores "
          "de valencia 4 son regulares y los demás son singularidades {bommes2013}."),
    ("h4", "Retopología y criterios de calidad"),
    ("p", "La retopología es la reconstrucción de una malla sobre una superficie existente con el fin de obtener una topología adecuada para su uso, "
          "manteniendo la forma. En producción, una buena retopología cumple cinco criterios: (1) predominio de cuadriláteros, que se subdividen de forma "
          "predecible y facilitan la selección de bucles; (2) flujo de aristas alineado con las direcciones principales de curvatura y con las zonas de "
          "deformación; (3) pocas singularidades, ubicadas donde la forma lo exige; (4) densidad adaptativa, con más polígonos en zonas de detalle o "
          "deformación y menos en zonas planas; y (5) validez geométrica, sin caras degeneradas, aristas no manifold ni autointersecciones "
          "{bommes2013}; {quadwild}. La retopología automática busca satisfacer estos criterios con un presupuesto de caras dado."),
    ("h4", "Métodos clásicos de simplificación y cuadrangulación"),
    ("p", "La simplificación por métricas de error cuádrico (QEM) colapsa aristas minimizando la suma de distancias cuadradas a los planos originales "
          "{qem}; preserva la forma, pero conserva triángulos irregulares. La cuadrangulación basada en campos calcula primero un campo de cruz suave "
          "alineado con la curvatura y luego una parametrización cuyas isolíneas definen los cuadriláteros {miq}. Instant Meshes {instantmeshes} resuelve "
          "localmente los campos de orientación y de posición, lo que lo hace muy rápido; QuadriFlow {quadriflow} añade un paso de flujo de costo mínimo "
          "que reduce singularidades y garantiza robustez; y QuadWild {quadwild} traza líneas de rasgo y resuelve parches para respetar bordes afilados. "
          "Estos métodos no aprenden de datos y, por tanto, no reproducen convenciones de artista, como los bucles alrededor de ojos o articulaciones."),
    ("h4", "Generación 3D a partir de imágenes"),
    ("p", "Los modelos image-to-3D actuales siguen dos esquemas. En el esquema de reconstrucción, una red predice directamente una representación 3D "
          "(triplano o conjunto de gaussianas) a partir de una o varias vistas {lrm}; {instantmesh}. En el esquema generativo, un autocodificador "
          "variacional comprime las formas 3D en un espacio latente y un modelo de difusión {ddpm} o de flujo rectificado {flowmatching} aprende a generar "
          "latentes condicionados por la imagen {clay}; {trellis}; {triposg}. Para obtener la malla se evalúa un campo de distancia u ocupación en una "
          "rejilla y se extrae la isosuperficie con marching cubes {marchingcubes} o variantes. Esta extracción explica la densidad y la irregularidad "
          "de las mallas de salida: la conectividad se hereda de la rejilla, no del objeto."),
    ("h4", "Transformers autorregresivos y tokenización de mallas"),
    ("p", "Un transformer {vaswani} autorregresivo modela la probabilidad de una secuencia como producto de probabilidades condicionales, "
          "p(s) = ∏ p(sᵢ | s₁, …, sᵢ₋₁, c), donde c es la condición (nube de puntos, imagen o forma). Para aplicarlo a mallas, las caras se ordenan "
          "(por ejemplo, de abajo hacia arriba y por adyacencia), las coordenadas se cuantizan y cada cara se convierte en tokens. La serialización "
          "ingenua usa nueve tokens por triángulo; las tokenizaciones comprimidas reutilizan vértices compartidos {meshanythingv2}; {silksong}, índices "
          "por bloques {bpt} o un token por cara {face}, porque la longitud de secuencia determina el costo cuadrático de la atención. Las arquitecturas "
          "hourglass {hourglass} reducen ese costo agrupando tokens en niveles intermedios, y Meshtron {meshtron} demostró que permiten escalar a decenas "
          "de miles de caras. Para mallas mixtas, QuadGPT {quadgpt} añade a la tokenización la distinción entre triángulos y cuadriláteros."),
    ("h4", "Alineamiento por preferencias"),
    ("p", "El entrenamiento por máxima verosimilitud imita la distribución de los datos, pero no optimiza directamente propiedades deseadas como la "
          "ausencia de agujeros o la regularidad de la topología. La optimización directa de preferencias (DPO) {dpo} ajusta el modelo con pares de "
          "salidas preferida y no preferida para la misma entrada, sin entrenar un modelo de recompensa explícito, maximizando "
          "log σ(β[log πθ(y⁺|x)/πref(y⁺|x) − log πθ(y⁻|x)/πref(y⁻|x)]). En generación de mallas, las preferencias se construyen con evaluaciones "
          "humanas y métricas 3D {deepmesh}, con puntajes topológicos por cara {meshrft} o con recompensas específicas de quads {quadgpt}. Para ajustes "
          "con pocos recursos, la adaptación de bajo rango (LoRA) {lora} permite modificar un modelo grande entrenando una fracción de sus parámetros."),
    ("h4", "Métricas de evaluación"),
    ("p", "**Fidelidad geométrica.** Sean P y Q muestras de puntos sobre la malla de referencia y la generada. La distancia de Chamfer es "
          "CD(P, Q) = ½ [ (1/|P|) Σₚ min_q ‖p − q‖ + (1/|Q|) Σ_q minₚ ‖q − p‖ ]; la distancia de Hausdorff es el máximo de esas distancias mínimas; "
          "la consistencia de normales promedia |nₚ · n_q| entre puntos correspondientes; y el F-score a un umbral τ combina la precisión (puntos generados "
          "a menos de τ de la referencia) y la exhaustividad (puntos de referencia a menos de τ de la malla generada)."),
    ("p", "**Calidad topológica.** Se mide la proporción de cuadriláteros, la proporción de vértices interiores regulares (valencia 4) y el número de "
          "singularidades; el jacobiano escalado de cada cuadrilátero, igual a 1 para un cuadrado perfecto y negativo para caras invertidas; la "
          "validez manifold y watertight; y la razón de aristas de frontera (BER) y el Topology Score propuestos por {meshrft:n}. "
          "**Calidad percibida.** Se recoge con una evaluación ciega de artistas 3D en escala 1–5, cuya concordancia se mide con alfa de Krippendorff {krippendorff}."),
    ("h4", "Decisión multicriterio"),
    ("p", "El proceso de análisis jerárquico (AHP) {saaty} obtiene los pesos de criterios en conflicto a partir de comparaciones por pares en una escala "
          "de 1 a 9; el vector de pesos es el vector propio principal de la matriz de comparaciones y la consistencia de los juicios se verifica con la razón "
          "de consistencia (RC < 0,10). En esta investigación se usa para elegir la configuración de producción del artefacto ponderando calidad "
          "topológica, fidelidad geométrica, controlabilidad, latencia y costo computacional."),
    ("h4", "Modelo conceptual de la propuesta"),
    ("p", "La Figura 3 integra las bases teóricas en el artefacto propuesto: un modelo image-to-3D abierto genera la malla densa; el codificador de forma "
          "la resume en tokens latentes; el decodificador hourglass genera autorregresivamente una secuencia de caras triangulares y cuadriláteras bajo un "
          "presupuesto; y el ajuste por preferencias orienta la generación hacia topologías regulares y válidas."),
    ("fig", "fig_arquitectura_artefacto.png", "Modelo conceptual del artefacto QuadSmith", 6.3),
]

CAP3 = [
    ("h1", "CAPÍTULO III. METODOLOGÍA"),
    ("h3", "Tipo y diseño de investigación"),
    ("h4", "Enfoque"),
    ("p", "La investigación tiene enfoque cuantitativo porque el desempeño del artefacto se mide con indicadores numéricos objetivos (distancias "
          "geométricas, proporciones de caras y de vértices regulares, validez manifold, tiempo y memoria) y con puntuaciones en escala ordinal, y "
          "porque las hipótesis se contrastan con pruebas estadísticas cuyos umbrales se fijan antes de recoger los datos. La postura es "
          "pospositivista y falsacionista {popper}: cada hipótesis se formula de modo que una medición pueda refutarla. El juicio experto de "
          "artistas 3D se incorpora como evidencia intersubjetiva controlada, mediante evaluación ciega y medición de la concordancia entre evaluadores."),
    ("h4", "Metodología"),
    ("p", "La investigación adopta Design Science Research (DSR) como marco de diseño y desarrollo del artefacto {hevner}; {gregor}, con el "
          "proceso de seis actividades de {peffers:n}: identificar el problema, definir los objetivos de la solución, diseñar y desarrollar, demostrar, "
          "evaluar y comunicar. El artefacto tiene dos componentes: una instanciación (el modelo entrenado y su servicio) y un método (la tokenización "
          "BPT-Q y el ajuste por preferencias topológicas). Las siete directrices de {hevner:n} se aplican así: el diseño es un artefacto; el problema "
          "es relevante para la producción 3D; la evaluación usa métricas, pruebas estadísticas y artistas; las contribuciones son el modelo, el "
          "dataset y el protocolo abiertos; el rigor se apoya en líneas base reproducibles y semillas fijas; el diseño se refina por búsqueda "
          "(ablaciones de tokenización, presupuesto y recompensas); y los resultados se comunican en un artículo y un repositorio con DOI."),
    ("p", "Asimismo, la investigación se inscribe en el paradigma de la experimentación computacional: los métodos se ejecutan sobre los mismos "
          "objetos, con la misma normalización y el mismo presupuesto de caras, y se comparan de forma pareada por objeto {demsar}. Todo el cómputo "
          "pesado se ejecuta en contenedores de Modal con versiones de librerías fijadas, semillas registradas y puntos de control reanudables."),
    ("h4", "Tipo de investigación"),
    ("p", "La investigación es aplicada tecnológica, porque busca resolver un problema práctico, convertir las mallas densas de los generadores "
          "image-to-3D en mallas utilizables en producción, mediante la construcción de un artefacto. Su alcance es explicativo: no solo describe el "
          "desempeño de los métodos, sino que contrasta el efecto de componentes concretos del diseño (la tokenización quad y el ajuste por "
          "preferencias) sobre la calidad de la malla."),
    ("h4", "Diseño de investigación"),
    ("p", "La investigación articula dos niveles de diseño complementarios. Las proposiciones P1 y P2 siguen un diseño de artefacto DSR, con el "
          "ciclo iterativo de diseño, construcción y demostración, y se verifican por demostración funcional contra sus criterios de éxito (CE1 y "
          "CE2). Las hipótesis HE1, HE2 y HE3 siguen un diseño experimental computacional intra-sujeto, con medidas repetidas por objeto: cada "
          "objeto del conjunto de prueba es procesado por todos los métodos con el mismo presupuesto de caras, de modo que el objeto actúa como su "
          "propio control y las diferencias se atribuyen al método. HE3 añade un diseño de evaluación ciega con jueces expertos."),
    ("tab", "Factores, niveles y variables de respuesta del diseño experimental", ["Elemento", "Definición"], [
        ["Factor A: método", "QuadSmith completo; QuadSmith sin ajuste por preferencias; QEM {qem}; Instant Meshes {instantmeshes}; QuadriFlow "
                             "{quadriflow}; QuadWild-BiMDF {quadwild}; {bimdf}; MeshAnything V2 {meshanythingv2}; BPT {bpt}; DeepMesh {deepmesh}; "
                             "LATO.2 {lato2}; Tripo Smart Mesh (referencia comercial, solo en el estudio con artistas)."],
        ["Factor B: presupuesto de caras", "Número de caras de la malla del artista (presupuesto por objeto); en la evaluación final, además, "
                                           "1 000, 5 000 y 10 000 caras."],
        ["Factor C: origen de la malla densa", "Sintética S2 (campo de distancia y marching cubes) y real S1 (TRELLIS.2, Hunyuan3D 2.1 y TripoSG)."],
        ["Respuestas", "Fidelidad geométrica, calidad topológica, eficiencia y calidad percibida (sección 3.3)."],
        ["Control", "Mismas entradas, misma normalización a la caja envolvente, semillas fijas, mismo hardware para medir tiempos; las fallas se "
                    "registran como tales, sin reintentos con otros parámetros."],
    ], None, [1.8, 4.7]),
    ("h4", "Marco de evaluación FEDS"),
    ("p", "Para ordenar las evaluaciones del artefacto se usa el marco FEDS (Framework for Evaluation in Design Science) de {venable:n}. FEDS "
          "clasifica cada episodio de evaluación según dos dimensiones: su propósito funcional, formativo (mejorar el diseño durante su construcción) "
          "o sumativo (juzgar el artefacto terminado), y su paradigma, artificial (en laboratorio, con datos y métricas) o naturalista (con usuarios "
          "reales en su contexto). Con esas dimensiones el marco propone cuatro estrategias: rápida y simple, riesgo humano y efectividad, riesgo "
          "técnico y eficacia, y puramente técnica."),
    ("p", "Se elige la estrategia de **riesgo técnico y eficacia**, porque el riesgo principal del proyecto es técnico: que un transformer "
          "autorregresivo no logre generar mallas válidas y fieles. Esta estrategia empieza con evaluaciones formativas y artificiales, que son "
          "baratas y permiten corregir el diseño, y avanza hacia evaluaciones sumativas y, al final, naturalistas con artistas. La Tabla 3 lista los "
          "episodios previstos y su estado a la fecha de esta versión."),
    ("tab", "Episodios de evaluación según FEDS y su estado",
     ["Episodio", "Propósito / paradigma", "Qué se evalúa", "Estado"], [
         ["E0. Prueba del instrumento", "Formativo / artificial", "Que metricas_malla.py reproduzca valores analíticos en una esfera de quads", "Hecho"],
         ["E1. Piloto de datos y entrenamiento", "Formativo / artificial", "Que el pipeline de datos y el entrenamiento funcionen de extremo a extremo (89 pares)", "Hecho"],
         ["E2. Líneas base", "Sumativo / artificial", "Seis métodos abiertos sin entrenamiento sobre el conjunto de prueba", "Hecho"],
         ["E3. Fase 1 y prueba de muestreo", "Formativo / artificial", "Generación libre del modelo ajustado y efecto de la temperatura y del bloqueo de repeticiones", "Hecho (resultado negativo)"],
         ["E4. Comparación principal y ablaciones", "Sumativo / artificial", "HE1 y HE2 con pruebas pareadas", "Pendiente"],
         ["E5. Demostración del artefacto", "Sumativo / artificial", "P2: API y complemento de Blender con salidas reales", "Pendiente"],
         ["E6. Estudio ciego con artistas", "Sumativo / naturalista", "HE3: calidad percibida frente a Tripo Smart Mesh", "Pendiente"],
     ], "Un resultado negativo en un episodio formativo no invalida el diseño: indica qué componente debe cambiarse antes del episodio sumativo.",
     [1.6, 1.3, 2.6, 1.0]),
    ("h4", "Trazabilidad metodológica"),
    ("p", "La Tabla 4 relaciona las actividades de DSR con los episodios FEDS y con la evidencia que produce cada una, y la Tabla 5 relaciona cada "
          "proposición o hipótesis con su experimento, sus variables y su criterio de decisión."),
    ("tab", "Trazabilidad metodológica DSR–FEDS", ["Actividad DSR (Peffers et al.)", "Episodio FEDS", "Evidencia"], [
        ["1. Identificar el problema", "—", "Situación problemática y revisión de antecedentes (capítulos I y II)"],
        ["2. Definir los objetivos de la solución", "—", "Objetivos, proposiciones e hipótesis con criterios fijados de antemano"],
        ["3. Diseñar y desarrollar", "E0, E1, E3", "Dataset, tokenización BPT-Q, modelo de 852 M de parámetros y ajuste fino"],
        ["4. Demostrar", "E5", "Artefacto desplegado (API y complemento de Blender)"],
        ["5. Evaluar", "E2, E4, E6", "Métricas, pruebas estadísticas y estudio con artistas"],
        ["6. Comunicar", "—", "Tesis, artículo y repositorio con código, pesos y dataset"],
    ], None, [2.2, 1.2, 3.1]),
    ("tab", "Trazabilidad metodológica de la experimentación computacional", ["Proposición / hipótesis", "Experimento", "Variables", "Criterio de decisión"], [
        ["P1", "Construcción del dataset", "Tamaño, proporción de quads, fuga entre particiones", "CE1 (≥ 50 000 pares, quads ≥ 0,80, sin fuga)"],
        ["HE1", "E4: QuadSmith frente a QuadSmith sin ajuste por preferencias", "Topology Score, razón de aristas de frontera", "Wilcoxon, p < 0,05"],
        ["HE2", "E4: QuadSmith frente a QuadriFlow con igual presupuesto", "% vértices regulares; Chamfer L1", "Friedman y Wilcoxon-Holm, p < 0,05; IC 95 % de la razón de medianas < 1,10"],
        ["P2", "E5: demostración del artefacto", "Validez de la malla y métricas devueltas", "CE2 (salida válida para los tres generadores)"],
        ["HE3", "E6: estudio ciego con artistas", "Puntuación 1–5", "IC 95 % de la diferencia de medias > −0,5"],
        ["HG", "Síntesis de E4 y E6", "Calidad topológica y fidelidad geométrica", "Se acepta si se aceptan HE2 y, al menos, HE1 o HE3"],
    ], None, [1.0, 1.9, 1.8, 1.8]),
    ("h3", "Identificación de variables"),
    ("p", "Se define como variable una propiedad del objeto procesado que puede tomar distintos valores y medirse {demsar}. La variable "
          "independiente es el **método de retopología**, categórica, con los niveles del factor A. Las variables dependientes son cuatro: "
          "**fidelidad geométrica** (VD1), cuánto se parece la forma de la malla generada a la del artista; **calidad topológica** (VD2), cuánto se "
          "acerca su estructura a las convenciones de producción; **eficiencia** (VD3), el costo de obtenerla; y **calidad percibida** (VD4), el "
          "juicio de artistas 3D. Se controlan el presupuesto de caras, el origen de la malla densa, la normalización y la semilla."),
    ("p", "Para la proposición P1 la variable es instrumental: el **conjunto de datos**, medido por su tamaño, la proporción de quads recuperada y "
          "la ausencia de fuga entre particiones."),
    ("h3", "Operacionalización de variables"),
    ("tab", "Operacionalización de variables", ["Variable", "Dimensión", "Indicador", "Escala / instrumento"], [
        ["VI. Método de retopología", "Familia del método", "Clásico, neuronal de triángulos, neuronal quad, comercial", "Nominal / protocolo experimental"],
        ["VD1. Fidelidad geométrica", "Distancia", "Chamfer L1, Hausdorff", "Razón / metricas_malla.py"],
        ["", "Superficie", "Consistencia de normales, F-score a τ = 0,01", "Razón / metricas_malla.py"],
        ["VD2. Calidad topológica", "Tipo de cara", "Proporción de quads, triángulos y n-gonos", "Razón / metricas_malla.py"],
        ["", "Regularidad", "% vértices de valencia 4, n.º de singularidades, jacobiano escalado", "Razón / metricas_malla.py"],
        ["", "Validez", "Manifold, cerrada, razón de aristas de frontera, Topology Score {meshrft}", "Nominal y razón / metricas_malla.py"],
        ["VD3. Eficiencia", "Costo", "Caras resultantes, tiempo (s), memoria de GPU (GB), longitud de secuencia", "Razón / registro de inferencia"],
        ["VD4. Calidad percibida", "Juicio experto", "Puntuación de flujo de aristas, densidad y usabilidad", "Ordinal 1–5 / formulario ciego"],
        ["Variable instrumental (P1)", "Conjunto de datos", "N.º de pares, proporción de quads recuperada, casi-duplicados entre particiones", "Razón / registro del pipeline"],
    ], None, [1.6, 1.2, 2.3, 1.4]),
    ("h3", "Matriz de consistencia"),
    ("p", "La Tabla 7 muestra la matriz de consistencia, que alinea cada problema con su objetivo, su proposición o hipótesis, sus variables y su método."),
    ("tab", "Matriz de consistencia", ["Problema", "Objetivo", "Proposición / hipótesis", "Variables", "Método"], [
        ["PG. ¿En qué medida un modelo abierto basado en transformers autorregresivos puede convertir las mallas densas de los generadores "
         "image-to-3D en mallas quad-dominantes comparables a las soluciones cerradas?",
         "OG. Desarrollar y evaluar un modelo abierto de retopología quad-dominante con ajuste por preferencias topológicas.",
         "HG. Calidad topológica significativamente superior a la de los métodos abiertos sin pérdida significativa de fidelidad.",
         "VI; VD1–VD4", "DSR + experimentación computacional pareada"],
        ["PE1. ¿Cómo construir un dataset abierto de pares que represente los errores de los generadores?",
         "OE1. Construir y documentar el dataset.", "P1 / CE1", "Variable instrumental", "Pipeline de filtrado, recuperación de quads y síntesis S1/S2"],
        ["PE2. ¿Qué efecto tienen la tokenización tri/quad y el ajuste por preferencias?",
         "OE2. Diseñar la tokenización y entrenar el modelo.", "HE1", "VD2", "Ablación con y sin DPO; Wilcoxon"],
        ["PE3. ¿Cómo se compara el modelo con los métodos clásicos y neuronales abiertos?",
         "OE3. Evaluar el modelo frente a las líneas base.", "HE2", "VI; VD1; VD2; VD3", "Friedman, Wilcoxon-Holm, McNemar, bootstrap"],
        ["PE4. ¿Es la calidad percibida del artefacto comparable a la de Tripo Smart Mesh?",
         "OE4. Integrar el artefacto y evaluarlo con artistas; elegir la configuración con AHP.", "P2 / CE2; HE3", "VD4", "Demostración; estudio ciego; AHP"],
    ], None, [1.6, 1.4, 1.4, 0.9, 1.2]),
    ("h3", "Unidad de análisis"),
    ("p", "La unidad de análisis es un **objeto 3D procesado por un método de retopología con un presupuesto de caras**: el par formado por la malla "
          "densa de entrada y la malla resultante, comparada con la malla del artista del mismo objeto. En el estudio perceptual, la unidad es la "
          "calificación que un artista asigna a una malla."),
    ("h3", "Población de estudio"),
    ("p", "La población son los objetos 3D creados por artistas, con licencia que permite obras derivadas (CC0, CC BY o CC BY-SA), disponibles en "
          "Objaverse {objaverse}, y las mallas densas que los generadores image-to-3D abiertos producen a partir de ellos. El marco muestral usado "
          "hasta ahora son 10 de los 160 fragmentos de metadatos de Objaverse (50 000 objetos), de los que 23 414 cumplieron los filtros de licencia, "
          "tamaño y formato y 6 770 se aceptaron como pares válidos (manifold y con al menos 80 % de quads recuperados)."),
    ("h3", "Tamaño de muestra"),
    ("p", "El tamaño de la muestra de prueba se calculó para una prueba t pareada bilateral con potencia de 0,80, dividido entre la eficiencia "
          "relativa asintótica conservadora de la prueba de Wilcoxon (0,864) y con corrección de Bonferroni para seis comparaciones (Tabla 8)."),
    ("tab", "Objetos de prueba necesarios según el tamaño del efecto", ["Tamaño de efecto d", "α = 0,05", "α = 0,05/6"], [
        ["0,3 (pequeño)", "104", "160"],
        ["0,5 (mediano)", "39", "61"],
        ["0,8 (grande)", "17", "26"],
    ], "Cálculo con el script codigo/tamano_muestra.py.", [2.0, 1.5, 1.5]),
    ("p", "En consecuencia, la evaluación final usará 200 objetos, suficientes para detectar un efecto pequeño con corrección por comparaciones "
          "múltiples. La partición de prueba del dataset actual tiene 278 objetos; por costo, los métodos neuronales se ejecutaron hasta ahora sobre "
          "una submuestra fija de 50, y las comparaciones entre todos los métodos se hicieron sobre los 40 objetos con salida válida de todos, que "
          "solo alcanzan para efectos grandes. El estudio perceptual usará 30 objetos y al menos 8 artistas 3D."),
    ("h3", "Selección de muestras"),
    ("p", "La selección del conjunto de prueba es **probabilística estratificada**: los pares se reparten en entrenamiento, validación y prueba "
          "(5 213, 274 y 278) de forma aleatoria por objeto y por categoría, con semilla fija, y los casi-duplicados se agrupan para que ningún objeto "
          "aparezca en más de una partición. Las submuestras de prueba se extraen al azar con semilla 0. Para la evaluación externa se usarán Toys4K "
          "{toys4k} y Google Scanned Objects {gso}, que no participan en el entrenamiento. La selección de los artistas es **no probabilística "
          "intencional**: se invitará a modeladores 3D con experiencia en retopología para producción."),
    ("h3", "Técnicas de recolección de datos"),
    ("p", "La recolección de datos emplea las técnicas de la Tabla 9."),
    ("tab", "Técnicas e instrumentos de recolección de datos", ["Técnica", "Instrumento", "Variable", "Estado"], [
        ["Análisis documental", "Protocolo de revisión sistemática PRISMA {prisma}", "Antecedentes", "Hecho"],
        ["Extracción automática de datos", "Pipeline de descarga y filtrado de Objaverse con registro de licencias y fechas", "Variable instrumental", "Hecho (10 fragmentos)"],
        ["Medición automática", "metricas_malla.py: Chamfer, Hausdorff, normales, F-score, quads, valencia, jacobiano, manifold", "VD1, VD2", "Verificado (E0)"],
        ["Registro de entrenamiento e inferencia", "Registros de pérdida, acierto por token, tiempo y memoria de GPU", "VD3", "En uso"],
        ["Evaluación experta ciega", "Formulario web con orden aleatorio y métodos anonimizados, escala 1–5", "VD4", "Pendiente"],
        ["Juicio para AHP", "Matriz de comparaciones por pares de Saaty {saaty}", "Configuración del artefacto", "Pesos preliminares"],
    ], None, [1.6, 2.6, 1.1, 1.2]),
    ("h3", "Análisis e interpretación de información"),
    ("p", "Para cada métrica se calcularán la mediana y el rango intercuartílico por método. La normalidad de las diferencias pareadas se evaluará "
          "con la prueba de Shapiro-Wilk {shapiro}; como las distancias geométricas suelen ser asimétricas, las pruebas principales son no paramétricas, "
          "como recomienda {demsar:n} para comparar métodos sobre múltiples conjuntos."),
    ("bul", [
        "**Dos métodos (HE1):** prueba de Wilcoxon de rangos con signo {wilcoxon}.",
        "**Varios métodos (HE2):** prueba de Friedman {friedman} y comparaciones post hoc de Wilcoxon con corrección de Holm {holm}.",
        "**No inferioridad en Chamfer (HE2):** intervalo de confianza al 95 % por bootstrap {bootstrap} de la razón de medianas frente a QuadriFlow.",
        "**Indicadores binarios (manifold, cerrada):** prueba de McNemar pareada.",
        "**Calidad percibida (HE3):** intervalo de confianza al 95 % de la diferencia de medias frente a Tripo Smart Mesh; concordancia entre "
        "artistas con alfa de Krippendorff {krippendorff}, aceptable si α ≥ 0,667.",
        "**Tamaño del efecto:** delta de Cliff {cliff}.",
        "**Configuración de producción:** proceso de análisis jerárquico {saaty} con razón de consistencia menor que 0,10.",
    ]),
    ("p", "El nivel de significancia es 0,05 en todas las pruebas, fijado antes de ver los datos. Las fallas de un método (sin salida o malla vacía) "
          "se cuentan como fallas y se reportan aparte, sin reemplazarlas. Los resultados de los episodios formativos (E0 a E3) se interpretan como "
          "evidencia para mejorar el diseño y no se usan para contrastar las hipótesis."),
]


def escribir(w, bloques):
    for b in bloques:
        if b[0] == "h1":
            w.doc.add_paragraph(b[1], style="Heading 1").paragraph_format.page_break_before = True
        elif b[0] == "h3":
            w.heading(b[1], "Heading 3")
        elif b[0] == "h4":
            w.heading(b[1], "Heading 4")
        else:
            w.bloques([b])


def numerar_capitulo(doc, titulo_capitulo, numero):
    """Reinicia la numeración de títulos (n.1, n.1.1) desde el capítulo indicado.

    La lista de títulos de la plantilla no está ligada a «Título 1», así que el contador del
    nivel 0 nunca avanza; se clona la lista con el nivel 0 empezando en `numero`.
    """
    num_el = doc.part.numbering_part.element
    estilo_id = doc.styles["Heading 3"].element.pPr.find(qn("w:numPr")).find(qn("w:numId")).get(qn("w:val"))
    base = next(x for x in num_el.findall(qn("w:num")) if x.get(qn("w:numId")) == estilo_id)
    nuevo = copy.deepcopy(base)
    nuevo_id = str(max(int(x.get(qn("w:numId"))) for x in num_el.findall(qn("w:num"))) + 1)
    nuevo.set(qn("w:numId"), nuevo_id)
    # El nivel 0 nunca se usa, así que Word muestra siempre 1 en %1: se fija el número del
    # capítulo en el texto del nivel y se reinician los contadores con startOverride.
    for ov in nuevo.findall(qn("w:lvlOverride")):
        lvl = ov.find(qn("w:lvl"))
        texto = lvl.find(qn("w:lvlText"))
        texto.set(qn("w:val"), texto.get(qn("w:val")).replace("%1", str(numero)))
        so = ov.find(qn("w:startOverride"))
        if so is None:
            so = OxmlElement("w:startOverride")
            ov.insert(0, so)
        so.set(qn("w:val"), "1")
    num_el.append(nuevo)
    activo = False
    for p in doc.paragraphs:
        if p.style.name == "Heading 1":
            activo = p.text.startswith(titulo_capitulo)
        elif activo and p.style.name in ("Heading 3", "Heading 4"):
            numpr = OxmlElement("w:numPr")
            ilvl = OxmlElement("w:ilvl")
            ilvl.set(qn("w:val"), "1" if p.style.name == "Heading 3" else "2")
            nid = OxmlElement("w:numId")
            nid.set(qn("w:val"), nuevo_id)
            numpr.append(ilvl)
            numpr.append(nid)
            p._p.get_or_add_pPr().append(numpr)


def main():
    doc, h_res, h_abs = preparar_plantilla()
    insertar_despues(h_res, doc, RESUMEN)
    insertar_despues(h_abs, doc, ABSTRACT)
    w = EscritorTesis(doc)
    escribir(w, CAP1)
    escribir(w, CAP2)
    escribir(w, CAP3)
    w.referencias("REFERENCIAS BIBLIOGRÁFICAS", "Heading 1")
    numerar_capitulo(doc, "CAPÍTULO II", 2)
    numerar_capitulo(doc, "CAPÍTULO III", 3)
    for p in doc.paragraphs:
        if p.text == "REFERENCIAS BIBLIOGRÁFICAS":
            p.paragraph_format.page_break_before = True
    doc.save(SALIDA)
    print("tablas", w.n_tab, "figuras", w.n_fig, "referencias", len(w.usadas))


if __name__ == "__main__":
    main()
