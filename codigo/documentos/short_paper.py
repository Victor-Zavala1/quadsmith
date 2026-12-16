# -*- coding: utf-8 -*-
"""Short paper de avance de tesis: capítulos 1 y 2 condensados con los avances verificados del proyecto.

Las cifras provienen de los laboratorios 7, 8, 9 y 13 (dataset, tokenización BPT-Q, líneas base y
fase 1 de entrenamiento y primera generación de mallas de prueba).
"""
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

import docgen

SALIDA = r"D:\Master\Seminario de Inv\text to 3D retopo\Short_Paper_Avance_Tesis_QuadSmith.docx"
TITULO = ("QuadSmith: hacia un modelo abierto de retopología quad-dominante para mallas 3D generadas a partir de imágenes "
          "mediante transformers autorregresivos")
AUTOR = "Victor Leandro Zavala Culis"
AFILIACION = "Universidad Nacional Mayor de San Marcos · Avance de tesis · Noviembre de 2026"

RESUMEN = (
    "Los modelos abiertos de generación 3D a partir de imágenes producen geometría detallada, pero sus mallas son triangulaciones densas e "
    "irregulares que no pueden animarse ni usarse en tiempo real sin una retopología manual. Las herramientas que automatizan este paso, como "
    "Tripo Smart Mesh, son cerradas. Este avance de tesis presenta el problema, los objetivos y el marco teórico de QuadSmith, un modelo abierto "
    "que convierte la malla densa en una malla quad-dominante mediante un transformer autorregresivo condicionado por una nube de puntos. Como "
    "evidencia preliminar se reporta: (1) un conjunto de 6 770 pares malla densa–malla de artista construido a partir de Objaverse; (2) BPT-Q, una "
    "tokenización propia que extiende BPT a cuadriláteros y codifica sin pérdida el 100 % de las mallas; (3) la comparación sin entrenamiento de "
    "seis líneas base, ninguna de las cuales reúne fidelidad geométrica, presupuesto de caras y topología de artista; y (4) el ajuste fino completo "
    "del modelo (fase 1), en el que la pérdida de validación desciende de 11,23 a 1,17 nats por token y el acierto de token llega al 77 %. La "
    "generación libre aún falla: en 32 objetos de prueba el modelo cae en bucles de repetición (F-score mediano 0,03 frente a 0,84 de "
    "QEM) y solo 2 secuencias terminan. Los bucles empiezan pronto (token 261 en la mediana) y no los causa la ventana deslizante; subir la "
    "temperatura de muestreo a 1,0 eleva el F-score mediano de 0,03 a 0,12 en 16 objetos, insuficiente, lo que orienta la siguiente etapa "
    "hacia más datos, detención temprana y el ajuste por preferencias."
)
CLAVES = "retopología, malla quad-dominante, generación de mallas, image-to-3D, transformer autorregresivo, tokenización de mallas."

CUERPO = [
    ("h1", "CAPÍTULO 1: INTRODUCCIÓN"),
    ("h2", "1.1. Situación Problemática"),
    ("p", "La creación de contenido 3D es un cuello de botella en videojuegos, animación, comercio electrónico y realidad extendida. Una parte "
          "considerable del trabajo de modelado es la retopología: reconstruir la malla con polígonos limpios, bucles de aristas que sigan la forma "
          "y una densidad adecuada para deformarse, texturizarse y renderizarse en tiempo real {botsch}; {bommes2013}."),
    ("p", "Entre 2023 y 2026, los modelos de imagen a 3D pasaron de la reconstrucción con triplanos {lrm}; {instantmesh} a la difusión y el flujo "
          "rectificado sobre latentes 3D {clay}; {trellis}; {hunyuan20}; {triposg}, y muchos se publican con pesos abiertos {trellis2}; {hunyuan21}. "
          "Todos extraen la superficie de un campo implícito mediante marching cubes {marchingcubes}. El resultado son cientos de miles de "
          "triángulos irregulares, sin bucles de aristas y con vértices de valencia arbitraria (Figura 1). La simplificación por colapso de aristas "
          "{qem} reduce caras sin crear estructura, y los remalladores quad clásicos {instantmeshes}; {quadriflow}; {quadwild} ignoran las "
          "convenciones de los artistas."),
    ("fig", "fig_dataset_muestra.png", "Pares del dataset construido: entrada densa sintetizada (arriba) y malla de artista quad-dominante (abajo)", 6.2,
     "Elaboración propia a partir de objetos de Objaverse {objaverse}."),
    ("p", "En la práctica, los artistas recurren a herramientas de remallado automático. Blender ofrece un modo por vóxeles, que produce "
          "una topología uniforme pero sin flujo de aristas, y un modo quad basado en QuadriFlow {blenderremesh}; {quadriflow}. El complemento "
          "libre QRemeshify {qremeshify} integra en Blender QuadWild con el solver Bi-MDF {quadwild}; {bimdf}, y las herramientas comerciales "
          "Quad Remesher {quadremesher} y ZRemesher {zremesher} son el estándar de la industria. Las libres se basan en campos de orientación y "
          "optimización geométrica, no aprenden convenciones de artista y, según el propio manual de Blender, su modo quad no corrige la "
          "geometría que se autointersecta, frecuente en las salidas de los generadores; las comerciales son cerradas y de pago."),
    ("p", "La industria empezó a cerrar esta brecha con productos propietarios. Tripo AI lanzó Smart Mesh P2.0 en septiembre de 2026, con mallas quad "
          "de 500 a 25 000 caras {digitalproduction}; {tripodocs}, y Tencent presentó Hunyuan3D-PolyGen {polygennews}. Ninguno publica pesos ni "
          "datos de entrenamiento. La investigación abierta avanzó con transformers autorregresivos que generan mallas como secuencias de tokens "
          "{meshgpt}; {meshanything}; {bpt}; {meshtron}; {deepmesh}, pero casi todos producen solo triángulos. Los primeros modelos con quads nativos "
          "{quadgpt}; {quadlink}; {qmagic} no publican pesos o se entrenan con nubes de puntos limpias muestreadas de mallas de artista, no con las "
          "salidas ruidosas de los generadores. En julio de 2026 se publicó LATO.2 {lato2}, un generador abierto (licencia MIT) que reconstruye la malla en dos flujos latentes, uno de vértices y otro de conectividad, con un número de vértices controlable entre 200 y 5 000; supera en fidelidad a BPT y DeepMesh, pero su evaluación se limita a distancias y normales, sin medir la proporción de cuadriláteros ni la regularidad topológica, y no usa salidas de generadores image-to-3D como entrada. "),
    ("p", "Una evaluación preliminar realizada en este avance confirma la brecha. Se compararon, sin entrenamiento, seis métodos abiertos sobre los "
          "40 objetos del conjunto de prueba con salida válida de todos, midiendo cada resultado frente a la malla del artista (Tabla 1). QEM es fiel, "
          "pero solo produce triángulos irregulares. Los remalladores quad clásicos logran cuadriláteros regulares: QuadriFlow, el algoritmo del modo "
          "quad de Blender, produce mallas manifold con valencia regular, pero con menor fidelidad; QuadWild-BiMDF, el de QRemeshify, es tan fiel como "
          "QEM, pero sin control del número de caras genera muchas más que el artista (una mediana de 6,4 veces por objeto) y quads de peor forma. Los generadores neuronales "
          "MeshAnything V2 y BPT producen solo triángulos y casi nunca mallas manifold. Ninguno reúne fidelidad, presupuesto de caras y topología de "
          "artista a la vez, y estas métricas tampoco miden el flujo de aristas, que exigirá la evaluación con artistas. En el Perú, además, los "
          "equipos de producción 3D son pequeños y tienen poco acceso a herramientas comerciales, y la búsqueda en repositorios nacionales no "
          "encontró investigaciones sobre retopología automática."),
    ("tab", "Evaluación preliminar de métodos abiertos de retopología sin entrenamiento (40 objetos de prueba, medianas)",
     ["Método", "F-score@0,01 ↑", "Chamfer L1 ↓", "Caras", "Prop. de quads", "Vért. valencia 4", "Jacobiano esc.", "Manifold"], [
         ["Malla del artista (referencia)", "—", "—", "3 236", "0,88", "0,91", "0,97", "77,5 %"],
         ["QEM {qem}", "0,87", "0,0064", "6 128", "0,00", "0,08", "—", "100 %"],
         ["Instant Meshes {instantmeshes}", "0,78", "0,0069", "2 482", "1,00", "0,92", "0,93", "47,5 %"],
         ["QuadriFlow {quadriflow}", "0,78", "0,0068", "3 114", "1,00", "0,96", "0,95", "100 %"],
         ["QuadWild-BiMDF {bimdf}", "0,87", "0,0062", "31 526", "1,00", "0,88", "0,73", "87,5 %"],
         ["MeshAnything V2 {meshanythingv2}", "0,82", "0,0092", "1 481", "0,00", "0,04", "—", "7,5 %"],
         ["BPT {bpt}", "0,23", "0,0482", "2 752", "0,00", "0,03", "—", "7,5 %"],
     ], "Elaboración propia. Presupuesto: las caras del artista (QEM recibe sus triángulos). Cada malla se normaliza a su caja envolvente; las "
        "métricas se definen en la sección 2.3.6. QuadWild no admite un número de caras: se recalibró su escala una vez, sin alcanzarlo, y su "
        "entrada se redujo antes a 50 000 triángulos con QEM. BPT no terminó la secuencia antes de 10 000 tokens en el 76 % de los casos.",
     [1.7, 0.7, 0.7, 0.6, 0.6, 0.7, 0.7, 0.7]),
    ("p", "La situación problemática es, por tanto, la falta de un método abierto, reproducible y evaluado con rigor que convierta las mallas densas "
          "de los generadores image-to-3D en mallas quad-dominantes utilizables en producción, evaluado con métricas topológicas y no solo geométricas."),

    ("h2", "1.2. Formulación del Problema"),
    ("h3", "Problema general"),
    ("p", "¿En qué medida un modelo abierto de retopología basado en transformers autorregresivos puede convertir las mallas densas generadas por "
          "modelos image-to-3D en mallas quad-dominantes de baja poligonización con una calidad comparable a la de las soluciones comerciales cerradas?"),
    ("h3", "Problemas específicos"),
    ("num", [
        "PE1. ¿Cómo construir un conjunto de datos abierto de pares (malla densa, malla de artista quad-dominante) que represente los errores de los generadores image-to-3D?",
        "PE2. ¿Cómo representar como secuencia de tokens una malla mixta de triángulos y cuadriláteros sin perder fidelidad ni alargar la secuencia, y qué efecto tiene el ajuste por preferencias topológicas?",
        "PE3. ¿Cómo se compara el modelo propuesto con los remalladores clásicos y los generadores neuronales abiertos en fidelidad geométrica y calidad topológica?",
        "PE4. ¿Es la calidad percibida por artistas 3D comparable a la de Tripo Smart Mesh?",
    ]),

    ("h2", "1.4. Justificación teórica"),
    ("p", "La investigación aporta a la teoría de la generación de mallas en tres aspectos. Primero, extiende la formulación de la retopología como "
          "generación condicionada {meshanything} de los triángulos a la topología quad-dominante. Para ello propone BPT-Q, una extensión de la "
          "tokenización por bloques y parches {bpt} que marca el vértice opuesto de cada cuadrilátero con un rango propio de tokens, de modo que la "
          "marca no alarga la secuencia. En 89 mallas del piloto, a la misma resolución de 7 bits, BPT-Q produce secuencias 19 % más cortas que BPT."
          "Segundo, muestra que la resolución de cuantización es una decisión teórica, no solo técnica: con los 7 bits de BPT se pierde una mediana "
          "de 24,4 % de las caras de las mallas de artista del dataset, y con 9 bits la pérdida baja a 1,8 %, a costa de un vocabulario de 73 729 "
          "tokens y secuencias 60 % más largas. Tercero, estudia si las recompensas topológicas explícitas (proporción de quads, regularidad de "
          "valencia, aristas de frontera) son señal suficiente para la optimización directa de preferencias {dpo}, que hasta ahora se ha aplicado "
          "con puntajes humanos o métricas de triángulos {deepmesh}; {meshrft}, y analiza la brecha entre las entradas limpias y las salidas "
          "reales de los generadores {rawobs}. Desde la Ciencia del Diseño, el estudio aporta un artefacto y principios de diseño evaluados "
          "empíricamente {gregorjones}."),

    ("h2", "1.5. Justificación práctica"),
    ("p", "Un modelo abierto de retopología reduce el tiempo y el costo de llevar un activo generado por IA a producción, y elimina la dependencia "
          "de servicios de pago por crédito. Al publicar código, pesos y dataset con licencias claras, permite que estudios independientes, "
          "universidades y desarrolladores peruanos adapten la herramienta a sus estilos, por ejemplo mallas low-poly para móviles o personajes "
          "para animación. El costo de cómputo es acotado: el ajuste fino completo se ejecutó en una sola GPU H100 en la nube en 16 horas, "
          "por unos USD 78. Su integración prevista en Blender y en "
          "una API facilita la adopción, y el protocolo de evaluación con métricas topológicas y pruebas estadísticas sirve como referencia "
          "para comparar métodos futuros."),

    ("h2", "1.6. Objetivos"),
    ("h3", "1.6.1. Objetivo general"),
    ("p", "Desarrollar y evaluar un modelo abierto de retopología quad-dominante, basado en un transformer autorregresivo con ajuste por "
          "preferencias topológicas, que convierta las mallas densas generadas por modelos image-to-3D en mallas de baja poligonización "
          "utilizables en producción."),
    ("h3", "1.6.2. Objetivos específicos"),
    ("num", [
        "OE1. Construir y documentar un conjunto de datos abierto de pares (malla densa, malla de artista quad-dominante) a partir de Objaverse y de salidas de modelos image-to-3D. Avance: 6 770 pares con entradas densas sintetizadas y particiones por forma.",
        "OE2. Diseñar una tokenización unificada de triángulos y cuadriláteros y entrenar el modelo mediante ajuste fino desde BPT y optimización directa de preferencias con recompensas topológicas. Avance: BPT-Q a 9 bits implementado y verificado; ajuste fino (fase 1) completado; DPO pendiente.",
        "OE3. Evaluar el modelo frente a remalladores clásicos y generadores neuronales abiertos mediante métricas de fidelidad geométrica y calidad topológica, con pruebas estadísticas pareadas. Avance: seis líneas base evaluadas; primera evaluación de QuadSmith en 32 objetos, con resultado negativo, y prueba de cuatro configuraciones de muestreo en 16 objetos (mejor: temperatura 1,0, F-score mediano 0,12).",
        "OE4. Integrar el modelo en un artefacto desplegable (API y complemento de Blender) y evaluar su calidad percibida frente a Tripo Smart Mesh con artistas 3D. Pendiente.",
    ]),

    ("h1", "CAPÍTULO 2: MARCO TEÓRICO"),
    ("h2", "2.1. Marco Filosófico o epistemológico de la investigación"),
    ("p", "La investigación se inscribe en las ciencias de lo artificial de {simon:n}, orientadas a concebir artefactos que cumplan un propósito y "
          "no solo a describir fenómenos. Se adopta Design Science Research {hevner}; {gregor} con el proceso de seis actividades de {peffers:n} "
          "(Figura 2): identificar el problema, definir objetivos, diseñar y desarrollar, demostrar, evaluar y comunicar. El conocimiento producido "
          "tiene dos niveles: la instanciación (el modelo entrenado) y los principios de diseño que explican su funcionamiento, como la "
          "tokenización quad y las recompensas topológicas, que constituyen una teoría de diseño {gregorjones}. La evaluación sigue una postura "
          "pospositivista y falsacionista {popper}: las hipótesis se contrastan con mediciones objetivas y pruebas estadísticas con significancia "
          "fijada de antemano, y el juicio de artistas se incorpora como evidencia intersubjetiva controlada, con evaluación ciega y concordancia "
          "entre evaluadores {krippendorff}."),
    ("fig", "fig_ciclo_dsr.png", "Actividades de Design Science Research aplicadas a la investigación", 5.6, None),

    ("h2", "2.2. Antecedentes de investigación"),
    ("p", "**Generación 3D a partir de imágenes.** LRM {lrm}, TripoSR {triposr} e InstantMesh {instantmesh} predicen campos neurales desde una "
          "imagen; CLAY {clay}, 3DShape2VecSet {vecset}, TRELLIS {trellis}, Hunyuan3D 2.0 {hunyuan20} y TripoSG {triposg} aprenden latentes 3D "
          "nativos y escalan la difusión a millones de objetos. En todos los casos la salida final es una malla densa sin estructura de artista."),
    ("p", "**Mallas tipo artista con modelos autorregresivos.** PolyGen {polygen} y MeshGPT {meshgpt} generan mallas como secuencias. MeshAnything "
          "{meshanything} planteó la retopología como generación condicionada (≤ 800 caras) y MeshAnything V2 {meshanythingv2} llegó a 1 600 "
          "caras. BPT {bpt} redujo la secuencia cerca de 75 % con índices por bloques y parches y superó las 8 000 caras; Meshtron {meshtron} "
          "alcanzó 64 000 caras con una arquitectura hourglass y entrenamiento por ventanas truncadas. DeepMesh {deepmesh} y Mesh-RFT {meshrft} "
          "introdujeron el alineamiento por preferencias. Otra línea abandona la decodificación secuencial con modelos de flujo {meshflow}; {polyflow}: "
          "LATO.2 {lato2} factoriza la generación en un flujo de vértices y otro de topología y, con nubes de puntos como condición, reporta una "
          "distancia de Chamfer L1 de 0,0596 frente a 0,0862 de BPT y 0,0765 de DeepMesh, aunque sin métricas de calidad topológica."),
    ("p", "**Topología quad.** Los métodos clásicos se basan en campos de cruz {miq}; {bommes2013}: Instant Meshes {instantmeshes}, QuadriFlow "
          "{quadriflow} y QuadWild {quadwild}. Entre los neuronales, Point2Quad {point2quad} selecciona caras candidatas, QuadGPT {quadgpt} es el "
          "primer modelo autorregresivo quad-dominante extremo a extremo, QuadLink {quadlink} propone un operador Tri-to-Quad y Q-MAGIC {qmagic} "
          "genera mallas solo de quads. {rawobs:n} abordan entradas ruidosas, aunque producen solo triángulos. La Tabla 2 resume los más cercanos."),
    ("tab", "Síntesis de los antecedentes internacionales más cercanos",
     ["Autor (año)", "Entrada → salida", "Aporte", "Límite frente a esta tesis"], [
         ["{meshanything:n}", "Forma → triángulos", "Retopología como generación", "≤ 800 caras; solo triángulos"],
         ["{bpt:n}", "Nube/imagen → triángulos", "Tokenización por bloques y parches", "Solo triángulos; 7 bits"],
         ["{meshtron:n}", "Nube → triángulos", "64 000 caras; ventanas truncadas", "Solo triángulos"],
         ["{deepmesh:n}", "Nube/imagen → triángulos", "DPO para mallas", "Solo triángulos"],
         ["{lato2:n}", "Nube/imagen → malla (200–5 000 vértices)", "Flujo de vértices + flujo de topología", "Sin métricas topológicas ni entradas image-to-3D"],
         ["{quadgpt:n}", "Nube → quad-dominante", "Quad nativo + tDPO", "Pesos no publicados"],
         ["{rawobs:n}", "Nube ruidosa → triángulos", "Entradas reales", "Solo triángulos"],
     ], None, [1.5, 1.5, 1.8, 1.7]),
    ("p", "**Antecedentes nacionales.** La búsqueda en ALICIA, RENATI y los repositorios de la PUCP y la UTEC no localizó investigaciones peruanas "
          "sobre retopología automática ni generación de mallas tipo artista. Los trabajos más cercanos aplican reconstrucción 3D y redes neuronales "
          "sobre nubes de puntos al patrimonio cultural, pero no abordan la calidad topológica de la malla; sus datos bibliográficos se incorporarán "
          "tras verificarlos."),

    ("h2", "2.3. Bases Teóricas"),
    ("h3", "2.3.1. Mallas poligonales y topología"),
    ("p", "Una malla M = (V, F) está formada por vértices V ⊂ ℝ³ y caras F definidas por listas ordenadas de vértices {botsch}. Es manifold en "
          "aristas si cada arista pertenece a una o dos caras, y para una superficie cerrada y orientable de género g se cumple V − E + F = 2 − 2g. "
          "En una malla de cuadriláteros, los vértices interiores de valencia 4 son regulares y los demás son singularidades {bommes2013}."),
    ("h3", "2.3.2. Retopología y criterios de calidad"),
    ("p", "La retopología reconstruye una malla sobre una superficie existente para obtener una topología adecuada sin cambiar la forma. Una buena "
          "retopología tiene predominio de cuadriláteros, flujo de aristas alineado con la curvatura y las zonas de deformación, pocas "
          "singularidades, densidad adaptativa y validez geométrica {bommes2013}; {quadwild}. Los métodos clásicos de simplificación {qem} y de "
          "cuadrangulación por campos {miq}; {instantmeshes}; {quadriflow} no aprenden de datos y, por tanto, no reproducen convenciones de "
          "artista, como los bucles alrededor de ojos o articulaciones."),
    ("h3", "2.3.3. Generación 3D a partir de imágenes"),
    ("p", "Un autocodificador comprime las formas 3D en un espacio latente y un modelo de difusión {ddpm} o de flujo rectificado {flowmatching} genera "
          "latentes condicionados por la imagen {clay}; {trellis}; {triposg}. La malla se obtiene extrayendo la isosuperficie de un campo en una "
          "rejilla {marchingcubes}, por lo que su conectividad se hereda de la rejilla y no del objeto. Esto explica la densidad e irregularidad que "
          "la retopología debe corregir."),
    ("h3", "2.3.4. Transformers autorregresivos y tokenización de mallas"),
    ("p", "Un transformer autorregresivo {vaswani} modela p(s | c) = ∏ p(sᵢ | s₁, …, sᵢ₋₁, c), donde c es la condición; en esta tesis, una nube de "
          "puntos con normales muestreada de la malla densa y resumida por un codificador de forma {vecset}. Para generar mallas, las coordenadas "
          "se cuantizan a 2ᵇ niveles por eje y las caras se serializan en tokens. BPT {bpt} escribe cada vértice como un par (bloque, desplazamiento) "
          "dentro de una rejilla jerárquica, omite el bloque si no cambia y agrupa las caras en parches alrededor de un vértice central, lo que "
          "reduce la secuencia cerca de 75 %. Como la atención tiene costo cuadrático en la longitud, las secuencias largas se entrenan por "
          "ventanas truncadas y se generan con ventana deslizante {meshtron}."),
    ("p", "La resolución b fija un compromiso: más bits conservan más caras distintas, pero amplían el vocabulario y alargan la secuencia. En BPT-Q "
          "a 9 bits, la rejilla de 512 niveles se divide en 16³ bloques y 32³ desplazamientos, con cuatro tipos de token (bloque, desplazamiento, "
          "inicio de parche y vértice opuesto de un quad) más el fin de secuencia, en total 73 729 tokens."),
    ("h3", "2.3.5. Alineamiento por preferencias"),
    ("p", "El entrenamiento por máxima verosimilitud imita los datos, pero no optimiza propiedades como la ausencia de agujeros o la regularidad "
          "topológica. La optimización directa de preferencias {dpo} ajusta el modelo con pares preferido/no preferido para la misma entrada, "
          "maximizando log σ(β[log πθ(y⁺|x)/πref(y⁺|x) − log πθ(y⁻|x)/πref(y⁻|x)]) sin entrenar un modelo de recompensa explícito. En mallas, las "
          "preferencias se construyen con evaluaciones humanas y métricas 3D {deepmesh}, puntajes por cara {meshrft} o recompensas específicas de "
          "quads {quadgpt}."),
    ("h3", "2.3.6. Métricas de evaluación"),
    ("p", "**Fidelidad geométrica.** Con muestras P y Q de la malla de referencia y la generada, la distancia de Chamfer es "
          "CD(P, Q) = ½ [(1/|P|) Σₚ min_q ‖p − q‖ + (1/|Q|) Σ_q minₚ ‖q − p‖]; la distancia de Hausdorff toma el máximo de esas distancias "
          "mínimas; y el F-score a un umbral τ combina la precisión y la exhaustividad de los puntos a menos de τ. **Calidad topológica.** "
          "Proporción de cuadriláteros, proporción de vértices de valencia 4, jacobiano escalado de cada cuadrilátero (1 para un cuadrado perfecto) "
          "y validez manifold. **Calidad percibida.** Evaluación ciega de artistas en escala 1–5 con concordancia medida por alfa de Krippendorff "
          "{krippendorff}."),
]


def preparar():
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = sec.bottom_margin = Cm(2.5)
    sec.left_margin = sec.right_margin = Cm(2.5)
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15
    for nombre, tam in (("Heading 1", 13), ("Heading 2", 12), ("Heading 3", 11), ("Title", 15)):
        st = doc.styles[nombre]
        st.font.name = "Times New Roman"
        st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        st.font.size = Pt(tam)
        st.font.bold = True
        st.font.color.rgb = RGBColor(0, 0, 0)
        st.paragraph_format.space_before = Pt(12 if nombre != "Heading 3" else 8)
        st.paragraph_format.space_after = Pt(6)
    for nombre in ("List Number", "List Bullet"):
        doc.styles[nombre].font.name = "Times New Roman"
    return doc


def main():
    doc = preparar()
    w = docgen.Escritor(doc)
    t = doc.add_paragraph(TITULO, style="Title")
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for texto, cursiva in ((AUTOR, False), (AFILIACION, True)):
        par = doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.add_run(texto).italic = cursiva
    par = doc.add_paragraph()
    par.add_run("Resumen. ").bold = True
    par.add_run(w.t(RESUMEN))
    par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    par = doc.add_paragraph()
    par.add_run("Palabras clave: ").bold = True
    par.add_run(CLAVES)
    for b in CUERPO:
        if b[0] == "h1":
            w.heading(b[1], "Heading 1")
        elif b[0] == "h2":
            w.heading(b[1], "Heading 2")
        elif b[0] == "h3":
            w.heading(b[1], "Heading 3")
        elif b[0] == "num":
            for it in b[1]:
                p = w._runs(doc.add_paragraph(), w.t(it))
                p.paragraph_format.left_indent = Cm(0.8)
                p.paragraph_format.first_line_indent = Cm(-0.6)
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        else:
            w.bloques([b])
    w.referencias("Referencias", "Heading 1")
    doc.save(SALIDA)
    print("tablas", w.n_tab, "figuras", w.n_fig, "referencias", len(w.usadas))


if __name__ == "__main__":
    main()
