# Diagnóstico del Enfoque Actual de QuadSmith y Alternativas para Alcanzar el Objetivo de la Tesis

**Objetivo de la tesis:** Desarrollar y evaluar un modelo abierto, reproducible y utilizable en producción de retopología *quad-dominante* que convierta mallas densas generadas por modelos *image-to-3D* en mallas de baja poligonización con calidad topológica de artista ([`short_paper.py`](file:///d:/Master/Seminario%20de%20Inv/text%20to%203D%20retopo/codigo/documentos/short_paper.py#L121-L132)).

Este documento analiza por qué la arquitectura y el entrenamiento actuales de **QuadSmith** fallan en generación libre y presenta cuatro opciones concretas —ordenadas de mayor a menor viabilidad/impacto— para cumplir el objetivo de la tesis dentro de un presupuesto realista de tiempo y cómputo.

---

## 1. Diagnóstico: por qué falla la configuración actual

Los resultados de la Fase 1 ([`labs_content.py`](file:///d:/Master/Seminario%20de%20Inv/text%20to%203D%20retopo/codigo/documentos/labs_content.py#L590-L643), [`labs_content.py`](file:///d:/Master/Seminario%20de%20Inv/text%20to%203D%20retopo/codigo/documentos/labs_content.py#L795-L850)) muestran una brecha severa entre la pérdida por token y la generación real:

- **Validación (con contexto real / *teacher forcing*):** la pérdida cae de `11,23` a `1,160` nats/token (mejor en el paso `24 000`, estancada desde el paso `~16 000`) y el acierto de token alcanza `77,3 %` (frente a `91,4 %` y `0,38` nats/token en entrenamiento).
- **Generación libre (32 objetos de prueba):** `F-score@0,01` mediano de `0,029` (frente a `0,844` de QEM, `0,862` de MeshAnything V2 y `0,740` de QuadriFlow), Chamfer L1 de `0,1256`, solo `2/32` secuencias terminan con `EOS` y apenas el `8 %` de las caras generadas son distintas.
- **Prueba de muestreo (16 objetos cortos):** el bucle de repetición comienza en la mediana en el **token `261`** con `T = 0,5` (mucho antes del primer reinicio de ventana en `8 192` tokens). Subir a `T = 1,0` eleva el F-score mediano a `0,121` (aún insuficiente), y bloquear 16-gramas solo produce casi-copias (`20 %` de caras únicas).

Al revisar el código fuente emergen cuatro causas estructurales:

### 1.1. Explosión de vocabulario a 9 bits (`73 729` tokens) y pérdida de pesos preentrenados
En [`bpt_q.py`](file:///d:/Master/Seminario%20de%20Inv/text%20to%203D%20retopo/codigo/tokenizacion/bpt_q.py#L14-L40), pasar de la resolución de BPT original (`7` bits, `9 217` tokens) a `9` bits (`16^3 = 4 096` bloques y `32^3 = 32 768` desplazamientos) amplía el vocabulario a **`73 729` tokens**. Como consecuencia, en [`modelo.py`](file:///d:/Master/Seminario%20de%20Inv/text%20to%203D%20retopo/codigo/entrenamiento/modelo.py#L61-L93), las capas `token_embed`, `tipo_embed` y `to_logits` (`NUEVOS`) deben **inicializarse desde cero** en lugar de heredar los pesos de `bpt-8-16-500m.pt`.

Esto implica entrenar desde cero `~151 millones` de parámetros (~30 % de todo el modelo) sobre apenas `5 213` mallas. Con `32 768` tokens de desplazamiento atómicos, la inmensa mayoría de coordenadas aparece muy pocas veces y el modelo no posee sesgo inductivo espacial entre desplazamientos vecinos: si falla un solo desplazamiento, entra en una región fuera de distribución y colapsa en repeticiones locales.

### 1.2. Ausencia de aumentación geométrica
En [`datos.py`](file:///d:/Master/Seminario%20de%20Inv/text%20to%203D%20retopo/codigo/entrenamiento/datos.py#L38-L45), `Ventanas.nube_de` solo añade ruido gaussiano de `0,002` a los puntos, sin rotaciones, simetrías/espejos ni variaciones de escala. Entrenar un modelo de `~500 M` de parámetros durante `22,5` épocas sin aumentación sobre `5 213` objetos explica el sobreajuste observado (`91,4 %` acierto en entrenamiento vs. `77,3 %` en validación).

### 1.3. Condicionamiento global comprimido y sin control de presupuesto
`PointConditioner` (`miche-256-feature` en [`modelo.py`](file:///d:/Master/Seminario%20de%20Inv/text%20to%203D%20retopo/codigo/entrenamiento/modelo.py#L56-L57)) resume `4 096` puntos en `257` latentes globales. Para geometría fina o partes delgadas, `257` tokens latentes no bastan para que el decodificador rastree qué zonas de la superficie ya cubrió y cuándo debe emitir `EOS`. Además, aunque [`estimar_entrenamiento.py`](file:///d:/Master/Seminario%20de%20Inv/text%20to%203D%20retopo/codigo/modal/estimar_entrenamiento.py#L21) contemplaba un token de presupuesto, [`bpt_q.py`](file:///d:/Master/Seminario%20de%20Inv/text%20to%203D%20retopo/codigo/tokenizacion/bpt_q.py) y [`datos.py`](file:///d:/Master/Seminario%20de%20Inv/text%20to%203D%20retopo/codigo/entrenamiento/datos.py) no condicionan el número de caras objetivo.

### 1.4. Por qué DPO no resolverá el problema en el estado actual
La optimización directa de preferencias (DPO) requiere muestrear pares `(y+, y-)` de la política base donde al menos `y+` sea una malla geométricamente válida y completa. Con un F-score mediano de `0,029` y bucles desde el token `261`, la política base no genera candidatos válidos suficientes para extraer una señal útil de preferencia topológica.

---

## 2. Mejores opciones para alcanzar el objetivo de la tesis

### Opción 1: Generación factorizada por flujo no autorregresiva (ajustar LATO.2 para quads) — *Mejor alternativa de paradigma*

En [`lato2_local.py`](file:///d:/Master/Seminario%20de%20Inv/text%20to%203D%20retopo/codigo/lineabase/lato2_local.py) ya tienes instalado y operativo **LATO.2** (licencia MIT, citado en [`refs.py`](file:///d:/Master/Seminario%20de%20Inv/text%20to%203D%20retopo/codigo/documentos/refs.py#L113-L114)), que factoriza la generación en un **flujo continuo de vértices** y un **flujo de topología/conectividad** con control explícito del número de vértices (`200–5 000`).

- **Por qué supera al enfoque actual:**
  - Al predecir vértices en espacio continuo mediante *flow matching*, **elimina de raíz los bucles de repetición autorregresivos** y la pérdida por cuantización en rejilla.
  - Resuelve directamente las dos brechas que identificaste en [`short_paper.py`](file:///d:/Master/Seminario%20de%20Inv/text%20to%203D%20retopo/codigo/documentos/short_paper.py#L60-L61): LATO.2 no fue entrenado con entradas ruidosas *image-to-3D* ni evaluado con métricas topológicas de quads.
- **Cómo implementarlo en la tesis:**
  1. Hacer *fine-tuning* de LATO.2 sobre tus `6 770` pares `(entrada S2, artista_quad)` para adaptarlo al ruido y engrosamiento de *marching cubes*.
  2. Adaptar su etapa de reconstrucción de conectividad (o aplicar un emparejamiento/disolución de aristas guiado por la topología predicha) para obtener mallas *quad-dominantes* y evaluarlas con tu protocolo ya construido.

---

### Opción 2: Campo de cruz neuronal + cuadrangulación clásica (enfoque híbrido) — *Máxima fiabilidad topológica y manifold*

En la Tabla 1 de [`short_paper.py`](file:///d:/Master/Seminario%20de%20Inv/text%20to%203D%20retopo/codigo/documentos/short_paper.py#L71-L83), **QuadriFlow** ya obtiene `1,00` de proporción de quads, `0,96` en vértices de valencia 4, `0,95` de jacobiano escalado y `100 %` de mallas *manifold*, con un F-score de `0,78`. Sus dos debilidades son no aprender convenciones de flujo de aristas de artista y degradarse ante autointersecciones o ruido en mallas *image-to-3D*.

- **Por qué supera al enfoque actual:**
  - En lugar de obligar a un Transformer de `500 M` de parámetros a reconstruir coordenadas 3D y conectividad token por token, la red neuronal aprende únicamente a predecir un **campo de cruz (orientación de aristas), mapa de densidad/tamaño y líneas de rasgo** sobre la superficie de entrada (en la línea de `neurcross` y `crossgen`, ya referenciados en [`refs.py`](file:///d:/Master/Seminario%20de%20Inv/text%20to%203D%20retopo/codigo/documentos/refs.py#L16)).
  - Un solver clásico (QuadriFlow, LibQEx o QuadWild-BiMDF) extrae la malla final garantizando geometría limpia, alta regularidad de valencia y topología *manifold*.
- **Ventaja práctica:** Entrenamiento mucho más ligero y estable con `5 213` mallas, sin riesgo de agujeros ni secuencias infinitas.

---

### Opción 3: Operador neuronal *Tri-to-Quad* sobre malla simplificada (estilo QuadLink) — *Menor riesgo de falla geométrica*

Tu evaluación preliminar muestra que **QEM** (`F-score 0,87`) y **MeshAnything V2** (`F-score 0,82`) ya conservan muy bien la forma de las entradas S2, pero entregan solo triángulos.

- **Por qué supera al enfoque actual:**
  - En lugar de generar vértices y caras desde cero, se parte de una malla triangular simplificada al presupuesto objetivo y se entrena una red sobre grafos (*GNN* o *Edge-Transformer*, en la línea de `quadlink` en [`refs.py`](file:///d:/Master/Seminario%20de%20Inv/text%20to%203D%20retopo/codigo/documentos/refs.py#L16) o una versión aprendida de [`recuperar_quads`](file:///d:/Master/Seminario%20de%20Inv/text%20to%203D%20retopo/codigo/dataset/03_recuperar_quads.py#L73-L104)) para decidir qué aristas colapsar, voltear o disolver para formar quads con flujo de artista.
  - Al operar sobre conectividad ya existente, **es imposible que el modelo alucine vértices repetidos o entre en bucles sin fin**.

---

### Opción 4: Mantener QuadSmith (BPT-Q autorregresivo), corrigiendo 4 cuellos de botella antes de DPO

Si deseas conservar el Transformer autorregresivo con BPT-Q como contribución principal de la tesis, es necesario corregir la etapa de ajuste fino supervisado (SFT) antes de pasar a DPO:

1. **Conservar el vocabulario de 7 bits de BPT (`9 217` tokens) o factorizar coordenadas `(x, y, z)`:**
   - **Vía más rápida:** Mantener la rejilla de `7` bits (`8^3 × 16^3`) para **heredar intactos los pesos preentrenados `token_embed` y `to_logits` de BPT** (añadiendo solo la marca de vértice opuesto de quad con un desplazamiento de vocabulario mínimo o una cabeza binaria auxiliar) y recuperar precisión sub-voxel proyectando/refinando los vértices generados sobre la superficie S2 mediante un MLP ligero o proyección al punto más cercano.
   - **Vía alternativa:** Si se mantienen `9` bits, factorizar cada desplazamiento en tres sub-tokens independientes `(dx, dy, dz)` de `32` o `512` valores cada uno en lugar de `32 768` clases conjuntas, eliminando la escasez del vocabulario.
2. **Aumentación geométrica y ampliación de datos:**
   - Incorporar rotaciones aleatorias (o simetrías ortogonales/especulares actualizando normales y orientación de caras) en [`datos.py`](file:///d:/Master/Seminario%20de%20Inv/text%20to%203D%20retopo/codigo/entrenamiento/datos.py).
   - Ampliar las `5 213` mallas usando Objaverse-XL (`objaversexl`) y añadir pares con salidas reales de generadores abiertos (`trellis2`, `hunyuan21`, `triposg`) además de S2 sintético.
3. **Detención temprana y mitigación del sesgo de exposición:**
   - Detener el entrenamiento alrededor del paso `16 000` (donde se estanca la validación, reduciendo el costo a la mitad).
   - Aplicar *scheduled sampling* (mezclar tokens predichos por el modelo durante el entrenamiento) para que aprenda a recuperarse de sus propios errores y a emitir `EOS`.
4. **DPO en Fase 2 solo tras estabilizar SFT:**
   - Aplicar DPO con recompensas topológicas (`proporcion_quads`, `vertices_regulares_val4`, `es_manifold` y Chamfer) únicamente cuando el modelo SFT alcance `F-score > 0,6` y termine secuencias con `EOS` de forma consistente.

---

## 3. Comparativa y recomendación

| Opción | Resuelve bucles de repetición | Reutiliza tu dataset (`6 770` pares) | Garantía *manifold* / quads | Esfuerzo y riesgo de implementación |
| :--- | :---: | :---: | :---: | :--- |
| **1. Fine-tuning de LATO.2 (flujo factorizado)** | Sí (no autorregresivo) | Sí | Media–Alta (requiere adaptar salida a quads) | **Medio** — el código base ya corre en local |
| **2. Campo de cruz neuronal + QuadriFlow/QuadWild** | Sí (solver geométrico) | Sí | **Muy alta** (`~100 %` manifold) | **Medio** — requiere extraer campos de cruz de referencia |
| **3. Operador neuronal *Tri-to-Quad* (sobre QEM/MeshAnything)** | Sí (opera sobre malla) | Sí | Alta (hereda validez de entrada) | **Bajo–Medio** — entrenamiento rápido sobre grafos |
| **4. Corregir BPT-Q (7 bits + refinamiento / factorización + aumentación)** | Parcial (requiere mitigar *exposure bias*) | Sí (requiere más datos/aumentación) | Baja–Media (depende de DPO posterior) | **Alto** — requiere reentrenar y validar antes de DPO |

**Recomendación práctica para cerrar la tesis con resultados sólidos:**
- Si priorizas **obtener un modelo abierto funcional, reproducible y competitivo frente a las líneas base** dentro del calendario de tesis, **migrar hacia la Opción 1 (LATO.2 adaptado a S2 + quads) o la Opción 2 (campo de cruz neuronal + QuadriFlow)** ofrece la mayor probabilidad de éxito técnico.
- Si priorizas **defender exactamente la contribución de tokenización BPT-Q**, implementa primero los cambios de la **Opción 4** (especialmente evitar los `32 768` tokens de desplazamiento entrenados desde cero y añadir aumentación geométrica) antes de invertir presupuesto de GPU en DPO.
