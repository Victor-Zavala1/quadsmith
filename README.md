# QuadSmith

Retopología abierta y dominante en quads para mallas generadas por modelos *image-to-3D*, con un transformer autorregresivo.

Los generadores abiertos de imagen a 3D producen geometría detallada, pero sus salidas son mallas de triángulos densas e irregulares que requieren retopología manual antes de animarlas o usarlas en tiempo real. QuadSmith busca convertir esas mallas densas en mallas dominantes en quads con un presupuesto de caras definido por el usuario, usando un modelo y datos abiertos.

Proyecto de tesis de maestría (Seminario de Investigación). Autor: **Victor Leandro Zavala Culis**.

> **Estado:** prototipo de investigación. El dataset, el tokenizador, el entrenamiento de la fase 1 y la evaluación de líneas base están hechos. La **generación libre todavía falla** (resultado negativo, ver [Resultados](#resultados)). Los pesos entrenados no se publican en este repositorio.

## Contenido

```
quadsmith/
├── README.md
├── LICENSE                  # Apache-2.0 (código)
├── CITATION.cff
├── DATASHEET.md             # ficha del dataset (Gebru et al., 2021)
├── MODEL_CARD.md            # ficha del modelo (Mitchell et al., 2019)
├── requirements.txt
├── codigo/
│   ├── dataset/             # pasos 01–05: metadatos, descarga, recuperación de quads, entrada S2, particiones
│   ├── tokenizacion/        # BPT-Q: tokenización por bloques y parches para triángulos y quads
│   ├── entrenamiento/       # modelo, ventanas de datos, bucle de entrenamiento y generación con caché KV
│   ├── lineabase/           # envoltorio local de LATO.2 (preparado, no ejecutado)
│   ├── modal/               # apps de Modal: datos, líneas base y entrenamiento en GPU
│   ├── metricas_malla.py    # Chamfer, Hausdorff, F-score, proporción de quads, valencia, Jacobiano
│   ├── prueba_metricas.py   # prueba de humo de las métricas con mallas sintéticas
│   ├── ahp.py               # evaluación multicriterio (AHP) de alternativas
│   ├── tamano_muestra.py    # cálculo del tamaño de muestra
│   └── documentos/          # generadores de los laboratorios, el short paper y la tesis (python-docx)
├── datos/                   # solo tablas pequeñas: registros, métricas y estadísticas (sin mallas)
├── figuras/                 # figuras usadas en los documentos
└── docs/                    # guía de estudio y análisis de alternativas
```

## Instalación

Probado con Python 3.11 en Windows 11 y GPU RTX 3060 de 12 GB (pruebas locales). El entrenamiento y las líneas base pesadas se ejecutaron en [Modal](https://modal.com).

```bash
python -m venv .venv
.venv\Scripts\activate          # en Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

PyTorch se instala aparte según tu versión de CUDA (ver <https://pytorch.org>). Las imágenes de Modal fijan sus propias versiones dentro de cada script de `codigo/modal/`.

El modelo se inicializa con los pesos de BPT (`bpt-8-16-500m`) y necesita una copia local del repositorio [Tencent-Hunyuan/bpt](https://github.com/Tencent-Hunyuan/bpt), que no se incluye aquí y tiene su propia licencia.

## Uso

### 1. Construir el dataset QuadSmith-Pairs (local)

```bash
cd codigo/dataset
python 01_metadatos.py --shards 10        # filtra la metadata de Objaverse (10 de 160 fragmentos)
python 02_descargar.py --n 0              # descarga los GLB candidatos
python 03_recuperar_quads.py --procesos 6 # reconstruye quads y aplica filtros de validez
python 04_sintetizar_entrada.py --res 256 # entrada densa sintética S2 (marching cubes + perturbaciones)
python 05_particiones.py                  # deduplicación geométrica y particiones 90/5/5
```

Los datos se escriben en `datos/`. La variable de entorno `QUADSMITH_DATOS` permite apuntar a otra carpeta.

### 2. Tokenización BPT-Q

```bash
cd codigo/tokenizacion
python prueba_ida_vuelta.py ../../datos/artista_quad --bpt <ruta al repo de BPT>
```

### 3. Líneas base, entrenamiento y generación (Modal, con costo)

> Estas etapas usan GPU en la nube y **generan costos**. Revisa la estimación antes de lanzarlas (`codigo/modal/estimar_entrenamiento.py`) y considera CPU y RAM, no solo la GPU.

```bash
cd codigo/modal
python -m modal run quadsmith_datos.py --etapa dataset
python -m modal run quadsmith_lineabase.py --etapa tokens
python -m modal run quadsmith_lineabase.py --etapa clasicos
python -m modal run quadsmith_entrenamiento.py --etapa piloto
python -m modal run --detach quadsmith_entrenamiento.py --etapa fase1
python -m modal run quadsmith_lineabase.py --etapa evaluar
```

### 4. Métricas de una malla

```bash
cd codigo
python metricas_malla.py referencia.obj candidata.obj --muestras 100000 --tau 0.01
```

## Resultados

Todas las cifras salen de los archivos de `datos/`.

**Dataset.** 6 770 pares (malla densa S2 y malla de artista) de 10 fragmentos de Objaverse: 6 125 de entrenamiento, 318 de validación y 327 de prueba. La mediana de la proporción de quads de las mallas de artista es 0,90. Se marcaron 1 005 pares como posibles escenas y se excluyeron del entrenamiento; quedan 5 765 (5 213 / 274 / 278). En ellos, BPT-Q a 9 bits da una mediana de 9 562 tokens por malla, el 57 % supera los 8 192 tokens y la ida y vuelta es exacta en el 100 % de los casos.

**Entrenamiento (fase 1).** Ajuste fino desde BPT con ventanas de 8 192 tokens: 28 428 pasos con entropía cruzada en una H100 (16,1 h, unos USD 78 contando CPU y RAM). La pérdida de validación bajó de 11,23 a 1,165, con un acierto por token de 77 % en validación y 91 % en entrenamiento: el modelo sobreajusta. Curva: `figuras/fig_curvas_fase1.png`; registro: `datos/entrenamiento/fase1_registro.jsonl`.

**Líneas base sin entrenamiento** (40 objetos de prueba con salida válida en todos los métodos, medianas frente a la malla del artista; `datos/lineabase/metricas.parquet`):

| Método | F-score@0,01 | Chamfer L1 | Proporción de quads | Caras |
|---|---|---|---|---|
| QEM | 0,867 | 0,0064 | 0,00 | 6 128 |
| QuadWild-BiMDF | 0,868 | 0,0062 | 1,00 | 31 526 |
| MeshAnything V2 | 0,825 | 0,0092 | 0,00 | 1 481 |
| Instant Meshes | 0,782 | 0,0069 | 1,00 | 2 482 |
| QuadriFlow | 0,779 | 0,0068 | 1,00 | 3 114 |
| BPT | 0,233 | 0,0482 | 0,00 | 2 752 |

**QuadSmith (generación, resultado negativo).** En 32 objetos de prueba, la mediana del F-score es 0,029 y la de Chamfer L1, 0,126 (`datos/lineabase/metricas_quadsmith.parquet`). Solo 2 de 32 salidas llegan al fin de secuencia: el modelo cae en bucles de repetición. En una prueba de muestreo con 16 objetos, los bucles empiezan muy pronto (mediana en el token 261 con temperatura 0,5), y la mejor configuración (temperatura 1,0) alcanza un F-score mediano de 0,12 (`datos/lineabase/metricas_muestreo.parquet`). Las hipótesis de trabajo son el sobreajuste y el sesgo de exposición.

## Datos

Este repositorio **no incluye mallas** (GLB u OBJ). Los modelos de Objaverse conservan la licencia de su autor (CC BY 6 627, CC BY-SA 141 y CC0 2), por lo que solo se publican identificadores, metadatos y la URL de cada objeto. Para reconstruir el dataset, ejecuta los pasos 01–05. Detalles en [DATASHEET.md](DATASHEET.md).

## Citar

Ver [CITATION.cff](CITATION.cff).

## Licencia

El código se distribuye bajo la licencia [Apache-2.0](LICENSE). Los modelos 3D de terceros mantienen sus licencias originales y los pesos de BPT, la suya.
