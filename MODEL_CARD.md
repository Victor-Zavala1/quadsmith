# Model card: QuadSmith (fase 1)

Ficha del modelo según Mitchell et al. (2019), *Model Cards for Model Reporting*.

## Detalles

- **Tipo:** transformer decodificador autorregresivo que genera una malla tokenizada con BPT-Q a partir de una nube de puntos de la malla densa.
- **Inicialización:** pesos de BPT (`bpt-8-16-500m`, Tencent Hunyuan); se reinician los *embeddings* y la capa de salida porque el vocabulario BPT-Q a 9 bits tiene 73 729 tokens.
- **Entrenamiento:** entropía cruzada, ventanas de 8 192 tokens, 65 536 tokens por paso, tasa de aprendizaje 1e-4 (1e-3 en capas nuevas), 28 428 pasos en una GPU H100 (16,1 h).
- **Pesos:** no se publican en este repositorio.

## Uso previsto

Investigación sobre retopología automática. **No apto para producción:** la generación libre todavía falla.

## Métricas

F-score@0,01 y distancia de Chamfer frente a la malla del artista, más métricas topológicas (proporción de quads, valencia, singularidades y Jacobiano escalado). Implementadas en `codigo/metricas_malla.py`.

## Resultados

| Medida | Valor |
|---|---|
| Pérdida de validación final | 1,165 |
| Acierto por token (validación / entrenamiento) | 77 % / 91 % |
| F-score mediano en generación (32 objetos) | 0,029 |
| Salidas que llegan al fin de secuencia | 2 de 32 |
| F-score mediano con temperatura 1,0 (16 objetos) | 0,12 |

El modelo sobreajusta y cae en bucles de repetición muy pronto (mediana en el token 261).

## Limitaciones y riesgos

- Entrenado con un dataset pequeño (5 213 pares) y entradas sintéticas.
- Las salidas pueden ser mallas no manifold o incompletas.
- El modelo base tiene su propia licencia, que heredan los pesos derivados.
