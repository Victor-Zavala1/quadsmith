# datos/

Solo se incluyen tablas pequeñas. Las mallas se regeneran con `codigo/dataset/01–05` (ver DATASHEET.md).

| Archivo | Contenido |
|---|---|
| `pares_vol.parquet` | Los 6 770 pares del dataset completo: metadatos, licencia, autor, URL, grupo y partición |
| `pares.parquet` | Los 89 pares del piloto local |
| `registro_procesamiento.parquet` | Registro del piloto local (300 objetos) |
| `tokens_estadisticas.parquet` | Longitud BPT-Q a 9 bits, pérdida por cuantización e ida y vuelta por malla |
| `tokens_estadisticas_7bits.parquet` | Lo mismo para la primera tokenización a 7 bits |
| `entrenamiento/fase1_registro.jsonl` | Registro del entrenamiento de la fase 1 |
| `lineabase/metricas.parquet` | Métricas de las líneas base frente a la malla del artista |
| `lineabase/metricas_quadsmith.parquet` | Métricas de la generación de QuadSmith (32 objetos) |
| `lineabase/metricas_muestreo.parquet` | Métricas de la prueba de muestreo (16 objetos, 4 configuraciones) |
| `lineabase/registro_*.parquet` | Tiempos y estado por objeto de cada método |
| `lineabase/uids_49.txt` | UIDs del subconjunto de evaluación |
