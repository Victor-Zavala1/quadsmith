# -*- coding: utf-8 -*-
"""Contenido de los 16 laboratorios. Citas: {clave} parentética, {clave:n} narrativa."""

PROY = ("Modelo abierto de retopología quad-dominante para mallas 3D generadas a partir de imágenes "
        "mediante transformers autorregresivos (QuadSmith)")
ENC = "Seminario de Investigación · Retopología automática para modelos image-to-3D"
PEND = "[pendiente]"

LABS = []


def lab(n, archivo, titulo, objetivo, bloques):
    LABS.append(dict(n=n, archivo=archivo, titulo=titulo, objetivo=objetivo, bloques=bloques))


# ---------------------------------------------------------------- LAB 1
lab(1, "Exploración_de_repositorios_académicos_y_análisis_de_tendencias",
    "Exploración de repositorios académicos y análisis de tendencias en generación 3D y retopología",
    "Caracterizar el estado del arte de la generación de mallas 3D a partir de imágenes y de la retopología automática, "
    "identificando la brecha entre soluciones comerciales cerradas y modelos abiertos.",
    [
        ("h2", "1.1 Contexto del problema"),
        ("p", "Los modelos generativos de imagen a 3D (image-to-3D) han pasado en dos años de reconstrucciones borrosas a activos "
              "con geometría detallada y materiales PBR. Modelos abiertos como TRELLIS {trellis}, TRELLIS.2 {trellis2}, "
              "Hunyuan3D 2.0 y 2.1 {hunyuan20}; {hunyuan21}, TripoSG {triposg} y Step1X-3D {step1x} se publican con código y pesos. "
              "Sin embargo, todos extraen la superficie de un campo implícito o volumétrico, por ejemplo con marching cubes {marchingcubes}, "
              "lo que produce mallas trianguladas densas e irregulares, sin flujo de aristas (edge flow) y con cientos de miles de caras."),
        ("p", "En la producción de videojuegos, animación y realidad extendida, esas mallas deben rehacerse manualmente (retopología) "
              "antes de texturizar, animar o integrar en un motor en tiempo real. La industria ha empezado a resolverlo con productos "
              "cerrados: Tripo AI lanzó Smart Mesh P1.0 (marzo de 2026, mallas triangulares de baja poligonización) y P2.0 "
              "(septiembre de 2026, mallas quad nativas de 500 a 25 000 caras) {digitalproduction}; {tripodocs}; Tencent anunció "
              "Hunyuan3D-PolyGen, basado en la tokenización BPT {polygennews}. Ninguno publicó pesos ni detalles de entrenamiento."),
        ("h2", "1.2 Repositorios consultados y cadenas de búsqueda"),
        ("p", "Se definieron repositorios nacionales (RENATI de SUNEDU, ALICIA de CONCYTEC, Cybertesis UNMSM, Repositorio PUCP, "
              "Repositorio UTEC) e internacionales (Scopus, Web of Science, IEEE Xplore, ACM Digital Library, CVF Open Access y arXiv). "
              "La búsqueda exploratoria de este laboratorio se ejecutó el 1 de noviembre de 2026 sobre arXiv (API oficial) y motores web; "
              "las búsquedas formales en Scopus y Web of Science se registran en el Laboratorio 6 con el protocolo PRISMA."),
        ("tab", "Cadenas de búsqueda por eje temático", ["Eje", "Cadena (sintaxis Scopus TITLE-ABS-KEY)"], [
            ["Generación image-to-3D", "(\"image-to-3D\" OR \"single image 3D\" OR \"3D generation\") AND (diffusion OR \"rectified flow\" OR \"reconstruction model\")"],
            ["Mallas tipo artista", "(\"artist-created mesh\" OR \"artistic mesh\" OR \"artist-like mesh\") AND (autoregressive OR transformer OR tokenization)"],
            ["Retopología / quad", "(retopology OR \"quad mesh\" OR \"quadrilateral mesh\" OR \"quad-dominant\" OR quadrangulation) AND (learning OR neural)"],
            ["Nacional (RENATI/ALICIA)", "\"reconstrucción 3D\" OR \"modelado 3D\" OR \"mallas poligonales\" OR \"nube de puntos\""],
        ], "Las cadenas se adaptan a cada base (por ejemplo, TS= en Web of Science y abs: en arXiv)."),
        ("h2", "1.3 Tendencias identificadas"),
        ("p", "La Figura 1 resume el corpus de 37 estudios cuyos metadatos (título, autores y fecha) se verificaron contra el registro de arXiv. "
              "El corpus tiene 1 estudio de 2020, 1 de 2022, 3 de 2023, 10 de 2024, 16 de 2025 y 6 de enero a octubre de 2026. "
              "Como es una selección curada y no un conteo bibliométrico, la figura muestra la concentración temática, no el volumen total "
              "de publicaciones; el conteo formal sale del registro PRISMA (Lab 6). Se distinguen cinco tendencias:"),
        ("fig", "fig_corpus_por_anio.png", "Corpus verificado por año de primera versión y categoría (n = 37)", 6.0),
        ("num", [
            "**Calidad de forma sobre calidad de malla.** Los modelos image-to-3D compiten en fidelidad geométrica y materiales; TRELLIS.2 "
            "alcanza resoluciones de 1536³ con 4 000 millones de parámetros {trellis2}, pero su salida sigue siendo una malla densa.",
            "**Mallas tipo artista por generación autorregresiva.** Desde PolyGen {polygen} y MeshGPT {meshgpt}, la malla se serializa como "
            "secuencia de tokens. MeshAnything {meshanything} condiciona la generación a una forma de entrada, que es exactamente la tarea de retopología.",
            "**Compresión de la tokenización para escalar el número de caras.** MeshAnything V2 llega a 1 600 caras {meshanythingv2}; BPT reduce "
            "la secuencia cerca de 75 % y supera las 8 000 caras {bpt}; Meshtron llega a 64 000 caras con una arquitectura hourglass {meshtron}; "
            "MeshMosaic supera las 100 000 caras por ensamblaje de parches {meshmosaic}.",
            "**Alineamiento por preferencias.** DeepMesh {deepmesh} y Mesh-RFT {meshrft} aplican DPO {dpo} con puntajes de calidad topológica.",
            "**Topología quad nativa (2025–2026).** QuadGPT {quadgpt}, QuadLink {quadlink} y Q-MAGIC {qmagic} generan mallas quad-dominantes o solo quad "
            "de forma autorregresiva; Point2Quad {point2quad} y CrossGen {crossgen} abordan el problema desde la selección de caras y los campos de cruz.",
        ]),
        ("h2", "1.4 Hallazgos en repositorios nacionales"),
        ("p", "La búsqueda exploratoria no localizó tesis peruanas sobre retopología ni sobre generación de mallas tipo artista. "
              "Sí aparecieron trabajos afines de reconstrucción 3D aplicada al patrimonio: una tesis de la PUCP sobre una aplicación de visión "
              "artificial para escanear objetos con cámaras fotográficas, entrenada con piezas arqueológicas escaneadas, y trabajos de la UTEC y la "
              "UNSA sobre emparejamiento y completado de fragmentos con redes neuronales. Sus metadatos completos deben verificarse en ALICIA y "
              "RENATI antes de citarlos formalmente, porque los portales no respondieron durante la consulta (error de acceso y HTTP 500)."),
        ("h2", "1.5 Brecha identificada"),
        ("p", "Existe una brecha entre la calidad topológica que ofrecen productos cerrados (Tripo Smart Mesh, Hunyuan3D-PolyGen) y lo disponible "
              "en abierto. Los generadores abiertos de mallas tipo artista producen triángulos y, cuando se necesitan quads, se recurre a "
              "conversiones posteriores que degradan la topología, como señalan {quadgpt:n}. Los métodos de quad nativo más recientes "
              "no publican pesos entrenados o trabajan solo con nubes de puntos limpias. Esta tesis propone cerrar esa brecha con un modelo abierto y reproducible."),
    ])

# ---------------------------------------------------------------- LAB 2
lab(2, "Propuesta_preliminar_del_proyecto_y_alcance_del_artefacto",
    "Propuesta preliminar del proyecto: dominio, alcance del artefacto y resultado esperado",
    "Definir el dominio de IA, el artefacto de retopología, su alcance funcional y el resultado esperado de la investigación.",
    [
        ("h2", "2.1 Dominio"),
        ("p", "El proyecto se ubica en la intersección de la visión por computador, la informática gráfica y la IA generativa. "
              "Aunque la carpeta del proyecto se denomina «text to 3D retopo», la cadena completa es texto → imagen → 3D: un modelo "
              "texto-a-imagen produce la imagen de referencia, un modelo abierto image-to-3D genera la malla densa y el artefacto propuesto "
              "realiza la retopología. La contribución se concentra en este último eslabón, que es independiente del generador usado."),
        ("h2", "2.2 Visión del artefacto"),
        ("p", "QuadSmith es un modelo de aprendizaje profundo que recibe una malla densa (o su nube de puntos con normales) y un presupuesto "
              "de caras, y devuelve una malla quad-dominante con flujo de aristas coherente, comparable en propósito a Tripo Smart Mesh. "
              "Se basa en un transformer autorregresivo con arquitectura hourglass {hourglass}; {meshtron}, una tokenización unificada de "
              "triángulos y cuadriláteros inspirada en BPT y QuadGPT {bpt}; {quadgpt}, y un ajuste fino por preferencias topológicas {dpo}; {meshrft}."),
        ("fig", "fig_arquitectura_artefacto.png", "Arquitectura propuesta del artefacto QuadSmith", 6.3),
        ("h2", "2.3 Interfaz de servicio"),
        ("p", "El modelo se expone mediante una API REST (FastAPI) y un complemento de Blender. Ejemplo de respuesta prevista:"),
        ("code", """{
  "request_id": "req-0001",
  "input_faces": 412806,
  "target_faces": 4000,
  "output": {"faces": 3968, "quad_ratio": 0.93, "format": "obj"},
  "quality": {"chamfer_l1": 0.0041, "manifold": true, "watertight": true},
  "model_version": "quadsmith-v0.1",
  "processing_time_s": 38.2
}"""),
        ("p", "Los valores del ejemplo ilustran el formato y no son resultados experimentales."),
        ("h2", "2.4 Alcance funcional"),
        ("bul", [
            "Entrada: malla densa en OBJ/GLB/PLY generada por TRELLIS.2, Hunyuan3D 2.1 o TripoSG, o cualquier malla escaneada; opcionalmente la imagen de origen.",
            "Control: presupuesto de caras discretizado (500, 1 000, 2 000, 5 000, 10 000, 25 000) y modo triángulo o quad-dominante.",
            "Salida: malla quad-dominante manifold con métricas de calidad calculadas automáticamente.",
            "Integración: API REST, demostración web (Gradio) y complemento de Blender.",
        ]),
        ("p", "Fuera del alcance: generación de texturas y reproyección de UV, rigging automático, objetos con más de 25 000 caras de destino y escenas completas."),
        ("h2", "2.5 Resultado esperado"),
        ("p", "Un modelo abierto (código, pesos y dataset documentado) que, con el mismo presupuesto de caras, supere a los remalladores clásicos "
              "{quadriflow}; {instantmeshes} y a los generadores abiertos de triángulos convertidos a quads en calidad topológica, sin pérdida "
              "significativa de fidelidad geométrica, y cuya calidad percibida por artistas 3D no sea inferior a la de Tripo Smart Mesh."),
    ])

# ---------------------------------------------------------------- LAB 3
lab(3, "Encuadre_en_la_metodología_de_Ciencia_del_Diseño",
    "Encuadre en la metodología de Ciencia del Diseño (DSR) y diseño de la experimentación computacional",
    "Encuadrar el proyecto en Design Science Research y diseñar los experimentos computacionales que evaluarán el artefacto.",
    [
        ("h2", "3.1 Justificación del enfoque DSR"),
        ("p", "La investigación busca construir y evaluar un artefacto (un modelo y su servicio), no solo describir un fenómeno. "
              "Por ello se adopta Design Science Research {hevner}; {gregor}, con el proceso de seis actividades de {peffers:n}. "
              "El artefacto es de tipo «instanciación» (modelo entrenado y servicio) y «método» (tokenización y ajuste por preferencias)."),
        ("fig", "fig_ciclo_dsr.png", "Actividades DSR y laboratorios que las implementan", 6.3),
        ("tab", "Directrices de Hevner et al. (2004) aplicadas al proyecto", ["Directriz", "Aplicación en QuadSmith"], [
            ["1. Diseño como artefacto", "Modelo de retopología, tokenización tri/quad y servicio API/Blender."],
            ["2. Relevancia del problema", "Las mallas densas de image-to-3D no son utilizables en producción sin retopología manual (Lab 1)."],
            ["3. Evaluación del diseño", "Experimentos con métricas geométricas y topológicas, pruebas estadísticas y estudio con artistas (Lab 12–13)."],
            ["4. Contribuciones", "Modelo, dataset de pares y protocolo de evaluación abiertos."],
            ["5. Rigor", "Revisión PRISMA, líneas base reproducibles, semillas fijas y pruebas no paramétricas."],
            ["6. Diseño como búsqueda", "Iteraciones de tokenización, presupuesto de caras y recompensas topológicas (ablaciones)."],
            ["7. Comunicación", "Artículo en formato IEEE, repositorio GitHub y DOI en Zenodo (Lab 14–15)."],
        ]),
        ("h2", "3.2 Diseño de la experimentación computacional"),
        ("p", "Se usa un diseño experimental intra-sujeto: cada objeto del conjunto de prueba es procesado por todos los métodos con el mismo "
              "presupuesto de caras, de modo que las comparaciones son pareadas por objeto {demsar}."),
        ("tab", "Factores, niveles y respuestas", ["Elemento", "Definición"], [
            ["Factor A: método", "QuadSmith (completo), QuadSmith sin DPO, QEM {qem}, Instant Meshes {instantmeshes}, QuadriFlow {quadriflow}, "
                                 "MeshAnything V2 {meshanythingv2}, BPT {bpt}, DeepMesh {deepmesh} (los tres con conversión tri→quad), Tripo Smart Mesh (referencia comercial)."],
            ["Factor B: presupuesto", "1 000, 5 000 y 10 000 caras (bloques)."],
            ["Factor C: origen de la malla densa", "TRELLIS.2, Hunyuan3D 2.1, TripoSG, remallado sintético."],
            ["Respuestas", "Distancia de Chamfer, Hausdorff, consistencia de normales, F-score, proporción de quads, vértices regulares, jacobiano escalado, "
                           "manifold/cerrada, aristas de frontera, tiempo y VRAM; puntuación de artistas (1–5)."],
            ["Control", "Mismas entradas, misma normalización, semillas fijas (0, 1, 2), mismo hardware para tiempos."],
        ]),
        ("h2", "3.3 Experimentos previstos"),
        ("bul", [
            "E1 Comparación principal contra líneas base (responde a HE1 y HE2).",
            "E2 Ablaciones: tokenización solo triángulos frente a tri/quad; con y sin token de presupuesto; con y sin rasgos de imagen; con y sin DPO (HE3).",
            "E3 Generalización entre generadores image-to-3D (entrenar con dos, probar con el tercero).",
            "E4 Estudio perceptual ciego con artistas 3D frente a Tripo Smart Mesh (HE4).",
        ]),
    ])

# ---------------------------------------------------------------- LAB 4
lab(4, "Matriz_de_consistencia_formal_del_proyecto",
    "Matriz de consistencia formal del proyecto",
    "Alinear problemas, objetivos, hipótesis, variables, indicadores y metodología.",
    [
        ("h2", "4.1 Matriz de consistencia"),
        ("tab", "Matriz de consistencia (problemas, objetivos e hipótesis)", ["Problema", "Objetivo", "Hipótesis"], [
            ["**PG.** ¿En qué medida un modelo abierto de retopología basado en transformers autorregresivos puede convertir mallas densas generadas por modelos image-to-3D en mallas quad-dominantes de baja poligonización con calidad comparable a la de soluciones comerciales cerradas?",
             "**OG.** Desarrollar y evaluar un modelo abierto de retopología quad-dominante, basado en un transformer autorregresivo con ajuste por preferencias topológicas, para mallas generadas por modelos image-to-3D.",
             "**HG.** El modelo propuesto produce mallas quad-dominantes con calidad topológica significativamente superior a la de los remalladores clásicos y los generadores abiertos de triángulos, sin pérdida significativa de fidelidad geométrica."],
            ["**PE1.** ¿Cómo construir un conjunto de datos abierto de pares (malla densa, malla de artista quad-dominante) adecuado para entrenar el modelo?",
             "**OE1.** Construir y documentar un dataset abierto de pares a partir de Objaverse/Objaverse-XL y salidas de modelos image-to-3D.",
             "**HE1.** (Instrumental) El dataset alcanza al menos 50 000 pares con proporción de quads recuperada ≥ 0,80 y sin fuga de objetos entre particiones."],
            ["**PE2.** ¿Qué efecto tienen una tokenización unificada tri/quad y el ajuste por preferencias topológicas en la calidad de la malla generada?",
             "**OE2.** Diseñar la tokenización tri/quad con control de presupuesto y entrenar el modelo con preentrenamiento y DPO topológico.",
             "**HE2.** El ajuste por preferencias aumenta significativamente el Topology Score y reduce la razón de aristas de frontera frente al modelo solo preentrenado."],
            ["**PE3.** ¿Cómo se compara el modelo con los métodos clásicos y neuronales abiertos en fidelidad y topología?",
             "**OE3.** Evaluar el modelo frente a QEM, Instant Meshes, QuadriFlow, MeshAnything V2, BPT y DeepMesh con pruebas estadísticas.",
             "**HE3.** Con igual presupuesto, la proporción de vértices regulares es mayor y la distancia de Chamfer no es inferior (margen 10 %) a la de QuadriFlow."],
            ["**PE4.** ¿Es la calidad percibida del artefacto desplegado comparable a la de Tripo Smart Mesh?",
             "**OE4.** Integrar el modelo en un servicio (API y Blender), evaluarlo con artistas 3D y seleccionar la configuración de producción con AHP.",
             "**HE4.** La puntuación media de artistas no es inferior a la de Tripo Smart Mesh con margen de 0,5 puntos en escala 1–5."],
        ], None, [2.2, 2.2, 2.2]),
        ("h2", "4.2 Variables e indicadores"),
        ("tab", "Operacionalización de variables", ["Variable", "Dimensión", "Indicador", "Instrumento"], [
            ["VI: método de retopología", "Tipo de método", "Clásico, neuronal tri, neuronal quad, comercial", "Protocolo experimental"],
            ["VD1: fidelidad geométrica", "Distancia", "Chamfer L1/L2, Hausdorff", "metricas_malla.py"],
            ["", "Superficie", "Consistencia de normales, F-score@0,01", "metricas_malla.py"],
            ["VD2: calidad topológica", "Tipo de cara", "Proporción de quads, triángulos y n-gonos", "metricas_malla.py"],
            ["", "Regularidad", "% vértices de valencia 4, n.º de singularidades, jacobiano escalado", "metricas_malla.py"],
            ["", "Validez", "Manifold, cerrada, razón de aristas de frontera {meshrft}", "metricas_malla.py"],
            ["VD3: eficiencia", "Costo", "Caras resultantes, tiempo (s), VRAM (GB)", "Registro de inferencia"],
            ["VD4: calidad percibida", "Juicio experto", "Puntuación 1–5 (edge flow, densidad, usabilidad)", "Formulario ciego"],
        ]),
        ("h2", "4.3 Metodología"),
        ("p", "Tipo aplicada; enfoque cuantitativo; diseño experimental computacional con medidas repetidas por objeto; marco DSR {peffers}. "
              "Población: objetos 3D de artista con licencia que permite obras derivadas; muestra de prueba de 200 objetos (Lab 12). "
              "Análisis: Wilcoxon de rangos con signo, Friedman con corrección de Holm, McNemar para indicadores binarios e intervalos bootstrap {demsar}; {holm}; {bootstrap}."),
    ])

# ---------------------------------------------------------------- LAB 5
lab(5, "Exploración_de_repositorios_de_datos_e_infraestructura_computacional",
    "Exploración de repositorios de datos y de la infraestructura computacional",
    "Identificar fuentes de datos 3D, modelos preentrenados y la infraestructura necesaria para entrenar y evaluar el modelo.",
    [
        ("h2", "5.1 Repositorios de datos 3D"),
        ("tab", "Fuentes de datos candidatas", ["Fuente", "Contenido", "Uso previsto", "Licencia / restricción"], [
            ["Objaverse {objaverse}", "Más de 800 000 objetos anotados (GLB)", "Entrenamiento (mallas de artista)", "Licencia Creative Commons por objeto; filtrar las que permiten derivados"],
            ["Objaverse-XL {objaversexl}", "Más de 10 millones de objetos", "Ampliación del entrenamiento", "Licencia por objeto; mayor ruido"],
            ["ShapeNet {shapenet}", "Modelos CAD por categoría", "Preentrenamiento y comparación con la literatura", "Uso académico con registro"],
            ["Toys4K {toys4k}", "Unos 4 000 objetos en 105 categorías", "Prueba (usado por QuadGPT)", "Uso académico"],
            ["Google Scanned Objects {gso}", "Objetos domésticos escaneados", "Prueba con imágenes reales", "CC BY 4.0"],
            ["ABO {abo}", "Modelos 3D de productos de comercio electrónico", "Prueba fuera de dominio", "CC BY-NC 4.0"],
            ["Thingi10K {thingi10k}", "10 000 modelos de impresión 3D", "Prueba de robustez", "Licencia por objeto"],
        ], "La cifra de Toys4K es aproximada y debe confirmarse en la página oficial del dataset."),
        ("p", "Un punto crítico: Objaverse distribuye los objetos en GLB, formato que almacena triángulos. La topología quad original se pierde y "
              "debe recuperarse emparejando triángulos (Lab 7), como hace el operador Tri-to-Quad de QuadLink {quadlink}."),
        ("h2", "5.2 Modelos preentrenados en Hugging Face Hub y GitHub"),
        ("tab", "Modelos abiertos relevantes", ["Modelo", "Rol en el proyecto", "Disponibilidad"], [
            ["TRELLIS.2-4B {trellis2}", "Generador de mallas densas", "Pesos en Hugging Face (microsoft/TRELLIS.2-4B); requiere GPU de 24 GB o más"],
            ["Hunyuan3D 2.1 {hunyuan21}", "Generador de mallas densas", "Pesos públicos; licencia propia con exclusiones territoriales"],
            ["TripoSG {triposg}", "Generador de mallas densas", "Pesos públicos (MIT)"],
            ["MeshAnything V2 {meshanythingv2}", "Línea base neuronal", "Código y pesos en GitHub (buaacyw/MeshAnythingV2)"],
            ["BPT {bpt}", "Línea base e inicialización", "Página del proyecto whaohan.github.io/bpt"],
            ["DeepMesh {deepmesh}", "Línea base con DPO", "Código en GitHub (zhaorw02/DeepMesh)"],
            ["MeshFlow {meshflow}", "Línea base no autorregresiva", "Código en GitHub (facebookresearch/meshflow)"],
        ], "Las licencias de cada repositorio deben revisarse antes de redistribuir pesos derivados (Lab 15)."),
        ("h2", "5.3 Infraestructura computacional"),
        ("tab", "Opciones de cómputo", ["Recurso", "Memoria", "Uso adecuado", "Limitación"], [
            ["NVIDIA Tesla V100", "16/32 GB", "Inferencia de líneas base y evaluación", "Sin bfloat16 ni FlashAttention 2; lento para secuencias largas"],
            ["NVIDIA A100", "40/80 GB", "Preentrenamiento y DPO", "Costo de nube"],
            ["NVIDIA H100", "80 GB", "Preentrenamiento a mayor escala", "Disponibilidad y costo"],
            ["RTX 4090 / 5090", "24/32 GB", "Ajuste fino con LoRA {lora} e inferencia", "Memoria limita la longitud de secuencia"],
            ["Google Colab Pro", "Variable", "Prototipos y pruebas", "Sesiones limitadas; no apto para entrenamiento largo"],
            ["Hugging Face Hub / Spaces", "—", "Versionado de pesos y demostración", "Spaces con GPU es de pago"],
        ]),
        ("p", "**Infraestructura elegida.** Se usa Modal: contenedores de CPU para construir el dataset y GPU bajo demanda para entrenar, con un "
              "volumen persistente (openretopo-data) que guarda datos y pesos. Ya contiene los pesos de BPT (500 M, MIT), DeepMesh, MeshAnything V2, "
              "TripoSG, RMBG-1.4, TRELLIS.2-4B, Hunyuan3D 2.1 y DINOv2-base (46,5 GB). Al partir de BPT {bpt} no hace falta preentrenar desde cero, "
              "lo que reduce mucho la estimación inicial de 1 000 a 2 000 horas-GPU."),
        ("tab", "Estimación del tiempo de entrenamiento con los 5 213 pares de entrenamiento sin escenas", ["Escenario", "H100 × 1", "H100 × 8", "A100-80GB × 1"], [
            ["Fase 1, 20 épocas", "4,4–7,0 h (USD 17–28)", "0,6–1,0 h (USD 19–31)", "13,8–22,1 h (USD 35–55)"],
            ["Fase 1, 40 épocas", "8,7–14,0 h (USD 34–55)", "1,2–1,9 h (USD 38–61)", "27,7–44,3 h (USD 69–111)"],
            ["Fase 2, DPO: entrenamiento (2 000 prompts × 4 candidatos)", "0,6–1,0 h (USD 2–4)", "—", "2,0–3,2 h (USD 5–8)"],
            ["Fase 2, DPO: generación de candidatos (en L40S)", "36,0–144,0 h (USD 70–281)", "—", "—"],
        ], "Modelo de costo por FLOPs (codigo/modal/estimar_entrenamiento.py) con las longitudes BPT-Q a 9 bits medidas en el dataset completo (79,6 M tokens por "
           "época de entrenamiento), ~500 M parámetros, 24 capas, contexto de 8 192 tokens, MFU entre 25 % y 40 % y precios de Modal de noviembre de 2026. "
           "La velocidad de generación se midió con BPT en una L40S (≈148 tokens/s agregados con lote 16); el extremo optimista supone 4 veces más. "
           "El ajuste fino sigue siendo una estimación, no una medición."),
        ("p", "**Hallazgos para el diseño.** (1) La mediana medida a 9 bits es de 9 590 tokens BPT-Q por malla de entrenamiento y el 57,0 % supera el contexto de 8 192, por lo que "
              "el entrenamiento por ventanas truncadas de Meshtron {meshtron} sigue siendo necesario. (2) El costo dominante ya no es el ajuste fino sino "
              "la generación autorregresiva de candidatos para DPO: con la implementación de referencia de BPT cada malla tarda unos 66 s. Antes del DPO "
              "conviene optimizar la inferencia (caché KV estática, lotes mayores) o reducir el número de prompts. (3) Frente a la primera estimación a 7 bits "
              "(49,0 M tokens por época; ajuste fino de 2,7–4,3 h en una H100), la cuantización a 9 bits del Lab 7 aumenta el costo en un 60 %. "
              "(4) El modelo de costo no incluye la capa de salida más grande del vocabulario de 73 729 tokens, que añadiría del orden de 10 % de FLOPs por token."),
        ("p", "**Costo real de la fase 1 (noviembre de 2026).** El ajuste fino de 20 épocas se ejecutó en una H100 durante 16,1 h de contenedor, "
              "frente a las 13,4 h estimadas con la velocidad medida (Lab 9). El costo aproximado, calculado con la tarifa publicada de Modal, fue "
              "de unos USD 78: USD 63,7 de GPU, USD 6,1 de CPU (8 núcleos) y USD 8,3 de memoria (64 GiB). La estimación previa de USD 53 solo "
              "contaba la GPU. Las otras diferencias vienen de tres causas: (1) cada paso acumula micro-lotes hasta superar 65 536 tokens, de modo "
              "que se procesaron 2 092 M tokens (22,5 épocas) en lugar de 1 863 M; (2) la validación y el guardado del estado cada 1 000 pasos; y "
              "(3) dos reinicios del contenedor sin error registrado, que obligaron a reanudar desde el último estado y repetir unos 25 minutos "
              "de trabajo. Para la fase 2 conviene presupuestar CPU y memoria, reducir la memoria solicitada y contar los tokens exactos por paso."),
        ("p", "**Costo real de la generación (noviembre de 2026).** La inferencia se ejecutó en una L40S (Lab 9, 9.6). Costos aproximados con "
              "la tarifa publicada de Modal, incluidas CPU y memoria: primer intento fallido por falta de memoria, ≈USD 0,5; generación de 32 "
              "mallas, ≈USD 3,3; prueba de cuatro configuraciones de muestreo en 16 objetos (≈1 h), ≈USD 2,5. En total, ≈USD 6,3 en inferencia. "
              "La velocidad medida (≈13–14 pasos por segundo con lotes de 16, unos 15 min por lote de mallas cortas) confirma que generar "
              "candidatos para el DPO sería la partida más cara de la fase 2."),
    ])

# ---------------------------------------------------------------- LAB 6
lab(6, "Revisión_sistemática_de_la_literatura_bajo_PRISMA_2020",
    "Revisión sistemática de la literatura bajo la metodología PRISMA 2020",
    "Mapear de forma reproducible los métodos de generación de mallas tipo artista y de retopología quad, y sintetizar los estudios clave.",
    [
        ("h2", "6.1 Protocolo"),
        ("p", "La revisión se reporta según PRISMA 2020 {prisma} y las guías de {kitchenham:n}. Bases: Scopus, Web of Science, IEEE Xplore, "
              "ACM Digital Library, CVF Open Access y arXiv (literatura preprint, dado el ritmo de publicación del área). Ventana: enero de 2020 a octubre de 2026."),
        ("p", "**Preguntas de revisión.** RQ1: ¿qué representaciones y tokenizaciones permiten generar mallas tipo artista a partir de una forma de entrada? "
              "RQ2: ¿qué métodos generan topología quad nativa? RQ3: ¿con qué métricas y datasets se evalúan? RQ4: ¿qué métodos publican código y pesos?"),
        ("tab", "Criterios de inclusión y exclusión", ["Código", "Criterio"], [
            ["I1", "Estudio que genera o reconstruye una malla poligonal explícita (no solo campo implícito o gaussianas)."],
            ["I2", "Usa aprendizaje automático (redes neuronales, transformers, difusión o flujo) o es un remallador quad de referencia."],
            ["I3", "Reporta evaluación cuantitativa de geometría o topología."],
            ["I4", "Inglés o español; artículo de revista, actas o preprint con versión estable."],
            ["E1", "Solo nubes de puntos, NeRF o 3D Gaussian Splatting sin extracción de malla evaluada."],
            ["E2", "Escenas completas o mallas volumétricas (tetraedros/hexaedros) para simulación."],
            ["E3", "Resúmenes, pósters sin texto completo o documentos duplicados."],
            ["E4", "Productos comerciales sin documento técnico (se tratan como literatura gris)."],
            ["E5", "Sin métricas cuantitativas."],
        ]),
        ("fig", "fig_prisma.png", "Diagrama de flujo PRISMA 2020 (plantilla para completar con el registro de búsqueda)", 5.0,
         "Las casillas [__] se completan al ejecutar las cadenas en cada base y exportar los registros (RIS/CSV) a Rayyan o Zotero. "
         "No se reportan cifras de identificación sin el registro correspondiente."),
        ("h2", "6.2 Síntesis de estudios clave"),
        ("tab", "Estudios clave sobre mallas tipo artista y topología quad", ["Estudio", "Entrada → salida", "Aporte principal", "Límite reportado o detectado"], [
            ["MeshGPT {meshgpt}", "Ruido/forma → triángulos", "Decoder-only transformer sobre tokens de caras aprendidos", "Pocas caras; categorías ShapeNet"],
            ["MeshAnything {meshanything}", "Forma → triángulos", "Generación condicionada a forma (retopología como tarea)", "Hasta 800 caras"],
            ["MeshAnything V2 {meshanythingv2}", "Forma → triángulos", "Adjacent Mesh Tokenization, mitad de secuencia", "Hasta 1 600 caras"],
            ["BPT {bpt}", "Nube/imagen → triángulos", "Tokenización por bloques y parches (−75 % de secuencia)", "Solo triángulos"],
            ["Meshtron {meshtron}", "Nube + n.º de caras → triángulos", "Hourglass, secuencias truncadas, ventana deslizante; 64K caras", "Sin pesos públicos verificados"],
            ["DeepMesh {deepmesh}", "Nube/imagen → triángulos", "DPO con puntaje humano + métricas 3D", "Solo triángulos"],
            ["Mesh-RFT {meshrft}", "Nube → triángulos", "DPO enmascarado por cara; métricas BER y TS", "Solo triángulos"],
            ["Mesh Silksong {silksong}", "Nube → triángulos", "Cada vértice se visita una vez (ratio 0,22)", "Solo triángulos"],
            ["FastMesh {fastmesh}", "Nube → triángulos", "AR solo para vértices; caras en un paso", "Solo triángulos"],
            ["MeshMosaic {meshmosaic}", "Forma → triángulos", "Ensamblaje local-global, >100K triángulos", "Coherencia entre parches"],
            ["MeshFlow {meshflow}", "Forma → malla", "VAE + flujo rectificado, 18× más rápido que AR", "No es quad nativo"],
            ["Point2Quad {point2quad}", "Nube → solo quads", "Selección de caras candidatas", "Requiere nube limpia"],
            ["QuadGPT {quadgpt}", "Nube → quad-dominante", "Tokenización tri/quad unificada + tDPO", "Pesos no publicados (API anunciada)"],
            ["QuadLink {quadlink}", "Nube → quad-dominante", "Anclas, enlaces vértice-centroide, operador Tri-to-Quad", "Preprint reciente"],
            ["Q-MAGIC {qmagic}", "Nube → solo quads", "Serialización desde singularidades y offsets relativos", "Preprint reciente; comparación solo con BPT"],
            ["CrossGen {crossgen}", "Forma → campo de cruz", "Campo de cruz en menos de 1 s para cuadrangulación", "Requiere cuadrangulador posterior"],
        ], "Los límites marcados como «sin pesos públicos» o «pesos no publicados» se verificaron solo en la documentación disponible al 1 de noviembre de 2026."),
        ("h2", "6.3 Brechas"),
        ("bul", [
            "No existe un modelo abierto, con pesos publicados, que genere topología quad-dominante a partir de mallas densas de image-to-3D.",
            "Los métodos se entrenan y evalúan con nubes de puntos muestreadas de mallas de artista, no con las salidas reales (ruidosas) de generadores image-to-3D; "
            "{rawobs:n} empiezan a abordar entradas ruidosas, pero solo con triángulos.",
            "No hay un protocolo común de métricas topológicas: cada estudio reporta un subconjunto distinto (TS, BER, jacobiano escalado, proporción de quads).",
            "Las comparaciones con productos comerciales (Tripo Smart Mesh, Hunyuan3D-PolyGen) son anecdóticas y no controladas.",
        ]),
    ])

# ---------------------------------------------------------------- LAB 7
lab(7, "Construcción_y_documentación_del_dataset_de_pares",
    "Informe de construcción del dataset de pares malla densa – malla de artista",
    "Diseñar y ejecutar en piloto la recolección, el filtrado, la recuperación de quads, la síntesis de entradas densas, las particiones y la ficha del dataset.",
    [
        ("h2", "7.1 Recolección"),
        ("p", "La metadata y los GLB se descargan directamente del repositorio oficial de Objaverse en Hugging Face (allenai/objaverse) con "
              "huggingface_hub, registrando UID, licencia, autor, categoría y URL de origen. Solo se retienen licencias que permiten obras "
              "derivadas (CC0, CC BY y CC BY-SA). El dataset publicado contendrá UIDs, metadatos derivados y scripts, no los modelos originales "
              "{objaverse}; {objaversexl}. Los scripts están en codigo/dataset (pasos 01 a 05)."),
        ("h2", "7.2 Filtrado de mallas de artista"),
        ("tab", "Filtros de calidad", ["Filtro", "Regla", "Motivo"], [
            ["F0 Licencia", "CC0, CC BY o CC BY-SA; sin restricción de edad", "Permitir obras derivadas"],
            ["F1 Tamaño", "400–50 000 triángulos en el GLB; 200–25 000 caras tras recuperar quads", "Rango del presupuesto objetivo"],
            ["F2 Validez", "≤ 1 % de aristas no manifold tras soldar vértices; sin caras degeneradas ni duplicadas", "Evitar topología inválida en el objetivo"],
            ["F3 Origen", "Excluir nombres, descripciones o etiquetas con términos de escaneo (scan, photogrammetry, lidar, polycam…)", "No son mallas de artista"],
            ["F4 Quads recuperables", "Proporción de quads tras recuperación ≥ 0,80", "Garantizar objetivos quad-dominantes"],
            ["F5 Duplicados", "Histograma D2 de 64 bins (L1 < 0,08) y caja envolvente (< 2 %)", "Evitar fuga entre particiones"],
            ["F6 Escenas (marca)", "Categoría architecture o más de 200 componentes → revisión manual", "Edificios u objetos sobre planos no son buenos objetivos"],
        ]),
        ("h2", "7.3 Recuperación de quads"),
        ("p", "Se sueldan los vértices partidos por costuras UV y normales. Para cada arista interior se forma el cuadrilátero candidato con los dos "
              "triángulos que la comparten y se acepta si es casi plano (ángulo diedro ≤ 10°), convexo y con ángulos interiores entre 40° y 140°. "
              "Los candidatos se ordenan por calidad (desviación máxima respecto de 90°) y se emparejan de forma voraz, una aproximación al "
              "matching máximo ponderado, que con 10⁴–10⁵ caras es demasiado costoso de forma exacta. Los exportadores escriben los dos triángulos "
              "de un quad de forma consecutiva; esa señal suma una bonificación y sirve como diagnóstico. El procedimiento es análogo al operador "
              "Tri-to-Quad de QuadLink {quadlink}."),
        ("h2", "7.4 Síntesis de entradas densas"),
        ("bul", [
            "**Entrada real (S1):** se renderizan cuatro vistas del objeto con Blender y se generan mallas con TRELLIS.2, Hunyuan3D 2.1 y TripoSG {trellis2}; {hunyuan21}; {triposg}. "
            "La malla generada se alinea con la de artista mediante ICP con escala y se descarta si la distancia de Chamfer supera un umbral.",
            "**Entrada sintética (S2):** la malla de artista se convierte en campo de distancia sin signo (Open3D), se extrae con marching cubes "
            "{marchingcubes} a 1,5 vóxeles de la superficie y se perturba con ruido normal (0,25 vóxel), suavizado laplaciano (0–3 iteraciones) y, "
            "con probabilidad 0,3, agujeros pequeños. Se usa distancia sin signo porque muchas mallas de artista son abiertas y su SDF no está "
            "definido; el resultado es una cáscara cerrada, como la que producen los generadores. El piloto usa una rejilla de 256³; la versión "
            "final usará 512³ si el cómputo lo permite.",
        ]),
        ("p", "S2 garantiza alineación exacta; S1 aporta la distribución realista de errores. El entrenamiento mezcla ambas fuentes."),
        ("h2", "7.5 Particiones y control de calidad"),
        ("p", "Partición 90/5/5 por objeto y categoría, de modo que ningún objeto ni casi-duplicado aparezca en más de una partición. "
              "La prueba final usa además Toys4K y Google Scanned Objects {toys4k}; {gso}, que no se usan en entrenamiento. "
              "Se revisará manualmente una muestra aleatoria de 300 pares; la concordancia entre dos revisores se medirá con alfa de Krippendorff {krippendorff}."),
        ("h2", "7.6 Ficha del dataset (Datasheet)"),
        ("tab", "Datasheet resumida de QuadSmith-Pairs {datasheets}", ["Sección", "Contenido"], [
            ["Motivación", "Entrenar y evaluar modelos abiertos de retopología quad-dominante."],
            ["Composición", f"Piloto: 89 pares (80/5/4). Meta: ≥ 50 000 pares (malla densa, malla de artista quad-dominante). Tamaño final {PEND}."],
            ["Recolección", "Objaverse/Objaverse-XL vía API; licencias permisivas; fecha de descarga registrada."],
            ["Preprocesamiento", "Filtros F1–F5, recuperación de quads, síntesis S1/S2, normalización al cubo unitario."],
            ["Usos", "Investigación en retopología y generación de mallas. No apto para identificar personas ni para escaneos médicos."],
            ["Distribución", "UIDs, metadatos y scripts en Zenodo con DOI; las mallas se descargan desde la fuente original."],
            ["Mantenimiento", "Versionado semántico; registro de retiros si un autor cambia la licencia."],
        ]),
        ("h2", "7.7 Ejecución piloto (1 de noviembre de 2026)"),
        ("p", "El pipeline se ejecutó sobre 10 de los 160 fragmentos de metadata de Objaverse (50 000 objetos) y una muestra de 300 objetos "
              "estratificada por categoría (semilla 0), en un equipo con GPU RTX 3060 de 12 GB. Las cifras siguientes son mediciones reales del piloto."),
        ("tab", "Embudo de filtrado del piloto", ["Etapa", "Objetos", "Retención"], [
            ["Metadata de 10 fragmentos", "50 000", "—"],
            ["F0 licencia CC0 / BY / BY-SA (sin restricción de edad)", "45 353", "90,7 %"],
            ["F1 400–50 000 triángulos", "25 227", "55,6 %"],
            ["F3 sin indicios de escaneo", "24 502", "97,1 %"],
            ["GLB ≤ 25 MB (candidatos)", "23 414", "95,6 %"],
            ["Muestra descargada (0,71 GB; 0 fallos)", "300", "—"],
            ["Descartados por F2 (aristas no manifold > 1 %)", "57", "19,0 %"],
            ["Descartados por F4 (quads < 0,80)", "154", "51,3 %"],
            ["Aceptados (pares con entrada S2)", "89", "29,7 %"],
        ], "Retención: porcentaje respecto de la etapa anterior; en las tres últimas filas, respecto de los 300 descargados. "
           "De las licencias candidatas, 22 991 son CC BY, 411 CC BY-SA y 12 CC0."),
        ("tab", "Calidad de las mallas objetivo aceptadas (n = 89)", ["Indicador", "Mediana", "Media"], [
            ["Caras", "4 290", "—"],
            ["Proporción de quads", "0,886", "0,896"],
            ["Vértices interiores regulares (valencia 4)", "0,887", "0,810"],
            ["Jacobiano escalado medio de los quads", "0,984", "0,979"],
            ["Razón de aristas de frontera", "0,012", "0,056"],
            ["Quads formados por triángulos consecutivos del GLB", "0,999", "—"],
            ["Caras de la entrada densa S2", "349 642 (p10 127 350; p90 997 732)", "—"],
        ], "Medido con codigo/metricas_malla.py. El 71,9 % de las mallas es manifold a nivel de polígono y el 23,6 % es cerrada."),
        ("fig", "fig_dataset_muestra.png", "Pares del piloto: entrada densa sintética S2 (arriba) y malla de artista quad-dominante recuperada (abajo)", 6.3),
        ("h2", "7.8 Hallazgos del piloto"),
        ("bul", [
            "**Los quads recuperados son los del artista.** El 99,9 % (mediana) de los quads aceptados proviene de dos triángulos consecutivos "
            "del GLB, es decir, del orden del exportador original, no de un emparejamiento geométrico arbitrario.",
            "**F4 es el filtro más exigente.** La mitad de las mallas tiene menos de 80 % de quads recuperables (mediana global 0,755), porque fueron "
            "modeladas con triángulos o n-gonos. Bajar el umbral a 0,70 aumentaría el rendimiento a costa de objetivos menos limpios; se decidirá con la revisión manual.",
            "**Escenas.** 20 de los 89 pares (22 %) quedan marcados como posible escena (edificios, objetos sobre un plano). Se revisarán a mano antes del entrenamiento.",
            "**Rendimiento esperado.** Con 29,7 % de aceptación sobre 23 414 candidatos por cada 50 000 objetos, los 800 000 objetos de Objaverse "
            "darían del orden de 110 000 pares antes de la revisión de escenas (≈ 85 000 después). Es una extrapolación lineal del piloto, no una medición.",
            "**Sin casi-duplicados** en la muestra piloto (89 grupos únicos); la deduplicación cobra importancia a escala completa.",
        ]),
        ("h2", "7.9 Procesamiento completo en Modal (10 fragmentos)"),
        ("p", "El mismo pipeline se ejecutó en contenedores de CPU de Modal (2 núcleos, 6 GiB, hasta 16 en paralelo) sobre los 23 414 candidatos "
              "de los 10 fragmentos, sin GPU. Los resultados se guardan en el volumen persistente openretopo-data (codigo/modal/quadsmith_datos.py). "
              "Además de la malla densa S2, cada par guarda una nube de 65 536 puntos con normales, que es la entrada directa del codificador."),
        ("tab", "Resultado del procesamiento completo", ["Indicador", "Valor"], [
            ["Candidatos procesados", "23 414 (100 %)"],
            ["Aceptados", "6 770 (28,9 %)"],
            ["Descartados por F4 / F2 / F1 / error", "11 824 / 4 706 / 105 / 9"],
            ["Marcados como posible escena", "1 005"],
            ["Pares sin escenas", "5 765 (4 672 grupos de forma únicos)"],
            ["Casi-duplicados agrupados (F5)", "1 239 (se mantienen, pero en la misma partición)"],
            ["Particiones (todos los pares)", "6 125 entrenamiento / 318 validación / 327 prueba"],
            ["Caras del objetivo / proporción de quads (medianas)", "3 526 / 0,897"],
            ["Caras de la entrada densa S2 (mediana)", "387 440"],
            ["Tiempo por objeto (media)", "3,6 s; 100,7 min de reloj en total"],
        ], "Costo estimado del procesamiento con la tarifa publicada de Modal: menos de USD 5 de CPU. El volumen (datos y 46,5 GB de pesos) "
           "está dentro de 1 TiB de almacenamiento gratuito mensual."),
        ("h2", "7.10 Tokenización BPT-Q del dataset (paso 1)"),
        ("p", "Las 6 770 mallas objetivo se convirtieron en secuencias con BPT-Q (codigo/tokenizacion/bpt_q.py), una extensión propia de BPT {bpt}: "
              "conserva su cuantización a 7 bits, los bloques 8³ × 16³ y los parches alrededor de un vértice central, y marca el vértice opuesto de cada quad "
              "con un rango propio de tokens de desplazamiento, de modo que la marca no alarga la secuencia. Los primeros 5 120 tokens coinciden con BPT, "
              "lo que permite inicializar desde sus pesos."),
        ("tab", "Resultados de la tokenización (5 765 pares sin escenas salvo indicación)", ["Indicador", "Valor"], [
            ["Ida y vuelta exacta (vértices y caras, 6 770 mallas)", "100 %"],
            ["Longitud BPT-Q: mediana / p90 / máximo", "5 967 / 22 177 / 74 165 tokens"],
            ["Mallas por encima de 8 192 / 10 000 tokens", "37,3 % / 31,5 %"],
            ["Tokens por época (partición de entrenamiento)", "49,0 M"],
            ["BPT-Q frente a BPT original (89 mallas del piloto, mediana del cociente)", "0,81 (19 % más corto)"],
            ["Caras perdidas al cuantizar a 7 / 8 / 9 / 10 bits (mediana)", "24,4 % / 8,2 % / 1,8 % / 0,3 %"],
            ["Mallas que pierden ≤ 5 % de caras a 7 / 8 / 9 / 10 bits", "1 314 / 2 481 / 3 605 / 4 487"],
            ["Tiempo en Modal (CPU)", "3,9 min de reloj (16 contenedores)"],
        ], "La orientación de cada cara solo se conserva cuando el abanico tiene bobinado coherente (25,8 % de las mallas del piloto); como en BPT, "
           "se corrige al decodificar. Las caras perdidas son las que se degeneran o se repiten al fusionar vértices en la grilla."),
        ("p", "**Hallazgo.** La cuantización de 7 bits de BPT no representa con fidelidad la mayoría de las mallas de artista del dataset: solo 1 314 de "
              "5 765 pierden 5 % de caras o menos. A 9 bits (512 niveles, la elección del Lab 9) la cifra sube a 3 605. Entrenar a 7 bits enseñaría "
              "mallas con caras colapsadas; hay que decidir entre filtrar el dataset o ampliar la cuantización, aunque esto último reduce lo que se "
              "aprovecha de la inicialización desde BPT."),
        ("h2", "7.11 Decisión: cuantización a 9 bits"),
        ("p", "Se eligió ampliar la cuantización a 9 bits (512 niveles por eje) en lugar de filtrar el dataset a 7 bits, que habría dejado 1 314 mallas. "
              "BPT-Q se hizo configurable y se compararon localmente tres divisiones de la grilla de 512 niveles en bloques y desplazamientos sobre las "
              "89 mallas del piloto."),
        ("tab", "BPT-Q a 7 y 9 bits en las 89 mallas del piloto (medianas)", ["Configuración", "Vocabulario", "Caras perdidas", "Tokens por malla", "Tokens por cara", "> 8 192 tokens"], [
            ["7 bits, 8³ × 16³ (BPT)", "9 217", "26,6 %", "5 976", "3,04", "37,1 %"],
            ["9 bits, 32³ × 16³", "73 729", "3,0 %", "11 060", "3,77", "57,3 %"],
            ["9 bits, 16³ × 32³ (elegida)", "73 729", "3,0 %", "10 448", "3,38", "55,1 %"],
            ["9 bits, 8³ × 64³", "525 313", "3,0 %", "9 782", "3,06", "53,9 %"],
        ], "Ida y vuelta exacta en las 89 mallas con las cuatro configuraciones. La orientación se conserva en el 50,6 % de las mallas a 9 bits "
           "(25,8 % a 7 bits). Fuente: codigo/tokenizacion/prueba_ida_vuelta.py --bits --despl."),
        ("p", "**Lectura.** A 9 bits las secuencias casi se duplican, sobre todo porque se conservan más caras (mediana de 3 199 frente a 1 937 por malla); "
              "por cara el aumento es de 11 %. La división 16³ × 32³ es la más corta con un vocabulario manejable; 8³ × 64³ ahorra otro 6 % a cambio "
              "de un vocabulario siete veces mayor. Consecuencias: (1) los tokens dejan de coincidir con los de BPT, por lo que la inicialización "
              "desde sus pesos solo puede reutilizar las capas internas, no las embeddings; (2) los tokens se guardan en int32; (3) más de la mitad de "
              "las mallas supera el contexto de 8 192, lo que refuerza el entrenamiento por ventanas truncadas."),
        ("tab", "Tokenización a 9 bits (16³ × 32³) del dataset completo (5 765 pares sin escenas salvo indicación)", ["Indicador", "7 bits", "9 bits"], [
            ["Ida y vuelta exacta (6 770 mallas)", "100 %", "100 %"],
            ["Tokens por malla: mediana / p90", "5 967 / 22 177", "9 562 / 38 062"],
            ["Mallas por encima de 8 192 / 10 000 tokens", "37,3 % / 31,5 %", "56,6 % / 48,3 %"],
            ["Tokens por época (partición de entrenamiento)", "49,0 M", "79,6 M"],
            ["Caras perdidas por cuantización (mediana)", "24,4 %", "1,8 %"],
            ["Tiempo en Modal (CPU, 16 contenedores)", "3,9 min", "6,0 min"],
        ], "Tokens en /vol/tokens/bptq9 (int32); los de 7 bits se conservan en /vol/tokens/bptq7."),
        ("h2", "7.12 Siguientes pasos"),
        ("num", [
            "Revisión manual de una muestra de pares, incluidas las posibles escenas, con dos revisores y alfa de Krippendorff.",
            "Ampliar a más fragmentos: la meta de 50 000 pares requiere del orden de 80–90 de los 160 (extrapolación lineal).",
            "Generar las entradas reales S1 con TripoSG, TRELLIS.2 y Hunyuan3D 2.1, cuyos pesos ya están en el volumen (requiere GPU).",
        ]),
    ])

# ---------------------------------------------------------------- LAB 8
lab(8, "Líneas_base_clásicas_y_neuronales_de_retopología",
    "Informe de líneas base: remallado clásico y generadores neuronales preentrenados",
    "Definir y configurar las líneas base contra las que se comparará el modelo propuesto, sin entrenamiento propio.",
    [
        ("h2", "8.1 Rol de las líneas base"),
        ("p", "En el proyecto anterior este laboratorio cubría el aprendizaje automático tradicional (TF-IDF y SVM). Su equivalente en retopología son los "
              "métodos geométricos clásicos, que no aprenden de datos y fijan el piso de comparación, junto con los generadores neuronales abiertos usados sin reentrenar."),
        ("tab", "Líneas base y configuración", ["Método", "Tipo", "Configuración prevista", "Salida"], [
            ["QEM {qem}", "Simplificación", "Colapso de aristas hasta el presupuesto; preservar bordes", "Triángulos"],
            ["Instant Meshes {instantmeshes}", "Campo orientado + posición", "Modo quad 4-RoSy/4-PoSy; caras objetivo = presupuesto", "Quad-dominante"],
            ["QuadriFlow {quadriflow}", "Campo + flujo de costo mínimo", "Integrado en Blender (Remesh → QuadriFlow); preservar bordes afilados", "Solo quads"],
            ["QuadWild {quadwild}", "Por líneas de rasgo", "Parámetros por defecto del autor", "Quad-dominante"],
            ["MeshAnything V2 {meshanythingv2}", "Neuronal AR", "Pesos oficiales; nube de puntos de 8 192 puntos con normales", "Triángulos (≤ 1 600)"],
            ["BPT {bpt}", "Neuronal AR", "Pesos oficiales; condición por nube de puntos", "Triángulos"],
            ["DeepMesh {deepmesh}", "Neuronal AR + DPO", "Pesos oficiales", "Triángulos"],
            ["Tripo Smart Mesh {digitalproduction}", "Comercial cerrado", "API oficial; modo quad con el mismo presupuesto", "Quad-dominante"],
        ]),
        ("h2", "8.2 Conversión triángulo → quad"),
        ("p", "Para comparar los generadores de triángulos en modo quad se aplica la misma recuperación de quads del Lab 7. Esta es precisamente la "
              "estrategia que {quadgpt:n} critican por producir topología pobre; incluirla permite medir esa diferencia."),
        ("h2", "8.3 Protocolo de ejecución"),
        ("bul", [
            "Cada línea base procesa las 200 mallas de prueba con presupuestos de 1 000, 5 000 y 10 000 caras.",
            "Los tiempos se miden en la misma máquina, con la GPU dedicada y tres repeticiones.",
            "Las fallas (sin salida o malla vacía) se registran como tales; no se reemplazan por reintentos con otros parámetros.",
            "El uso de la API de Tripo se ajustará a sus términos de servicio; las salidas se usan solo para evaluación y no para entrenar.",
        ]),
        ("h2", "8.4 Estado"),
        ("p", "Se ejecutaron en Modal, sin entrenamiento, QEM, Instant Meshes, MeshAnything V2 y BPT (codigo/modal/quadsmith_lineabase.py). "
              "Desviaciones del protocolo de 8.3: el presupuesto es el número de caras de la malla del artista (QEM recibe sus triángulos), no tres niveles fijos; "
              "los métodos clásicos procesaron los 278 objetos de prueba sin posibles escenas y los neuronales una submuestra fija de 50 (semilla 0) por costo; "
              "hubo una sola repetición. QuadriFlow y QuadWild-BiMDF se añadieron después sobre la misma submuestra de 50; DeepMesh y Tripo quedan " + PEND + ". Se añadió LATO.2 {lato2} (julio de 2026, "
              "código y pesos MIT), un generador por flujos de vértices y topología que reconstruye la malla con 200–5 000 vértices: se ejecutará "
              "en la GPU local (8 GB de VRAM) sobre los mismos 49 objetos con el ejecutor de ComfyUI-LATO2 (codigo/lineabase/lato2_local.py), "
              "con el número de vértices del artista como presupuesto. Su código divide los anillos de 4 vértices en dos triángulos, así que "
              "su salida es triangular. Resultados " + PEND + "."),
        ("tab", "Ejecución de las líneas base", ["Método", "Objetos", "Salidas válidas", "Hardware", "Tiempo por malla"], [
            ["QEM (Open3D)", "278", "278", "CPU", "≈5–8 s (piloto local)"],
            ["Instant Meshes (PyNanoInstantMeshes 0.0.3)", "278", "266 (12 superaron el límite de 180 s)", "CPU", "≈1 s (piloto local)"],
            ["MeshAnything V2 (350M)", "50", "50", "L40S, lote 16, fp16", "28 s"],
            ["BPT (bpt-8-16-500m)", "50", "50 (76 % sin token de fin a los 10 000 tokens)", "L40S, lote 16, bf16", "66 s"],
            ["QuadriFlow (modo quad de Blender)", "50", "43 (1 superó 600 s; 6 sin archivo de salida)", "CPU, 2 núcleos", "12 s"],
            ["QuadWild-BiMDF (base de QRemeshify)", "50", "48 (2 superaron el límite)", "CPU, 2 núcleos", "186 s"],
        ], "BPT se ejecutó en bf16 y no en el fp16 de sus autores porque con lotes mayores que 1 el fp16 produjo probabilidades NaN. DeepMesh no se incluyó: "
           "su inferencia requiere compilar extensiones de FlashAttention desde el código fuente."),
        ("p", "Costo aproximado del paso 2 con la tarifa publicada de Modal: unos USD 3 de GPU (≈1,4 h de L40S) y menos de USD 2 de CPU, incluida una "
              "ejecución de Instant Meshes que quedó bloqueada y se detuvo manualmente. Los resultados están en el Lab 13."),
    ])

# ---------------------------------------------------------------- LAB 9
lab(9, "Diseño_del_entrenamiento_del_transformer_autorregresivo",
    "Informe de diseño del modelo profundo: transformer autorregresivo y ajuste por preferencias",
    "Especificar la arquitectura, la tokenización, las fases de entrenamiento y las ablaciones del modelo propuesto.",
    [
        ("h2", "9.1 Arquitectura"),
        ("tab", "Configuración propuesta (versión base)", ["Componente", "Elección", "Fundamento"], [
            ["Codificador de forma", "Perceiver/VecSet sobre 16 384 puntos con normales → 2 048 tokens latentes", "{vecset:n}; {meshanything:n}"],
            ["Condición de imagen (opcional)", "Rasgos DINOv2 de la imagen de origen por atención cruzada", "{dinov2}"],
            ["Decodificador", "Transformer hourglass de 24 capas, d = 1 024, ~400 M parámetros", "{hourglass}; {meshtron}"],
            ["Tokenización", "Bloques y parches tipo BPT + token de tipo de cara (tri/quad)", "{bpt}; {quadgpt}"],
            ["Cuantización", "Coordenadas a 512 niveles por eje", "Compromiso entre precisión y vocabulario"],
            ["Control", "Token de presupuesto (6 niveles) al inicio de la secuencia", "Control de densidad de {meshtron:n}"],
            ["Inferencia", "Atención de ventana deslizante y muestreo con orden forzado", "{meshtron}"],
        ]),
        ("h2", "9.2 Fases de entrenamiento"),
        ("num", [
            "**Preentrenamiento** con entropía cruzada sobre pares S1+S2, secuencias truncadas, AdamW, tasa de aprendizaje 1e-4 con calentamiento y decaimiento coseno, bfloat16.",
            "**Ajuste por preferencias (DPO)** {dpo}: para cada entrada se generan 4 candidatos; se forman pares ganador/perdedor con una recompensa "
            "R = w₁·quads + w₂·vértices regulares + w₃·(1 − BER) − w₄·Chamfer. La variante enmascarada por cara sigue a {meshrft:n}.",
            "**Alternativa de bajo costo:** ajuste con LoRA {lora} de un modelo abierto preentrenado (BPT o DeepMesh), añadiendo los tokens de quad y presupuesto.",
        ]),
        ("h2", "9.3 Ablaciones"),
        ("tab", "Ablaciones planificadas", ["Id", "Variante", "Pregunta"], [
            ["A1", "Tokenización solo triángulos + conversión posterior", "¿Aporta la tokenización quad nativa?"],
            ["A2", "Sin token de presupuesto", "¿Mejora el control de densidad?"],
            ["A3", "Sin rasgos de imagen", "¿Ayuda la imagen a resolver ambigüedades?"],
            ["A4", "Sin DPO", "¿Cuánto aporta el ajuste por preferencias? (HE2)"],
            ["A5", "Solo S2 (sintético) en entrenamiento", "¿Es necesaria la entrada real de los generadores?"],
        ]),
        ("h2", "9.4 Estado"),
        ("p", "El tokenizador quad está implementado y verificado (BPT-Q, Lab 7). Marca el tipo de cara sin alargar la secuencia, en lugar del token de "
              "tipo de cara previsto en 9.1, y es 19 % más corto que BPT sobre las mismas mallas. La primera versión usaba 7 bits para reutilizar los pesos de "
              "BPT, pero a esa resolución se pierde una mediana de 24 % de caras (Lab 7). Se adoptó la cuantización de 512 niveles de 9.1, con bloques "
              "16³ y desplazamientos 32³ (73 729 tokens); la verificación local está en el Lab 7, 7.11."),
        ("p", "**Piloto de entrenamiento (paso 3).** Se implementó el entrenamiento (codigo/entrenamiento y codigo/modal/quadsmith_entrenamiento.py) "
              "reutilizando la arquitectura de BPT: codificador miche-256 y decodificador de 24 capas, d = 1 024. Se copiaron de bpt-8-16-500m 796 tensores; "
              "las embeddings de token y la capa de salida son nuevas por el vocabulario de 9 bits. El modelo tiene 852 M parámetros, de los que unos 150 M "
              "corresponden a las embeddings y a la capa de salida. El piloto entrenó 30 minutos en una H100 con la configuración de la fase 1."),
        ("tab", "Piloto de entrenamiento en una H100 (30 min, 627 pasos de 65 536 tokens)", ["Indicador", "Valor"], [
            ["Pérdida de validación (274 mallas): inicio / 15 min / 30 min", "11,23 / 10,15 / 9,61 nats por token"],
            ["Acierto de token en validación al final", "0,24 %"],
            ["Épocas recorridas", "0,50"],
            ["Velocidad medida", "≈26 300 tokens/s (MFU ≈ 12 %)"],
            ["Memoria máxima", "46,8 GB de 80 GB (micro-lote de 16 384 tokens)"],
        ], "La pérdida inicial coincide con la de una predicción uniforme sobre 73 729 tokens (ln 73 729 ≈ 11,21). Un primer intento falló por falta "
           "de memoria con micro-lotes de 32 768 tokens y por una carga de datos de 13,6 min con la GPU ociosa; ambas cosas se corrigieron."),
        ("p", "**Lectura.** El modelo aprende y no hay sobreajuste: la pérdida de entrenamiento (9,56) y la de validación (9,61) son casi iguales. "
              "Pero aún está lejos de generar mallas, porque acierta menos de 1 token de cada 400. La velocidad real es unas tres veces menor que la "
              "supuesta en el Lab 5 (MFU de 25–40 %). Con ella, 20 épocas costarían unas 20 h de H100, unos USD 78. Antes de la fase 1 conviene acelerar "
              "el entrenamiento. Resultados del modelo " + PEND + "."),
        ("p", "**Optimización de la velocidad.** Un perfil en la RTX 3060 mostró que el paso estaba limitado por la CPU, no por la GPU: lanzar "
              "las operaciones desde Python tomaba más que calcularlas (0,87 s frente a 0,67 s por paso), y el bucle sincronizaba con la GPU en cada "
              "micro-lote, de modo que ambas no trabajaban a la vez. La sospecha inicial, que las memorias kv de BPT impedían la atención eficiente, "
              "se descartó: x-transformers ya usa un núcleo eficiente en memoria. Se eliminaron las sincronizaciones, los lotes se preparan en un "
              "hilo en paralelo, se actualizó torch a 2.5 y se compiló el decodificador con torch.compile. Se midió en una H100 (11,5 min, ≈USD 0,8)."),
        ("tab", "Velocidad de entrenamiento en una H100 con la configuración de la fase 1", ["Variante", "Tokens/s", "Memoria máx.", "Fase 1, 20 épocas"], [
            ["Piloto (torch 2.1, sincronización por micro-lote)", "26 300", "46,8 GB", "≈19,7 h (USD 78)"],
            ["Sin sincronizaciones + torch 2.5, micro-lote 16 384", "30 800", "50,7 GB", "≈16,8 h (USD 66)"],
            ["+ torch.compile, micro-lote 16 384", "37 300", "44,4 GB", "≈13,9 h (USD 55)"],
            ["+ torch.compile, micro-lote 24 576", "38 500", "55,4 GB", "≈13,4 h (USD 53)"],
        ], "Mediana de las ventanas de 10 pasos, sin la primera (compilación). 20 épocas = 1 863 M tokens de ventana; precio de H100 en Modal "
           "USD 3,95/h. El aprovechamiento sigue siendo bajo (≈16 % de MFU), así que aún hay margen. La fase 1 guarda pesos, optimizador, paso y "
           "tokens vistos cada 1 000 pasos y se reanuda desde ese estado si la corrida llega al límite de 24 h de Modal."),
        ("h2", "9.5 Resultados de la fase 1 (ajuste fino)"),
        ("p", "La fase 1 se completó el 6 de noviembre de 2026: 28 428 pasos de 65 536 tokens con la configuración de 9.4 (micro-lotes de 24 576 "
              "tokens, decodificador compilado), inicializada desde BPT. El contenedor se reinició dos veces sin error registrado (tras los pasos "
              "3 000 y 9 000), y en ambas el entrenamiento se reanudó desde el último estado guardado, lo que validó en la práctica el mecanismo de "
              "reanudación."),
        ("fig", "fig_curvas_fase1.png", "Pérdida y acierto de token durante la fase 1", 6.3,
         "Las líneas punteadas marcan los dos reinicios del contenedor. Escala logarítmica en la pérdida."),
        ("tab", "Resultados de la fase 1 (validación: 274 mallas, 1,43 M tokens)", ["Indicador", "Valor"], [
            ["Pérdida de validación: inicio / paso 9 000 / mejor (paso 24 000) / final", "11,23 / 1,62 / 1,160 / 1,165 nats por token"],
            ["Acierto de token en validación: final", "77,3 %"],
            ["Pérdida y acierto de entrenamiento al final", "0,38 nats por token / 91,4 %"],
            ["Tokens procesados", "2 092 M (22,5 épocas de ventanas)"],
            ["Velocidad mediana", "38 300 tokens/s"],
            ["Tiempo de contenedor / costo aproximado", "16,1 h / ≈USD 78 (GPU, CPU y memoria)"],
        ], "Pesos finales en /vol/entrenamiento/fase1/modelo.pt (volumen openretopo-data); registro completo en "
           "datos/entrenamiento/fase1_registro.jsonl."),
        ("p", "**Lectura.** (1) El modelo aprende la gramática de BPT-Q: el acierto de token en validación pasa de 0 a 77 %. (2) La pérdida de "
              "validación se estanca desde el paso ~16 000 (unas 12 épocas) en torno a 1,17, mientras la de entrenamiento sigue bajando hasta 0,38: "
              "hay sobreajuste, esperable con 5 213 mallas y sin aumentación geométrica. Las últimas 8 épocas no mejoraron la validación, así que "
              "con detención temprana el costo habría sido cercano a la mitad. (3) El acierto por token no basta para juzgar las mallas: un solo "
              "token erróneo puede romper una cara, y la generación es autorregresiva, así que los errores se acumulan. La calidad real se medirá al "
              "generar mallas del conjunto de prueba y evaluarlas como las líneas base (Lab 13). Para eso falta implementar la generación con "
              "ventana deslizante, que se describe en 9.6."),
        ("h2", "9.6 Generación"),
        ("p", "La generación está en codigo/entrenamiento/generacion.py y aplica las siguientes técnicas:"),
        ("bul", [
            "Caché kv: en cada paso solo se procesa el token nuevo.",
            "Gramática de BPT-Q: se enmascaran los tokens que no pueden seguir al anterior, para que toda secuencia sea decodificable.",
            "Ventana deslizante como en Meshtron: al llenarse la ventana de 8 192 tokens, cada secuencia continúa desde su último inicio de "
            "parche con a lo sumo media ventana de contexto, igual que las ventanas de entrenamiento.",
            "Relleno a la izquierda: permite generar en lotes aunque cada secuencia conserve un contexto distinto.",
            "Muestreo como BPT: temperatura 0,5, top-k 50 y top-p 0,95.",
            "Bloqueo opcional de repeticiones: prohíbe el token que completaría un n-grama ya escrito en la misma secuencia (añadido tras "
            "observar bucles; n = 16, porque los n-gramas cortos se repiten con normalidad en BPT-Q).",
        ]),
        ("p", "Se verificó en la RTX 3060 con un modelo pequeño de pesos aleatorios. (1) La log-probabilidad de una secuencia con caché coincide "
              "con la de la pasada completa (diferencia 1e-3 sobre 3 400 nats). (2) El relleno a la izquierda no altera la salida "
              "(diferencia 7e-7). (3) Las secuencias muestreadas con la gramática se decodifican en mallas. Dentro de un lote, la ventana se "
              "reinicia a la vez para todas las secuencias, así que el contexto de cada una depende del lote; es una decisión de diseño "
              "documentada, no un error."),
        ("p", "**Ejecución (18 y 19 de noviembre de 2026).** El primer intento sobre la submuestra de 50 objetos de prueba (L40S, lotes de 16) "
              "falló a los 12 min por falta de memoria al reiniciar la ventana: rellenar a la izquierda el lote completo exige una máscara de "
              "atención explícita que impide la atención eficiente (pidió 8 GB sobre los ~40 GB ocupados). Se corrigió procesando cada secuencia "
              "sola y juntando después sus cachés; en la RTX 3060 la corrección dio los mismos resultados (diferencias ~1e-6) y redujo la memoria "
              "del reinicio de 16,8 a 9,0 GB con 4 secuencias. El segundo intento generó dos lotes completos (32 mallas, 15 y 49 min) y se canceló "
              "durante el tercero al cerrarse la sesión desde la que se lanzó, por lo que faltan las 18 mallas de secuencias más largas. Costo "
              "aproximado de ambos intentos: USD 3,8. Las mallas se evaluaron en local (Lab 13, 13.4)."),
        ("p", "**Prueba de muestreo (20 de noviembre de 2026).** Como casi todas las mallas cayeron en bucles de repetición, se regeneraron "
              "los 16 objetos más cortos con cuatro configuraciones (temperatura 0,5, 0,8 y 1,0, y 0,8 con bloqueo de 16-gramas), guardando los "
              "tokens. Para que la corrida no dependiera de la sesión local, la aplicación se desplegó en Modal y la función se lanzó con spawn. "
              "Tomó ≈1 h en una L40S (≈USD 2,5). Los bucles empiezan, en la mediana, en el token 261, siempre antes del primer reinicio de "
              "ventana, así que no los causa la ventana deslizante. La temperatura 1,0 es la mejor configuración, con un F-score mediano de "
              "0,12, insuficiente. Detalle en el Lab 13, 13.4.1."),
    ])

# ---------------------------------------------------------------- LAB 10
lab(10, "Presentación_del_artefacto_integración_GitHub_y_evaluación_AHP",
    "Presentación del artefacto desplegado, integración en GitHub y evaluación multicriterio AHP",
    "Definir el despliegue del artefacto y el modelo de decisión multicriterio para elegir la configuración de producción.",
    [
        ("h2", "10.1 Componentes de despliegue"),
        ("bul", [
            "**API REST (FastAPI):** endpoint POST /retopo que recibe la malla y el presupuesto y devuelve la malla y sus métricas (Lab 2).",
            "**Demostración web (Gradio en Hugging Face Spaces):** carga de imagen o malla y vista 3D del resultado.",
            "**Complemento de Blender:** panel con presupuesto de caras y modo quad que llama a la API o al modelo local.",
            "**Integración continua (GitHub Actions):** pruebas de las métricas y de la serialización de tokens en cada commit.",
        ]),
        ("h2", "10.2 Evaluación multicriterio AHP"),
        ("p", "La configuración de producción (tamaño de modelo, cuantización y longitud de ventana) se elegirá con AHP {saaty}. "
              "Los pesos siguientes se calcularon con el script codigo/ahp.py a partir del juicio preliminar del investigador; "
              "se reemplazarán por la agregación de juicios de al menos tres artistas técnicos."),
        ("tab", "Pesos AHP preliminares de los criterios", ["Criterio", "Peso"], [
            ["Calidad topológica", "0,425"],
            ["Fidelidad geométrica", "0,270"],
            ["Controlabilidad del presupuesto de caras", "0,169"],
            ["Latencia de inferencia", "0,068"],
            ["Costo computacional (VRAM)", "0,068"],
        ], "λmáx = 5,062; IC = 0,016; RC = 0,014 < 0,10, por lo que la matriz es consistente."),
        ("p", f"Las alternativas a puntuar (modelo base, modelo cuantizado a 8 bits y modelo destilado) se evaluarán con los resultados del Lab 13. Puntuaciones {PEND}."),
    ])

# ---------------------------------------------------------------- LAB 11
lab(11, "Metodología_de_investigación_aplicada",
    "Informe detallado de la metodología de investigación aplicada",
    "Documentar tipo, enfoque, diseño, población, muestra, técnicas, procedimiento y aspectos éticos.",
    [
        ("h2", "11.1 Tipo, enfoque y diseño"),
        ("p", "Investigación aplicada, de enfoque cuantitativo y alcance explicativo. Diseño experimental computacional con medidas repetidas por objeto, "
              "enmarcado en DSR {hevner}; {peffers}. El paradigma es pospositivista: las hipótesis se formulan de modo refutable {popper}."),
        ("h2", "11.2 Unidad de análisis, población y muestra"),
        ("p", "Unidad de análisis: un objeto 3D procesado por un método de retopología con un presupuesto de caras. Población: objetos 3D de artista con "
              "licencia permisiva disponibles en Objaverse/Objaverse-XL y datasets de prueba. Muestra de prueba: 200 objetos estratificados por categoría "
              "(100 de Toys4K y 100 de Google Scanned Objects), tamaño justificado en el Lab 12. Muestra del estudio perceptual: 30 objetos y al menos 8 artistas 3D."),
        ("h2", "11.3 Técnicas e instrumentos"),
        ("tab", "Técnicas e instrumentos", ["Técnica", "Instrumento", "Variable"], [
            ["Medición automática", "metricas_malla.py (Chamfer, Hausdorff, NC, F-score, quads, valencia, jacobiano, manifold)", "VD1, VD2"],
            ["Registro de inferencia", "Logs con tiempo y VRAM (torch.cuda.max_memory_allocated)", "VD3"],
            ["Evaluación experta ciega", "Formulario web con orden aleatorio y métodos anonimizados", "VD4"],
            ["Análisis documental", "Protocolo PRISMA (Lab 6)", "Antecedentes"],
        ]),
        ("h2", "11.4 Procedimiento"),
        ("num", [
            "Construir el dataset y sus particiones (Lab 7).",
            "Ejecutar las líneas base (Lab 8).",
            "Entrenar el modelo y sus ablaciones (Lab 9).",
            "Calcular métricas para todos los métodos y presupuestos (Lab 13).",
            "Aplicar las pruebas estadísticas (Lab 12).",
            "Realizar el estudio perceptual y la decisión AHP (Lab 10).",
        ]),
        ("h2", "11.5 Aspectos éticos"),
        ("bul", [
            "Respeto de licencias: solo objetos con licencias que permiten derivados; atribución a los autores en el Datasheet.",
            "Participantes del estudio perceptual: consentimiento informado, participación voluntaria y datos anonimizados.",
            "Uso de servicios comerciales conforme a sus términos de servicio.",
            "Declaración del uso de herramientas de IA en la redacción (Lab 14).",
        ]),
    ])

# ---------------------------------------------------------------- LAB 12
lab(12, "Plan_de_análisis_estadístico_e_inferencia",
    "Plan de análisis estadístico: normalidad, significancia e intervalos de confianza",
    "Especificar las pruebas estadísticas, el tamaño de muestra y la correspondencia con las hipótesis.",
    [
        ("h2", "12.1 Pruebas"),
        ("tab", "Pruebas por hipótesis", ["Hipótesis", "Variable", "Prueba", "Decisión"], [
            ["HE2", "Topology Score, BER", "Wilcoxon de rangos con signo {wilcoxon} (modelo vs. sin DPO)", "p < 0,05"],
            ["HE3", "% vértices regulares", "Friedman {friedman} + post hoc Wilcoxon con Holm {holm}", "p ajustado < 0,05"],
            ["HE3", "Chamfer L1", "No inferioridad: IC 95 % bootstrap de la razón de medianas vs. QuadriFlow {bootstrap}", "Límite superior < 1,10"],
            ["HE3", "Manifold y cerrada (binarias)", "McNemar pareado", "p < 0,05"],
            ["HE4", "Puntuación de artistas", "IC 95 % de la diferencia de medias vs. Tripo", "Límite inferior > −0,5"],
            ["—", "Concordancia de artistas", "Alfa de Krippendorff {krippendorff}", "α ≥ 0,667"],
        ]),
        ("p", "La normalidad de las diferencias pareadas se evaluará con Shapiro-Wilk {shapiro}; se espera que las distancias sean asimétricas, "
              "por lo que las pruebas principales son no paramétricas, como recomienda {demsar:n} para comparar métodos sobre múltiples conjuntos. "
              "El tamaño del efecto se reportará con delta de Cliff {cliff}."),
        ("h2", "12.2 Tamaño de muestra"),
        ("p", "El tamaño se calculó con el script codigo/tamano_muestra.py (prueba t pareada, potencia 0,80, bilateral), dividido entre la eficiencia "
              "relativa asintótica conservadora de Wilcoxon (0,864) y con corrección de Bonferroni para seis comparaciones:"),
        ("tab", "Objetos de prueba necesarios", ["Tamaño de efecto d", "α = 0,05", "α = 0,05/6"], [
            ["0,3 (pequeño)", "104", "160"],
            ["0,5 (mediano)", "39", "61"],
            ["0,8 (grande)", "17", "26"],
        ], "Con 200 objetos se cubre incluso el efecto pequeño con corrección por comparaciones múltiples."),
        ("h2", "12.3 Estado"),
        ("p", f"Plan aprobado; ejecución {PEND}. No se han calculado estadísticos sobre datos experimentales."),
    ])

# ---------------------------------------------------------------- LAB 13
lab(13, "Consolidado_de_resultados_métricas_y_análisis_de_errores",
    "Informe consolidado de resultados: métricas, verificación del instrumento y análisis de errores",
    "Verificar el instrumento de medición y reportar los resultados de las líneas base; los resultados del modelo quedan pendientes del entrenamiento.",
    [
        ("h2", "13.1 Equivalencia de métricas"),
        ("p", "Las métricas de clasificación del proyecto anterior (accuracy, F1 y AUC-ROC) no aplican a la generación de mallas. Se sustituyen por métricas "
              "de fidelidad geométrica (Chamfer, Hausdorff, consistencia de normales y F-score) y de calidad topológica, en línea con {meshrft:n} y {qmagic:n}."),
        ("h2", "13.2 Verificación del instrumento"),
        ("p", "El script metricas_malla.py se verificó con una prueba de humo (codigo/prueba_metricas.py): referencia = icosfera triangulada de 20 480 caras; "
              "candidata = esfera de cubo proyectado de 864 quads. Los valores coinciden con lo esperado analíticamente (8 singularidades de valencia 3, "
              "característica de Euler 2, superficie cerrada y manifold). Es una verificación del instrumento, no un resultado experimental."),
        ("tab", "Salida de la prueba de humo del instrumento", ["Métrica", "Valor"], [
            ["Chamfer L1", "0,0043"], ["Hausdorff", "0,0160"], ["Consistencia de normales", "0,998"], ["F-score@0,01", "0,993"],
            ["Proporción de quads", "1,000"], ["Vértices regulares (valencia 4)", "0,991"], ["Singularidades", "8"],
            ["Jacobiano escalado medio / mínimo", "0,966 / 0,867"], ["Manifold / cerrada", "Sí / Sí"], ["Reducción de caras", "95,8 %"],
        ]),
        ("h2", "13.3 Resultados de las líneas base (sin entrenamiento)"),
        ("p", "Cada malla se normaliza a su propia caja envolvente antes de medir distancias, como en el script de evaluación de BPT; la referencia es la "
              "malla del artista. Se reportan medianas sobre los 49 objetos que tienen salida de los cuatro métodos."),
        ("tab", "Fidelidad geométrica frente a la malla del artista (49 objetos, medianas)", ["Método", "Chamfer L1", "Hausdorff", "Consist. normales", "F-score@0,01"], [
            ["QEM", "0,0063", "0,0189", "0,952", "0,864"],
            ["Instant Meshes", "0,0072", "0,0405", "0,901", "0,781"],
            ["MeshAnything V2", "0,0081", "0,0915", "0,873", "0,831"],
            ["BPT", "0,0535", "0,2738", "0,675", "0,224"],
            ["QuadSmith", "ver 13.4", "", "", ""],
        ]),
        ("tab", "Calidad topológica (49 objetos, medianas; manifold en porcentaje de mallas)", ["Método", "Caras", "Quads", "Vért. valencia 4", "Jacobiano esc. medio", "Manifold"], [
            ["Malla del artista (referencia)", "4 104", "0,884", "0,917", "0,977", "81,6 %"],
            ["QEM", "8 192 (triángulos)", "0,000", "0,068", "—", "100 %"],
            ["Instant Meshes", "2 505", "1,000", "0,909", "0,921", "49,0 %"],
            ["MeshAnything V2", "1 675", "0,000", "0,042", "—", "6,1 %"],
            ["BPT", "2 697", "0,000", "0,032", "—", "10,2 %"],
            ["QuadSmith", "ver 13.4", "", "", "", ""],
        ], "Sobre los 278 objetos de prueba los métodos clásicos dan valores similares: QEM, F-score 0,899 y 100 % manifold; Instant Meshes, F-score 0,784, "
           "quads 1,000 y 66,9 % manifold (266 objetos). La conversión triángulo → quad del Lab 8.2 aún no se aplicó."),
        ("tab", "Seis líneas base sobre los 40 objetos con salida válida de todas (medianas; manifold en porcentaje de mallas)",
         ["Método", "F-score@0,01", "Chamfer L1", "Caras", "Quads", "Vért. valencia 4", "Jacobiano esc.", "Manifold"], [
            ["Malla del artista (referencia)", "—", "—", "3 236", "0,881", "0,906", "0,975", "77,5 %"],
            ["QEM", "0,867", "0,0064", "6 128", "0,000", "0,076", "—", "100 %"],
            ["Instant Meshes", "0,782", "0,0069", "2 482", "1,000", "0,920", "0,929", "47,5 %"],
            ["QuadriFlow", "0,779", "0,0068", "3 114", "1,000", "0,958", "0,950", "100 %"],
            ["QuadWild-BiMDF", "0,868", "0,0062", "31 526", "1,000", "0,876", "0,734", "87,5 %"],
            ["MeshAnything V2", "0,825", "0,0092", "1 481", "0,000", "0,041", "—", "7,5 %"],
            ["BPT", "0,233", "0,0482", "2 752", "0,000", "0,033", "—", "7,5 %"],
        ], "QuadriFlow recibe como presupuesto las caras del artista (-f). QuadWild-BiMDF no admite un número de caras: se ejecutó con su "
           "configuración de ejemplo, se recalibró scaleFact una vez y su entrada se redujo antes a 50 000 triángulos con QEM, porque con ~500 000 "
           "caras su preparación no terminaba en 10 min; aun así generó una mediana de 6,4 veces las caras del artista por objeto."),
        ("p", "**Lectura de las herramientas quad.** QuadriFlow, el algoritmo del modo quad de Blender, logra con el presupuesto del artista mallas "
              "100 % quad, todas manifold y con más vértices regulares que el propio artista, pero su fidelidad (F-score 0,78) es la de Instant Meshes. "
              "QuadWild-BiMDF, el núcleo de QRemeshify, es tan fiel como QEM, pero sin control del presupuesto y con quads de peor forma "
              "(jacobiano 0,73). Estas métricas no capturan el flujo de aristas ni las convenciones de artista, que deberán evaluarse con artistas."),
        ("p", "**Lectura.** (1) Ningún método abierto reúne a la vez fidelidad y topología de artista. QEM es el más fiel, pero solo produce triángulos "
              "irregulares. Instant Meshes logra quads y valencia regular cercanos a los del artista, pero con menor fidelidad y muchas mallas no manifold. "
              "(2) MeshAnything V2 es razonablemente fiel, pero está limitado a unas 1 600 caras, menos de la mitad de las del artista. (3) BPT preentrenado "
              "rinde mal con estas entradas S2: el 76 % de sus secuencias no llega al token de fin antes de 10 000 tokens. Posibles causas, sin verificar: "
              "el cambio a bf16, la diferencia entre la superficie S2 desplazada y ruidosa y las nubes de su entrenamiento, y el límite de longitud. "
              "Esa brecha es el espacio que debe cubrir el modelo propuesto."),
        ("h2", "13.4 Resultados de QuadSmith (fase 1, sin DPO)"),
        ("p", "Se evaluaron las 32 mallas generadas (Lab 9, 9.6) con las mismas métricas y normalización que las líneas base. La tabla compara "
              "los métodos sobre esos mismos 32 objetos, que son los de secuencias más cortas de la submuestra; por eso los valores de las líneas "
              "base difieren de los de 13.3."),
        ("tab", "QuadSmith frente a las líneas base en los 32 objetos generados (medianas; manifold en porcentaje de mallas)",
         ["Método", "F-score@0,01", "Chamfer L1", "Caras", "Vértices", "Quads", "Manifold"], [
            ["Malla del artista (referencia)", "—", "—", "1 670", "1 637", "0,885", "78,1 %"],
            ["QEM", "0,844", "0,0064", "3 264", "1 633", "0,000", "100 %"],
            ["Instant Meshes (31)", "0,560", "0,0100", "1 186", "1 191", "1,000", "41,9 %"],
            ["QuadriFlow (30)", "0,740", "0,0074", "1 441", "1 441", "1,000", "100 %"],
            ["QuadWild-BiMDF (30)", "0,819", "0,0062", "27 335", "27 345", "1,000", "83,3 %"],
            ["MeshAnything V2", "0,862", "0,0069", "1 401", "717", "0,000", "6,2 %"],
            ["BPT", "0,233", "0,0533", "2 663", "1 268", "0,000", "15,6 %"],
            ["QuadSmith", "0,029", "0,1256", "2 131", "114", "0,021", "3,1 %"],
        ], "Entre paréntesis, el número de objetos con salida válida cuando es menor que 32. Datos: datos/lineabase/metricas_quadsmith.parquet."),
        ("p", "**Lectura.** QuadSmith, tras la fase 1, no genera mallas utilizables en casi ningún caso: su F-score mediano (0,029) es el más bajo "
              "de todos los métodos y su distancia de Chamfer es veinte veces la de QEM. El diagnóstico de las 32 mallas muestra un modo de falla "
              "común:"),
        ("bul", [
            "**Bucles de repetición.** En la mediana, solo el 8 % de las caras de cada malla son distintas: el modelo repite las mismas caras "
            "sobre pocos vértices (114 frente a 1 637 del artista).",
            "**Sin fin de secuencia.** Solo 2 de las 32 secuencias terminaron con el token de fin; las demás llegaron al tope de tokens.",
            "**Un caso correcto.** Una malla simple se generó casi perfecta (F-score 0,99, 534 caras, terminó sola), lo que muestra que la "
            "cadena completa funciona cuando el modelo no entra en bucle. No se verificó si ese objeto se parece a alguno del entrenamiento.",
        ]),
        ("p", "La generación con caché se verificó frente a la pasada completa (Lab 9, 9.6), así que el fallo no se atribuye a un error de "
              "implementación sino al modelo. Con contexto correcto acierta el 77 % de los tokens, pero al generar consume sus propias "
              "predicciones, los errores se acumulan y cae en repeticiones (sesgo de exposición). Es coherente con el sobreajuste de la fase 1 "
              "con 5 213 mallas. La temperatura de muestreo baja (0,5) podía favorecer los bucles; eso se probó a continuación."),
        ("h3", "13.4.1 Diagnóstico de los bucles y ajuste del muestreo"),
        ("p", "Se regeneraron los 16 objetos más cortos con el mismo modelo, la misma nube de puntos y la misma semilla, cambiando solo el "
              "muestreo: temperatura 0,5 (la original), 0,8 y 1,0, y temperatura 0,8 con bloqueo de repeticiones (se prohíbe el token que "
              "completaría un 16-grama ya escrito en la misma secuencia). El tope fue de 8 731 tokens para todas. Se guardaron los tokens para "
              "ubicar el inicio del bucle, definido como la primera posición desde la que se repite exactamente un tramo de 32 tokens. La "
              "corrida tomó ≈1 h en una L40S de Modal (≈USD 2,5, estimado por tiempo, con CPU y memoria)."),
        ("tab", "Efecto del muestreo en 16 objetos (medianas, salvo los conteos)",
         ["Muestreo", "F-score@0,01", "Chamfer L1", "Caras únicas", "Vértices", "F > 0,5", "Terminan", "Inicio del bucle"], [
            ["T = 0,5 (original)", "0,029", "0,122", "17 %", "121", "1", "1/16", "261"],
            ["T = 0,8", "0,067", "0,077", "16 %", "304", "0", "0/16", "434"],
            ["T = 0,8 + bloqueo de 16-gramas", "0,067", "0,091", "20 %", "473", "0", "1/16", "sin repetición exacta"],
            ["T = 1,0", "0,121", "0,056", "43 %", "1 031", "2", "1/16", "936"],
        ], "Las mallas de artista de estos objetos tienen una mediana de 2 355 tokens. Con T = 0,5 se reprodujo la malla casi perfecta de "
           "13.4 (F-score 0,99), lo que confirma que la generación es reproducible. Datos: datos/lineabase/metricas_muestreo.parquet."),
        ("bul", [
            "**Los bucles empiezan pronto y no los causa la ventana deslizante.** Con T = 0,5 el inicio mediano es el token 261, alrededor del "
            "11 % de la longitud de la malla del artista, y en los 64 casos ocurre antes del primer reinicio de ventana (8 192 tokens).",
            "**Subir la temperatura retrasa el bucle y mejora las métricas, sin resolver el problema.** Con T = 1,0 el F-score mediano se "
            "cuadruplica (0,121) y el Chamfer baja a menos de la mitad, pero sigue muy lejos de QEM (0,844 y 0,0064 en 13.4).",
            "**El bloqueo de repeticiones solo cambia la forma del bucle.** Elimina las copias exactas, pero el modelo produce casi-copias: "
            "solo el 20 % de las caras son distintas.",
            "**El modelo no aprende a terminar.** Con cualquier muestreo, 15 o 16 de las 16 secuencias llegan al tope sin el token de fin.",
        ]),
        ("p", "Conclusión: T = 1,0 es el mejor ajuste disponible sin reentrenar, pero la causa principal está en el modelo entrenado "
              "(sobreajuste y sesgo de exposición), no en la decodificación. Acciones siguientes, " + PEND + ": más datos y aumentación "
              "geométrica, detención temprana según la pérdida de validación y el ajuste por preferencias con recompensas que castiguen la "
              "repetición y premien terminar; todas requieren volver a entrenar."),
        ("h2", "13.5 Análisis de errores previsto"),
        ("bul", [
            "Partes delgadas (dedos, antenas) que desaparecen o se fusionan.",
            "Rupturas de simetría en objetos simétricos.",
            "Agujeros, caras invertidas y aristas no manifold.",
            "Desvío del presupuesto (más de 20 % por encima o por debajo).",
            "Singularidades mal ubicadas que rompen los bucles de aristas en zonas de deformación.",
        ]),
    ])

# ---------------------------------------------------------------- LAB 14
lab(14, "Redacción_asistida_por_IA_y_borrador_de_manuscrito",
    "Taller de redacción asistida por IA: consolidación de secciones y borrador de manuscrito IEEE",
    "Consolidar los laboratorios en un borrador de artículo y fijar reglas de uso responsable de IA en la redacción.",
    [
        ("h2", "14.1 Reglas de uso de IA"),
        ("bul", [
            "La IA se usa para organizar, resumir y corregir estilo; las afirmaciones técnicas se verifican contra la fuente original.",
            "Toda referencia se comprueba en arXiv, DOI o actas antes de incluirla; no se citan fuentes que no puedan localizarse.",
            "No se generan con IA datos, cifras ni resultados experimentales.",
            "Se declara el uso de IA en la sección de agradecimientos o metodología según la política de la revista.",
        ]),
        ("h2", "14.2 Mapa de consolidación"),
        ("tab", "De laboratorios a secciones del manuscrito", ["Sección IEEE", "Fuente"], [
            ["I. Introduction", "Lab 1, Lab 2"], ["II. Related Work", "Lab 6"], ["III. Method", "Lab 9, Lab 7"],
            ["IV. Experimental Setup", "Lab 3, Lab 8, Lab 11, Lab 12"], ["V. Results and Discussion", "Lab 13, Lab 10"],
            ["VI. Conclusion", "Lab 16"],
        ]),
        ("h2", "14.3 Borrador de resumen (inglés)"),
        ("p", "**Title:** QuadSmith: Open Quad-Dominant Retopology for Image-to-3D Meshes with Autoregressive Transformers."),
        ("p", "**Abstract:** Open image-to-3D generators now produce detailed geometry, but their outputs are dense, irregular triangle meshes that require manual "
              "retopology before animation or real-time use. Commercial systems have started to address this, but their models and training data are closed. "
              "We present QuadSmith, an open autoregressive transformer that converts dense meshes into quad-dominant meshes under a user-defined face budget. "
              "It combines a unified triangle/quad tokenization, an hourglass decoder, and preference optimization driven by topology-aware rewards. "
              f"We release a dataset of dense/artist mesh pairs built from Objaverse and the outputs of open generators. Results: {PEND}."),
        ("p", "**Index Terms:** retopology, quad-dominant mesh, mesh generation, image-to-3D, autoregressive transformer, preference optimization."),
        ("h2", "14.4 Revistas y congresos objetivo"),
        ("bul", ["IEEE Transactions on Visualization and Computer Graphics.", "Computer Graphics Forum (Eurographics, Pacific Graphics).",
                 "Talleres de CVPR/ICCV sobre generación 3D.", "Congresos regionales (SIBGRAPI, CLEI) como primera difusión."]),
    ])

# ---------------------------------------------------------------- LAB 15
lab(15, "Publicación_de_código_infraestructura_y_preservación_en_Zenodo",
    "Publicación de código e infraestructura en GitHub y preservación del dataset en Zenodo",
    "Definir la estructura del repositorio, las licencias, los metadatos de citación y la preservación con DOI.",
    [
        ("h2", "15.1 Estructura del repositorio"),
        ("code", """quadsmith/
├── README.md            # instalación, uso, resultados y cita
├── LICENSE              # Apache-2.0 para el código
├── CITATION.cff
├── MODEL_CARD.md        # Mitchell et al. (2019)
├── DATASHEET.md         # Gebru et al. (2021)
├── data/                # scripts de descarga (UIDs), filtrado, quads, síntesis S1/S2
├── quadsmith/           # tokenizador, modelo, entrenamiento, DPO, inferencia
├── baselines/           # envoltorios de QEM, Instant Meshes, QuadriFlow, MeshAnything V2, BPT, DeepMesh
├── eval/                # metricas_malla.py, estadística, estudio perceptual
├── serve/               # FastAPI, Gradio, complemento de Blender
└── tests/"""),
        ("h2", "15.2 Licencias"),
        ("tab", "Licencias por componente", ["Componente", "Licencia prevista", "Condición"], [
            ["Código", "Apache-2.0", "—"],
            ["Pesos del modelo", "Según el modelo base", "Si se parte de pesos de terceros, se hereda su licencia"],
            ["Dataset", "CC BY 4.0 para metadatos derivados", "Las mallas originales conservan la licencia de su autor; se publican solo UIDs"],
        ]),
        ("h2", "15.3 Preservación y FAIR"),
        ("p", "Cada versión etiquetada en GitHub se archivará en Zenodo mediante la integración oficial, que asigna un DOI por versión. "
              f"El dataset tendrá un registro propio en Zenodo. DOI {PEND} (se asigna al publicar). Se siguen los principios FAIR {{fair}}: "
              "identificador persistente, metadatos ricos, formatos abiertos (OBJ, JSON, Parquet) y licencia explícita. La ficha del modelo sigue a {modelcards:n}."),
        ("code", """cff-version: 1.2.0
title: "QuadSmith: Open quad-dominant retopology for image-to-3D meshes"
authors:
  - family-names: "Zavala Culis"
    given-names: "Victor Leandro"
version: 0.1.0
doi: "10.5281/zenodo.[pendiente]"
license: Apache-2.0"""),
    ])

# ---------------------------------------------------------------- LAB 16
lab(16, "Control_de_calidad_por_revisión_cruzada_y_memoria_final",
    "Control de calidad por revisión cruzada, matriz de respuesta a observaciones y memoria del proyecto",
    "Revisar críticamente el diseño, responder a las observaciones y consolidar la memoria de esta fase.",
    [
        ("h2", "16.1 Lista de verificación"),
        ("tab", "Lista de verificación de calidad", ["Criterio", "Estado"], [
            ["Todas las referencias verificadas en arXiv, DOI o actas", "Cumplido (37 estudios verificados en arXiv; resto con DOI o editorial)"],
            ["Ninguna cifra experimental inventada", "Cumplido (resultados marcados como [pendiente])"],
            ["Matriz de consistencia alineada con objetivos e hipótesis", "Cumplido (Lab 4)"],
            ["Tamaño de muestra justificado", "Cumplido (Lab 12)"],
            ["Instrumento de medición probado", "Cumplido (prueba de humo, Lab 13)"],
            ["Registro de búsqueda PRISMA en bases indexadas", "Pendiente (Lab 6)"],
            ["Metadatos de antecedentes nacionales", "Pendiente (Lab 1)"],
        ]),
        ("h2", "16.2 Matriz de respuesta a observaciones (autorrevisión)"),
        ("tab", "Observaciones y respuestas", ["N.º", "Observación", "Respuesta / acción"], [
            ["1", "Gran parte del estado del arte son preprints de 2025–2026.", "Se priorizan versiones en actas (CVPR, ICCV, ICLR) y se revisa la versión publicada antes de la defensa."],
            ["2", "Las afirmaciones sobre Tripo Smart Mesh provienen de documentación y reseñas, no de un artículo técnico.", "Se citan como literatura gris y se contrastan con mediciones propias vía API."],
            ["3", "Objaverse almacena triángulos; los quads originales se pierden.", "Recuperación de quads con filtro F4 y revisión manual (Lab 7)."],
            ["4", "El costo de entrenamiento puede exceder los recursos.", "Plan B con LoRA sobre un modelo abierto preentrenado (Lab 9)."],
            ["5", "Comparar con Tripo puede violar términos de servicio.", "Revisión de términos antes de E4; uso solo evaluativo."],
            ["6", "Riesgo de fuga entre entrenamiento y prueba.", "Partición por objeto y deduplicación geométrica; prueba en datasets externos."],
        ]),
        ("h2", "16.3 Memoria de la fase"),
        ("p", "Esta fase deja definidos el problema, la brecha, el artefacto, la metodología DSR, la matriz de consistencia, las fuentes de datos, "
              "el protocolo PRISMA, el diseño del dataset, las líneas base, el modelo, el plan estadístico, el instrumento de medición verificado y el plan "
              "de publicación. La siguiente fase es la ejecución: construir el dataset, correr las líneas base y entrenar el modelo."),
    ])
