# Datasheet: QuadSmith-Pairs

Ficha del dataset según las siete secciones de Gebru et al. (2021), *Datasheets for Datasets*.

## 1. Motivación

- **Propósito:** entrenar y evaluar modelos que conviertan mallas de triángulos densas, como las que producen los generadores *image-to-3D*, en mallas dominantes en quads hechas por artistas. No existía un conjunto abierto de pares (malla densa, malla de artista con quads).
- **Creador:** Victor Leandro Zavala Culis, como parte de una tesis de maestría.
- **Financiamiento:** sin financiamiento externo; el cómputo en la nube (Modal) lo pagó el autor.

## 2. Composición

- **Instancias:** pares de mallas 3D. Cada par tiene una malla de artista dominante en quads (objetivo) y una malla densa sintética S2 derivada de ella (entrada).
- **Cantidad:** 6 770 pares de 10 de los 160 fragmentos de Objaverse (unos 50 000 objetos revisados).
- **Particiones:** 6 125 de entrenamiento, 318 de validación y 327 de prueba (90/5/5), asignando completos los grupos de casi-duplicados a una sola partición para evitar fuga.
- **Muestra:** no es representativa de todos los modelos 3D; está sesgada hacia modelos de Sketchfab con licencia abierta, tamaño moderado (400–50 000 triángulos) y al menos 80 % de quads recuperados. El 51 % no tiene categoría; las más frecuentes son arquitectura (620), muebles y hogar (524) y arte abstracto (336).
- **Etiquetas y metadatos:** UID de Objaverse, licencia, autor, URL, categoría, conteos de caras y vértices, proporción de quads, aristas de frontera y no manifold, componentes, grupo de duplicados, partición y una marca de posible escena.
- **Ruido conocido:** 1 005 pares están marcados como posibles escenas (varios objetos) y no se usaron para entrenar. La reconstrucción de quads es una aproximación voraz y puede emparejar mal algunos triángulos.
- **Recursos externos:** las mallas dependen de Objaverse en Hugging Face (`allenai/objaverse`). Este repositorio no las redistribuye.
- **Datos personales:** no contiene datos personales más allá del nombre de usuario público del autor de cada modelo, que se conserva para la atribución que exigen las licencias.

## 3. Proceso de recolección

- **Fuente:** metadata y GLB de Objaverse 1.0, descargados con `huggingface_hub`.
- **Filtros:**
  - F0, licencia: solo CC0, CC BY y CC BY-SA.
  - F1, tamaño: entre 400 y 50 000 triángulos y GLB de hasta 25 MB.
  - F2, validez geométrica de la malla.
  - F3, origen: se descartan escaneos y fotogrametría por palabras clave en nombre, descripción y etiquetas.
  - F4, quads: proporción mínima de 0,80 tras reconstruir los quads.
  - F5, deduplicación geométrica con histogramas D2 y caja envolvente.
- **Periodo:** construido en noviembre de 2026 (piloto local el 1 de noviembre; versión completa en Modal).
- **Revisión ética:** no hubo revisión institucional; no se recolectaron datos de personas.

## 4. Preprocesamiento

- Soldadura de vértices duplicados y reconstrucción de quads uniendo pares de triángulos (`03_recuperar_quads.py`).
- Entrada S2: campo de distancia sin signo en una rejilla de 256³, marching cubes y perturbaciones (ruido, suavizado y agujeros pequeños) para imitar la salida de un generador *image-to-3D* (`04_sintetizar_entrada.py`).
- Tokenización BPT-Q a 9 bits (`codigo/tokenizacion/bpt_q.py`).
- Los GLB originales se conservan en el volumen de trabajo; todo el software de preprocesamiento está en `codigo/dataset/`.

## 5. Usos

- **Usado para:** ajuste fino de QuadSmith (fase 1) y evaluación de seis métodos de retopología.
- **Otros usos posibles:** evaluación de remallado, estudios de topología de mallas de artista.
- **Usos desaconsejados:** como muestra representativa de todos los modelos 3D, o para evaluar generadores reales, porque la entrada S2 es sintética.

## 6. Distribución

- En este repositorio solo se publican tablas de metadatos y métricas (`datos/`), no las mallas.
- Cada malla mantiene la licencia de su autor (CC BY: 6 627; CC BY-SA: 141; CC0: 2) y debe atribuirse según la URL registrada.
- Los metadatos derivados se distribuyen bajo CC BY 4.0. Está previsto archivar una versión con DOI en Zenodo.

## 7. Mantenimiento

- Lo mantiene el autor a través de los *issues* de este repositorio.
- Las correcciones se publicarán como nuevas versiones etiquetadas; las anteriores seguirán disponibles en el historial de Git.
