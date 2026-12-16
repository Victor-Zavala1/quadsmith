# -*- coding: utf-8 -*-
"""Guía de estudio del proyecto QuadSmith (PDF). Todas las cifras salen de los laboratorios y registros del proyecto."""
import os
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, ListFlowable, ListItem, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

RAIZ = r"D:\Master\Seminario de Inv\text to 3D retopo"
FIG = os.path.join(RAIZ, "figuras")
SALIDA = os.path.join(RAIZ, "Guia_de_Estudio_QuadSmith.pdf")

for nombre, archivo in (("TNR", "times.ttf"), ("TNR-B", "timesbd.ttf"), ("TNR-I", "timesi.ttf"), ("TNR-BI", "timesbi.ttf")):
    pdfmetrics.registerFont(TTFont(nombre, rf"C:\Windows\Fonts\{archivo}"))
pdfmetrics.registerFontFamily("TNR", normal="TNR", bold="TNR-B", italic="TNR-I", boldItalic="TNR-BI")
AZUL = colors.HexColor("#1F4E79")
B = ParagraphStyle("b", fontName="TNR", fontSize=10.5, leading=14, alignment=TA_JUSTIFY, spaceAfter=5)
PEQ = ParagraphStyle("p", parent=B, fontSize=9, leading=11.5, alignment=0, spaceAfter=0)
H1 = ParagraphStyle("h1", parent=B, fontName="TNR-B", fontSize=15, leading=19, textColor=AZUL, spaceBefore=6, spaceAfter=8)
H2 = ParagraphStyle("h2", parent=B, fontName="TNR-B", fontSize=12, leading=15, textColor=AZUL, spaceBefore=8, spaceAfter=4)
CAJA = ParagraphStyle("c", parent=B, fontSize=10, leading=13, spaceAfter=0)
TIT = ParagraphStyle("t", parent=B, fontName="TNR-B", fontSize=22, leading=27, alignment=TA_CENTER, textColor=AZUL)

e = []


def h1(t):
    e.append(Paragraph(t, H1))


def h2(t):
    e.append(Paragraph(t, H2))


def p(t):
    e.append(Paragraph(t, B))


def lista(items):
    e.append(ListFlowable([ListItem(Paragraph(i, B), leftIndent=12) for i in items], bulletType="bullet", start="•",
                          leftIndent=14, bulletFontSize=9))


def caja(titulo, texto, color="#EAF2E3"):
    t = Table([[Paragraph(f"<b>{titulo}</b><br/>{texto}", CAJA)]], colWidths=[16 * cm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(color)), ("BOX", (0, 0), (-1, -1), 0.5, colors.grey),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    e.extend([Spacer(1, 3), t, Spacer(1, 7)])


def tabla(cab, filas, anchos):
    datos = [[Paragraph(f"<b>{escape(c)}</b>", PEQ) for c in cab]] + [[Paragraph(str(v), PEQ) for v in f] for f in filas]
    t = Table(datos, colWidths=[a * cm for a in anchos], repeatRows=1)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D9E2F3")),
                           ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    e.extend([t, Spacer(1, 8)])


def figura(archivo, ancho, pie):
    from reportlab.lib.utils import ImageReader
    ruta = os.path.join(FIG, archivo)
    w, hh = ImageReader(ruta).getSize()
    e.append(KeepTogether([Image(ruta, width=ancho * cm, height=ancho * cm * hh / w), Spacer(1, 2),
                           Paragraph(f"<i>{pie}</i>", ParagraphStyle("pie", parent=PEQ, alignment=TA_CENTER)), Spacer(1, 8)]))


# ------------------------------------------------------------------ portada
e += [Spacer(1, 3 * cm), Paragraph("Guía de estudio", TIT), Spacer(1, 6),
      Paragraph("QuadSmith: retopología quad-dominante abierta para mallas generadas por IA", ParagraphStyle("st", parent=TIT, fontSize=14, leading=18)),
      Spacer(1, 1.2 * cm),
      Paragraph("Para entender el proyecto de principio a fin: el problema, los conceptos, cómo funciona el modelo, qué se hizo, "
                "qué resultados hay, qué falta y cómo defenderlo. Las cifras salen de los laboratorios y de los registros del proyecto "
                "(noviembre de 2026).", ParagraphStyle("in", parent=B, alignment=TA_CENTER)),
      Spacer(1, 1.5 * cm)]
tabla(["Parte", "Contenido"], [
    ["1", "El proyecto en una página"],
    ["2", "Conceptos básicos: mallas, quads, retopología"],
    ["3", "El problema y por qué las soluciones actuales no bastan"],
    ["4", "Cómo funciona QuadSmith"],
    ["5", "La tokenización BPT-Q, paso a paso"],
    ["6", "El dataset"],
    ["7", "El entrenamiento y sus resultados"],
    ["8", "Cómo se evalúa: las métricas"],
    ["9", "Metodología, estado y pendientes"],
    ["10", "Glosario"],
    ["11", "Preguntas de repaso con respuesta"],
    ["12", "Cifras clave para memorizar"],
], [2, 14])
e.append(PageBreak())

# ------------------------------------------------------------------ 1
h1("1. El proyecto en una página")
p("<b>Qué problema ataca.</b> Los modelos de IA que convierten una imagen en un objeto 3D (TRELLIS, Hunyuan3D, TripoSG…) producen "
  "mallas con cientos de miles de triángulos desordenados. Sirven para mirar, pero no para animar, texturizar ni usar en un videojuego: "
  "un artista tiene que rehacer la malla a mano, un proceso que se llama <b>retopología</b>.")
p("<b>Qué propone.</b> <b>QuadSmith</b>, un modelo abierto que recibe esa malla densa y genera una malla nueva, limpia, con predominio de "
  "cuadriláteros (<i>quads</i>) y con pocas caras, como la haría un artista. Es lo que hace Tripo Smart Mesh, pero Tripo es cerrado y de pago.")
p("<b>Cómo lo hace.</b> Trata la malla como un texto: la convierte en una secuencia de números (<i>tokens</i>) y entrena un transformer, "
  "el mismo tipo de red que los modelos de lenguaje, para que «escriba» la malla token a token mirando la forma de entrada.")
figura("estudio/flujo_general.png", 16, "Figura 1. Dónde encaja QuadSmith: después de un generador image-to-3D y antes del software de producción.")
caja("Idea clave", "QuadSmith no genera el objeto: <b>rehace la malla</b> de un objeto que ya generó otro modelo. Es un paso de "
     "posproceso, independiente del generador.")
h2("Qué se ha logrado hasta ahora")
lista(["Un dataset de <b>6 770 pares</b> (malla densa, malla de artista) construido a partir de Objaverse.",
       "<b>BPT-Q</b>, una forma propia de convertir mallas con quads en tokens, que codifica el 100 % de las mallas sin pérdida.",
       "La comparación de <b>seis métodos existentes</b>: ninguno logra a la vez fidelidad a la forma, número de caras controlado y "
       "topología de artista.",
       "El <b>entrenamiento completo de la fase 1</b>: el modelo aprendió el «idioma» de las mallas (77 % de aciertos por token en validación).",
       "El código para <b>generar mallas</b> con el modelo entrenado (escrito y probado, aún sin ejecutar)."])
h2("Qué falta")
lista(["Generar mallas con el modelo y medir su calidad frente a las líneas base: es el resultado principal de la tesis.",
       "El ajuste por preferencias (DPO), la evaluación con artistas y la integración en Blender."])
e.append(PageBreak())

# ------------------------------------------------------------------ 2
h1("2. Conceptos básicos")
h2("Malla poligonal")
p("Un objeto 3D en un videojuego o en una película se representa como una <b>malla</b>: un conjunto de <b>vértices</b> (puntos en el "
  "espacio) unidos por <b>caras</b> (polígonos). Las caras pueden ser triángulos (3 vértices), cuadriláteros o <i>quads</i> "
  "(4 vértices) o polígonos mayores (<i>n-gons</i>).")
h2("¿Por qué los artistas prefieren quads?")
lista(["Se <b>subdividen</b> de forma predecible: cada quad se parte en cuatro quads más pequeños y la superficie queda suave.",
       "Forman <b>bucles de aristas</b> (<i>edge loops</i>) que siguen la forma: alrededor de un ojo, una boca, un codo. Así la malla "
       "se deforma bien al animarla.",
       "Facilitan el <b>desplegado UV</b> (aplanar la superficie para pintarle una textura) y la selección por bucles.",
       "Los triángulos no se prohíben: una malla real de artista es <b>quad-dominante</b> (en nuestro dataset, ~88 % de quads)."])
h2("Términos de calidad topológica")
tabla(["Término", "Qué significa", "Por qué importa"], [
    ["Valencia", "Número de aristas que llegan a un vértice.", "En una malla de quads, lo regular es valencia 4."],
    ["Singularidad", "Vértice interior con valencia distinta de 4.", "Pocas y bien ubicadas = buena retopología."],
    ["Manifold", "Cada arista pertenece a una o dos caras (no a tres o más).", "Muchas herramientas fallan con mallas no manifold."],
    ["Jacobiano escalado", "Qué tan «cuadrado» es un quad: 1 = perfecto; ≤ 0 = invertido.", "Mide la forma de cada cara."],
    ["Presupuesto de caras", "Número de caras objetivo.", "Un juego móvil necesita pocas caras; una película, más."],
], [3.2, 6.5, 6.3])
h2("Retopología")
p("Reconstruir la malla sobre una superficie existente para que tenga una topología adecuada sin cambiar la forma. Una buena "
  "retopología tiene: (1) predominio de quads; (2) aristas que siguen la curvatura y las zonas que se deforman; (3) pocas "
  "singularidades; (4) más densidad donde hay detalle y menos en zonas planas; y (5) validez geométrica.")
h2("¿Por qué las mallas de IA salen tan mal?")
p("Los generadores image-to-3D no producen la malla directamente: producen un <b>campo</b> (por ejemplo, la distancia a la superficie en "
  "cada punto de una rejilla 3D) y luego extraen la superficie con <b>marching cubes</b>. La conectividad sale de la rejilla, no del objeto: "
  "triángulos uniformes, cientos de miles, sin bucles, con valencias arbitrarias y a veces paredes internas o agujeros.")
e.append(PageBreak())

# ------------------------------------------------------------------ 3
h1("3. El problema y por qué las soluciones actuales no bastan")
p("Existen tres familias de soluciones, y cada una falla por algo distinto:")
tabla(["Familia", "Ejemplos", "Limitación principal"], [
    ["Simplificación", "QEM (decimate de Blender)", "Reduce caras pero deja triángulos irregulares: no crea estructura."],
    ["Remalladores quad clásicos", "Instant Meshes, QuadriFlow (modo quad de Blender), QuadWild (núcleo de QRemeshify)",
     "Optimizan campos de orientación: no aprenden convenciones de artista; sufren con mallas ruidosas."],
    ["Generadores neuronales abiertos", "MeshAnything V2, BPT, DeepMesh, LATO.2",
     "Casi todos generan solo triángulos; no se evalúan con métricas topológicas ni con salidas reales de generadores."],
    ["Comerciales cerrados", "Tripo Smart Mesh, Quad Remesher, ZRemesher", "Buenos, pero cerrados y de pago: no se pueden auditar ni adaptar."],
], [3.5, 5.5, 7])
h2("Evidencia propia: seis métodos sin entrenamiento (40 objetos de prueba)")
tabla(["Método", "F-score ↑", "Caras", "Quads", "Valencia 4", "Jacobiano", "Manifold"], [
    ["Artista (referencia)", "—", "3 236", "0,88", "0,91", "0,97", "77,5 %"],
    ["QEM", "0,87", "6 128", "0", "0,08", "—", "100 %"],
    ["Instant Meshes", "0,78", "2 482", "1,00", "0,92", "0,93", "47,5 %"],
    ["QuadriFlow", "0,78", "3 114", "1,00", "0,96", "0,95", "100 %"],
    ["QuadWild-BiMDF", "0,87", "31 526", "1,00", "0,88", "0,73", "87,5 %"],
    ["MeshAnything V2", "0,82", "1 481", "0", "0,04", "—", "7,5 %"],
    ["BPT", "0,23", "2 752", "0", "0,03", "—", "7,5 %"],
], [3.6, 1.8, 1.8, 1.6, 2.2, 2.2, 2.2])
p("Cómo leer la tabla: <b>QEM</b> y <b>QuadWild</b> son fieles a la forma (F-score 0,87), pero QEM no da quads y QuadWild no respeta el "
  "número de caras (una mediana de 6,4 veces las del artista por objeto). <b>QuadriFlow</b> da quads perfectos y manifold, pero pierde fidelidad (0,78). "
  "Los neuronales dan triángulos y mallas casi nunca manifold.")
caja("Idea clave para la defensa", "La brecha no es que «no existan herramientas», sino que <b>ninguna reúne a la vez</b> fidelidad, "
     "presupuesto de caras y topología de artista, y que las métricas automáticas no miden el flujo de aristas: por eso la tesis incluye "
     "una evaluación con artistas.", "#FFF4E0")
p("<b>Problema general de la tesis:</b> ¿en qué medida un modelo abierto de retopología basado en transformers autorregresivos puede "
  "convertir las mallas densas de los generadores image-to-3D en mallas quad-dominantes de baja poligonización con una calidad comparable "
  "a la de las soluciones comerciales cerradas?")
e.append(PageBreak())

# ------------------------------------------------------------------ 4
h1("4. Cómo funciona QuadSmith")
figura("estudio/arquitectura.png", 16, "Figura 2. Arquitectura: de la malla densa a la malla generada.")
h2("Las piezas")
lista(["<b>Entrada.</b> No se usa la malla densa completa: se muestrean <b>4 096 puntos</b> de su superficie con sus normales (dirección "
       "perpendicular a la superficie). Esto hace al modelo independiente del generador que produjo la malla.",
       "<b>Codificador (miche-256).</b> Resume la nube de puntos en <b>257 vectores</b> que describen la forma. Viene de Michelangelo y es el "
       "mismo que usa BPT.",
       "<b>Decodificador (transformer de 24 capas, d = 1 024).</b> Genera la malla token a token. En cada paso mira los tokens ya escritos "
       "(autoatención causal) y la forma de entrada (atención cruzada a los 257 vectores).",
       "<b>Salida.</b> Una secuencia BPT-Q que se convierte de vuelta en vértices y caras (archivo .obj).",
       "<b>Tamaño total:</b> 852 millones de parámetros, de los que unos 150 M son las embeddings y la capa de salida del vocabulario nuevo."])
h2("Autorregresivo: escribir la malla como un texto")
p("Igual que un modelo de lenguaje predice la siguiente palabra, QuadSmith predice el siguiente token de la malla: "
  "p(s) = ∏ p(s<sub>i</sub> | s<sub>1</sub>…s<sub>i−1</sub>, forma). Se entrena con <b>entropía cruzada</b> (castigar las predicciones "
  "equivocadas del token siguiente) sobre mallas de artista reales.")
h2("Transferencia desde BPT")
p("En lugar de entrenar desde cero, se partió de <b>BPT</b> (Weng et al., CVPR 2025), un modelo abierto de 500 M de parámetros ya entrenado "
  "para generar mallas de triángulos. Se copiaron 796 tensores (codificador, decodificador, posiciones). Lo único nuevo son las embeddings "
  "de los tokens y la capa de salida, porque el vocabulario cambió (de 9 217 a 73 729 tokens).")
h2("Secuencias largas: ventanas")
p("Una malla del dataset tiene una mediana de ~9 600 tokens y el 57 % supera los 8 192 tokens que caben en el contexto. Por eso, como en "
  "<b>Meshtron</b>, se entrena con <b>ventanas truncadas</b> de 8 192 tokens que empiezan al inicio de un parche, y se genera con "
  "<b>ventana deslizante</b>: cuando el contexto se llena, el modelo continúa desde el último inicio de parche conservando media ventana.")
caja("Idea clave", "El modelo nunca ve la malla del artista en la evaluación: solo la nube de puntos de la malla densa. La malla del "
     "artista se usa para entrenar y como referencia para medir.")
e.append(PageBreak())

# ------------------------------------------------------------------ 5
h1("5. La tokenización BPT-Q, paso a paso")
p("Para que un transformer «escriba» una malla hay que convertirla en una secuencia de enteros. La forma ingenua (escribir las 3 coordenadas "
  "de cada vértice de cada cara) produce secuencias enormes. BPT-Q es una extensión propia de la tokenización de <b>BPT</b> que la "
  "acorta y añade soporte para quads.")
figura("estudio/tokenizacion.png", 15.5, "Figura 3. Izquierda: cada coordenada se escribe como bloque grueso + desplazamiento fino. "
       "Derecha: un parche es un vértice central con su anillo de vecinos; un quad aporta su vértice opuesto marcado.")
h2("Los cuatro pasos")
lista(["<b>1. Cuantizar.</b> Cada coordenada se redondea a una rejilla de 2<super>9</super> = <b>512 niveles</b> por eje (9 bits).",
       "<b>2. Bloque + desplazamiento.</b> La posición 3D se escribe como un bloque grueso (16³ = 4 096 posibles) y un desplazamiento dentro "
       "del bloque (32³ = 32 768 posibles). Si dos vértices seguidos están en el mismo bloque, el bloque no se repite: eso ahorra tokens.",
       "<b>3. Parches.</b> Las caras se agrupan en abanicos alrededor de un vértice central (el de más caras pendientes) y se escribe "
       "el centro seguido de su anillo de vecinos. Un token de «inicio de parche» separa un abanico del siguiente.",
       "<b>4. Quads (el aporte propio).</b> En un abanico, un triángulo aporta un vecino nuevo; un quad aporta dos: su vértice opuesto al "
       "centro y el siguiente vecino. El opuesto se escribe con un <b>rango propio de tokens</b>, así que marcar el quad no alarga la secuencia."])
tabla(["Rango de tokens", "Significado"], [
    ["0 – 4 095", "Bloque"], ["4 096 – 36 863", "Desplazamiento de un vértice (centro o anillo)"],
    ["36 864 – 40 959", "Bloque que inicia un parche"], ["40 960 – 73 727", "Desplazamiento de un vértice opuesto de quad"],
    ["73 728", "Fin de secuencia (EOS)"],
], [5, 11])
h2("¿Por qué 9 bits y no los 7 de BPT?")
p("Con 7 bits (128 niveles), dos vértices cercanos caen en la misma celda y se fusionan, y las caras que los usan desaparecen. En el dataset, "
  "a 7 bits se pierde una <b>mediana de 24,4 % de las caras</b>; a 9 bits, solo 1,8 %. El costo: un vocabulario 8 veces mayor y secuencias "
  "~60 % más largas.")
tabla(["Indicador", "7 bits", "9 bits (elegido)"], [
    ["Caras perdidas al cuantizar (mediana)", "24,4 %", "1,8 %"],
    ["Mallas que pierden ≤ 5 % de caras (de 5 765)", "1 314", "3 605"],
    ["Tokens por malla (mediana)", "5 967", "9 562"],
    ["Vocabulario", "9 217", "73 729"],
], [8, 4, 4])
caja("Idea clave", "BPT-Q es <b>sin pérdida</b>: codificar y decodificar devuelve exactamente los mismos vértices y caras en el 100 % de "
     "las 6 770 mallas. A la misma resolución, es 19 % más corta que BPT.")
e.append(PageBreak())

# ------------------------------------------------------------------ 6
h1("6. El dataset")
p("Se necesitan pares (entrada, respuesta correcta): una malla densa como las que salen de un generador y la malla de artista del mismo objeto.")
h2("Cómo se construyó (5 pasos, Lab 7)")
lista(["<b>Metadatos y filtros.</b> De 10 de los 160 fragmentos de <b>Objaverse</b> (50 000 objetos), se filtró por licencia, tamaño y se "
       "descartaron escaneos (que no tienen topología de artista).",
       "<b>Descarga</b> de los modelos en formato GLB.",
       "<b>Recuperar los quads.</b> GLB solo guarda triángulos, así que cada quad original llega partido en dos. Se sueldan vértices "
       "duplicados y se vuelven a unir pares de triángulos según el ángulo entre ellos, la convexidad y los ángulos interiores.",
       "<b>Sintetizar la entrada densa (S2).</b> Para imitar a un generador: campo de distancia en una rejilla de 256³, marching cubes y "
       "perturbaciones (ruido, suavizado y agujeros pequeños).",
       "<b>Particiones sin fuga.</b> Se agrupan los objetos casi duplicados (descriptor de forma D2) y cada grupo va completo a "
       "entrenamiento, validación o prueba (90/5/5)."])
figura("fig_dataset_muestra.png", 15.5, "Figura 4. Pares del dataset: arriba la entrada densa sintetizada, abajo la malla de artista quad-dominante.")
tabla(["Partición (sin posibles escenas)", "Mallas"], [["Entrenamiento", "5 213"], ["Validación", "274"], ["Prueba", "278"],
                                                    ["Total de pares (con escenas)", "6 770"]], [10, 6])
caja("Limitación a conocer", "La entrada S2 es <b>sintética</b>: imita a un generador, pero no es la salida real de TRELLIS o Hunyuan3D. "
     "Probar con salidas reales (entradas S1) está planteado como trabajo opcional.", "#FFF4E0")
e.append(PageBreak())

# ------------------------------------------------------------------ 7
h1("7. El entrenamiento y sus resultados")
h2("Cronología")
tabla(["Etapa", "Qué pasó", "Costo aprox."], [
    ["Piloto (30 min, H100)", "Comprobó que el modelo aprende (pérdida 11,23 → 9,61); midió 26 300 tokens/s.", "USD 3,5"],
    ["Optimización", "El paso estaba limitado por la CPU, no por la GPU. Se quitaron sincronizaciones, se prepararon los lotes en paralelo "
     "y se compiló el modelo: 38 500 tokens/s (×1,46).", "USD 0,8"],
    ["Fase 1 (16,1 h, H100)", "28 428 pasos, 2 092 M de tokens. Dos reinicios del contenedor; la reanudación desde el estado guardado funcionó.", "≈ USD 78"],
    ["Generación (L40S)", "Un intento fallido por memoria, 32 mallas de prueba y una prueba de cuatro configuraciones de muestreo.", "≈ USD 6,3"],
], [3.4, 10.1, 2.5])
figura("fig_curvas_fase1.png", 16, "Figura 5. Pérdida y acierto de token durante la fase 1 (líneas punteadas: reinicios del contenedor).")
h2("Cómo leer las curvas")
lista(["<b>Pérdida</b> (nats por token): cuánto «se sorprende» el modelo con el token correcto. Empieza en 11,23 ≈ ln(73 729), es decir, "
       "adivinar al azar entre todo el vocabulario, y termina en 1,165 en validación.",
       "<b>Acierto de token</b>: el modelo predice el token exacto el 77 % de las veces en mallas que nunca vio.",
       "<b>Sobreajuste</b>: desde el paso ~16 000 (unas 12 épocas) la validación se estanca mientras el entrenamiento sigue mejorando "
       "(91 %). El modelo empieza a memorizar las 5 213 mallas. Con <i>detención temprana</i> el costo habría sido cercano a la mitad."])
caja("Cuidado al interpretar", "Un 77 % de acierto por token <b>no</b> significa mallas buenas al 77 %: un solo token erróneo puede romper "
     "una cara, y al generar los errores se acumulan. Eso es justo lo que ocurrió al generar (ver más abajo).", "#FFF4E0")
h2("Por qué costó más de lo estimado (USD 53 → ≈ 78)")
lista(["La estimación solo contaba la GPU; faltaron CPU (≈ USD 6) y memoria (≈ USD 8).",
       "Se procesó un 12 % más de tokens: cada paso acumula datos hasta superar 65 536 tokens.",
       "Validación y guardado cada 1 000 pasos, y dos reinicios que repitieron ~25 minutos de trabajo."])
h2("Las primeras mallas generadas")
p("Al generar, el modelo ya no recibe los tokens correctos: consume sus propias predicciones. En 32 objetos de prueba casi todas las mallas "
  "cayeron en <b>bucles de repetición</b>, es decir, el modelo repite las mismas caras una y otra vez:")
tabla(["Medida (mediana)", "QuadSmith", "QEM (referencia)"], [
    ["F-score@0,01", "0,029", "0,844"],
    ["Distancia de Chamfer", "0,126", "0,0064"],
    ["Caras distintas", "8 %", "—"],
    ["Secuencias que terminan solas", "2 de 32", "—"],
], [7, 4.5, 4.5])
p("Una malla simple salió casi perfecta (F-score 0,99): la cadena completa funciona cuando el modelo no entra en bucle.")
h2("Prueba de muestreo: ¿era la temperatura?")
p("Se regeneraron los 16 objetos más cortos cambiando solo la forma de elegir cada token (≈1 h, ≈USD 2,5):")
tabla(["Muestreo", "F-score", "Caras distintas", "Inicio del bucle (token)"], [
    ["Temperatura 0,5 (original)", "0,03", "17 %", "261"],
    ["Temperatura 0,8", "0,07", "16 %", "434"],
    ["Temperatura 0,8 + bloqueo de repeticiones", "0,07", "20 %", "sin copia exacta"],
    ["Temperatura 1,0", "0,12", "43 %", "936"],
], [7, 2.5, 3, 3.5])
lista(["Los bucles empiezan muy pronto, antes de que se llene la ventana de 8 192 tokens: <b>no los causa la ventana deslizante</b>.",
       "Más temperatura retrasa el bucle y mejora las métricas, pero no lo resuelve.",
       "Prohibir repeticiones exactas solo produce casi-copias.",
       "El modelo casi nunca emite el token de fin: no aprendió cuándo parar."])
caja("Idea clave", "El problema está en el modelo entrenado (sobreajuste y <b>sesgo de exposición</b>), no en la forma de decodificar. "
     "Mejorarlo exige volver a entrenar: más datos, detención temprana o DPO con recompensas que castiguen la repetición.", "#FFF4E0")
e.append(PageBreak())

# ------------------------------------------------------------------ 8
h1("8. Cómo se evalúa: las métricas")
p("Cada malla generada se compara con la malla del artista del mismo objeto. Antes de medir, cada malla se normaliza a su propia caja "
  "envolvente (como en el script de evaluación de BPT).")
tabla(["Métrica", "Intuición", "Mejor"], [
    ["Distancia de Chamfer (L1)", "Distancia media entre puntos de una superficie y la otra, en ambos sentidos.", "Menor"],
    ["Distancia de Hausdorff", "El peor caso: la mayor de esas distancias. Detecta partes que faltan o sobran.", "Menor"],
    ["Consistencia de normales", "Si las superficies «miran» hacia el mismo lado en puntos cercanos.", "Mayor (máx. 1)"],
    ["F-score@0,01", "Equilibrio entre precisión (lo generado está cerca de la referencia) y cobertura (la referencia está cubierta).", "Mayor (máx. 1)"],
    ["Proporción de quads", "Fracción de caras con 4 vértices.", "Cercana al artista (~0,88)"],
    ["Vértices de valencia 4", "Fracción de vértices regulares.", "Mayor"],
    ["Jacobiano escalado", "Forma de cada quad (1 = cuadrado perfecto).", "Mayor"],
    ["Manifold", "Porcentaje de mallas sin aristas compartidas por 3 o más caras.", "Mayor"],
], [4, 9.5, 2.5])
p("<b>Estadística prevista (Lab 12):</b> como cada método se mide sobre los mismos objetos, se usan pruebas pareadas no paramétricas "
  "(Wilcoxon) e intervalos bootstrap. La calidad percibida se medirá con una evaluación ciega de artistas en escala 1–5, con concordancia "
  "medida por el alfa de Krippendorff.")
caja("Idea clave", "Las métricas geométricas miden <b>fidelidad</b>; las topológicas miden <b>estructura</b>. Ninguna mide bien el "
     "<b>flujo de aristas</b>, que es lo que más valora un artista: por eso la evaluación humana es parte central del diseño.")
e.append(PageBreak())

# ------------------------------------------------------------------ 9
h1("9. Metodología, estado y pendientes")
h2("Marco metodológico")
p("La tesis sigue <b>Design Science Research</b> (Hevner et al., 2004; Peffers et al., 2007): el objeto de estudio es un <b>artefacto</b> "
  "(el modelo) que se diseña, se construye y se evalúa con rigor. Las seis actividades: identificar el problema, definir objetivos, diseñar y "
  "desarrollar, demostrar, evaluar y comunicar. La evaluación es pospositivista: hipótesis contrastables con mediciones y pruebas estadísticas.")
h2("Objetivos específicos y estado")
tabla(["Objetivo", "Estado"], [
    ["OE1. Dataset abierto de pares", "Hecho: 6 770 pares (Lab 7)."],
    ["OE2. Tokenización quad y entrenamiento (ajuste fino + DPO)", "BPT-Q hecho; fase 1 entrenada; generación funcionando pero con bucles; DPO pendiente."],
    ["OE3. Evaluación frente a líneas base con pruebas pareadas", "Seis líneas base evaluadas; QuadSmith evaluado en 32 objetos (resultado "
     "negativo) y prueba de muestreo en 16; falta la estadística."],
    ["OE4. Artefacto (API, Blender) y evaluación con artistas", "Pendiente."],
], [8, 8])
h2("Pendientes en orden")
lista(["Corregir los bucles de repetición: requiere reentrenar (más datos, detención temprana o DPO) y la aprobación del costo.",
       "Generar las 18 mallas de prueba que faltan (las de secuencias más largas).",
       "Conversión triángulo → quad para comparar a los métodos neuronales en igualdad.",
       "LATO.2 como línea base (instalación local pendiente) y, si se aprueba, Tripo.",
       "Pruebas estadísticas, análisis de errores y evaluación ciega con artistas.",
       "Decidir el DPO según los resultados de la generación.",
       "Documentos: antecedentes nacionales verificados, figura de arquitectura de la tesis, labs 10–16."])
e.append(PageBreak())

# ------------------------------------------------------------------ 10
h1("10. Glosario")
tabla(["Término", "Definición breve"], [
    ["Autorregresivo", "Modelo que genera una secuencia elemento a elemento, condicionando cada uno en los anteriores."],
    ["Atención cruzada", "Mecanismo por el que el decodificador consulta la representación de la forma de entrada."],
    ["BPT", "Blocked and Patchified Tokenization (Weng et al., 2025): tokenización por bloques y parches; base de BPT-Q y de los pesos iniciales."],
    ["Caché kv", "Guardar los cálculos de atención de los tokens previos para no repetirlos al generar."],
    ["Cuantización", "Redondear coordenadas continuas a una rejilla de niveles enteros."],
    ["DPO", "Direct Preference Optimization: ajuste con pares de salidas preferida/rechazada, sin modelo de recompensa explícito."],
    ["Entropía cruzada", "Pérdida que castiga asignar poca probabilidad al token correcto."],
    ["Época", "Una pasada por todos los datos de entrenamiento."],
    ["Image-to-3D", "Generación de un objeto 3D a partir de una imagen."],
    ["Marching cubes", "Algoritmo que extrae una superficie triangulada de un campo definido en una rejilla."],
    ["Nube de puntos", "Conjunto de puntos muestreados de una superficie (aquí, 4 096 con normales)."],
    ["Objaverse", "Repositorio abierto de cientos de miles de objetos 3D, fuente del dataset."],
    ["Sobreajuste", "Cuando el modelo mejora en entrenamiento pero deja de mejorar en datos nuevos."],
    ["Token", "Entero que representa una unidad de la secuencia (aquí, un bloque o un desplazamiento)."],
    ["Transformer", "Arquitectura de red neuronal basada en atención; la de los modelos de lenguaje."],
    ["Ventana deslizante", "Generar secuencias más largas que el contexto conservando solo la parte final como contexto."],
    ["Vocabulario", "Conjunto de tokens posibles (73 729 en BPT-Q a 9 bits)."],
], [3.5, 12.5])
e.append(PageBreak())

# ------------------------------------------------------------------ 11
h1("11. Preguntas de repaso con respuesta")
preguntas = [
    ("¿Por qué no basta con el «Remesh» de Blender o con QRemeshify?",
     "Usan algoritmos de optimización geométrica (QuadriFlow y QuadWild) que no aprenden convenciones de artista. En nuestras pruebas, "
     "QuadriFlow da quads regulares pero pierde fidelidad (F-score 0,78 frente a 0,87 de QEM), y QuadWild es fiel pero genera una mediana de "
     "6,4 veces las caras del artista por objeto. Además, el modo quad de Blender no corrige geometría autointersectada."),
    ("¿Qué aporta QuadSmith frente a BPT o LATO.2?",
     "Ambos son abiertos pero generan triángulos y no se evalúan con métricas topológicas ni con entradas de generadores. QuadSmith genera "
     "mallas quad-dominantes (BPT-Q marca los quads) y se evalúa con métricas topológicas y entradas tipo image-to-3D."),
    ("¿Por qué 9 bits de cuantización?",
     "Porque a 7 bits se perdía una mediana del 24 % de las caras de las mallas de artista; a 9 bits, el 1,8 %. A cambio, el vocabulario "
     "crece a 73 729 tokens y las secuencias se alargan ~60 %."),
    ("¿Por qué se parte de BPT y no de cero?",
     "Porque entrenar un modelo de 500 M desde cero requiere cientos de miles de mallas y mucho más cómputo. BPT ya sabe codificar formas y "
     "generar mallas; se reutilizan 796 tensores y solo se aprenden las piezas del vocabulario nuevo."),
    ("¿Qué significa que la pérdida de validación sea 1,165?",
     "En promedio, el modelo asigna al token correcto una probabilidad equivalente a elegir entre ~3 opciones (e<super>1,165</super> ≈ 3,2), "
     "frente a 73 729 al inicio. Acierta el token exacto el 77 % de las veces."),
    ("¿Hay sobreajuste? ¿Qué se haría distinto?",
     "Sí: desde ~12 épocas la validación se estanca. Se podría usar detención temprana, aumentación geométrica (rotar y escalar las mallas, "
     "lo que exige volver a tokenizar) o más datos (los 160 fragmentos de Objaverse en lugar de 10)."),
    ("¿Cómo se garantiza que la comparación sea justa?",
     "Todos los métodos reciben las mismas entradas, el mismo presupuesto de caras (el del artista) y se miden con las mismas métricas "
     "tras la misma normalización, sobre los mismos objetos. Las pruebas son pareadas por objeto."),
    ("¿El modelo usa la malla del artista para generar?",
     "No. Solo recibe 4 096 puntos de la malla densa. La malla del artista sirve para entrenar y como referencia al medir."),
    ("¿Cuál es la mayor limitación actual?",
     "Que al generar libremente el modelo cae en bucles de repetición: F-score mediano 0,03 (0,12 con temperatura 1,0) frente a 0,84 de QEM. "
     "Además, la entrada del dataset es sintética y el modelo se sobreajusta con 5 213 mallas."),
    ("¿Por qué el modelo acierta el 77 % de los tokens y aun así genera mal?",
     "Porque al entrenar siempre ve el contexto correcto, y al generar ve sus propias predicciones. Un error lleva a un contexto que nunca vio, "
     "produce más errores y termina repitiendo caras (sesgo de exposición). Los bucles empiezan hacia el token 261, mucho antes del reinicio "
     "de ventana."),
]
for q, r in preguntas:
    e.append(KeepTogether([Paragraph(f"<b>P. {q}</b>", B), Paragraph(f"R. {r}", ParagraphStyle("r", parent=B, leftIndent=12)), Spacer(1, 3)]))
e.append(PageBreak())

# ------------------------------------------------------------------ 12
h1("12. Cifras clave para memorizar")
tabla(["Dato", "Valor"], [
    ["Pares en el dataset", "6 770 (5 213 entrenamiento, 274 validación, 278 prueba, sin escenas)"],
    ["Resolución de cuantización", "9 bits = 512 niveles por eje"],
    ["Vocabulario BPT-Q", "73 729 tokens"],
    ["Tokens por malla (mediana)", "~9 600; el 57 % supera el contexto de 8 192"],
    ["Caras perdidas al cuantizar", "24,4 % a 7 bits → 1,8 % a 9 bits"],
    ["BPT-Q frente a BPT (misma resolución)", "19 % más corta, ida y vuelta 100 % exacta"],
    ["Parámetros del modelo", "852 M (24 capas, d = 1 024)"],
    ["Entrada del modelo", "4 096 puntos con normales → 257 latentes"],
    ["Velocidad de entrenamiento", "38 500 tokens/s en una H100 (×1,46 tras optimizar)"],
    ["Fase 1", "28 428 pasos, 2 092 M tokens, 16,1 h, ≈ USD 78"],
    ["Resultado fase 1", "pérdida de validación 11,23 → 1,165; acierto de token 77 %"],
    ["Generación (32 objetos)", "F-score mediano 0,029; 2 de 32 terminan; bucles de repetición"],
    ["Mejor muestreo (16 objetos)", "temperatura 1,0: F-score 0,12; el bucle empieza hacia el token 936"],
    ["Mejor línea base en fidelidad", "QEM y QuadWild (F-score 0,87)"],
    ["Mejor línea base en topología", "QuadriFlow (100 % quads, 100 % manifold, valencia 4: 0,96)"],
], [7, 9])


def pie(c, d):
    c.setFont("TNR", 8.5)
    c.drawString(2.2 * cm, 1.2 * cm, "Guía de estudio · QuadSmith")
    c.drawRightString(A4[0] - 2.2 * cm, 1.2 * cm, f"Página {d.page}")


SimpleDocTemplate(SALIDA, pagesize=A4, leftMargin=2.5 * cm, rightMargin=2.5 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
                  title="Guía de estudio QuadSmith", author="Victor Leandro Zavala Culis").build(e, onFirstPage=pie, onLaterPages=pie)
print("ok", SALIDA)
