"""Prueba de ida y vuelta de BPT-Q y comparación de longitud con BPT original.

Para cada malla objetivo: prepara (cuantiza a --bits), serializa, deserializa y comprueba que
el conjunto de caras reconstruido es idéntico al preparado (la orientación de cada cara solo se
conserva si el abanico tiene bobinado coherente; como en BPT, se corrige al decodificar). Además tokeniza la misma malla
triangulada con el BPT original (si se indica su repositorio) para comparar longitudes.

Uso:
    python prueba_ida_vuelta.py ../../datos/artista_quad --bpt <ruta al repo Tencent-Hunyuan/bpt>
"""
import argparse
import glob
import os
import sys
import time
from collections import Counter

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpt_q  # noqa: E402
from metricas_malla import leer_obj_poligonal, triangular  # noqa: E402

ESCALA = 1.9  # el dataset está en [-0.5, 0.5]; BPT trabaja en [-0.95, 0.95]


def caras_por_coordenada(q, caras, orientada=True):
    """Multiconjunto de caras por coordenadas; sin orientación compara solo los vértices de cada cara."""
    out = Counter()
    for c in caras:
        t = [tuple(q[i]) for i in c]
        if not orientada:
            out[tuple(sorted(t))] += 1
            continue
        k = min(range(len(t)), key=t.__getitem__)
        out[tuple(t[k:] + t[:k])] += 1
    return out


def probar(ruta, serializar_bpt=None):
    v, caras = leer_obj_poligonal(ruta)
    t0 = time.time()
    q, prep, degeneradas = bpt_q.preparar(v * ESCALA, caras)
    tokens = bpt_q.serializar(q, prep)
    t_ser = time.time() - t0
    q2, caras2, ignorados = bpt_q.deserializar(np.append(tokens, bpt_q.EOS))
    exacta = caras_por_coordenada(q, prep, False) == caras_por_coordenada(q2, caras2, False)
    orientada = caras_por_coordenada(q, prep) == caras_por_coordenada(q2, caras2)
    r = {
        "uid": os.path.basename(ruta)[:-4], "caras": len(caras), "caras_preparadas": len(prep),
        "quads": sum(len(c) == 4 for c in prep), "degeneradas_cuant": degeneradas,
        "tokens_bptq": len(tokens), "ida_vuelta_exacta": exacta, "orientacion_conservada": orientada, "ignorados": ignorados,
        "t_serializar_s": t_ser,
    }
    if serializar_bpt is not None:
        tri = triangular(prep)
        malla = bpt_q.a_bpt(bpt_q.descuantizar(q), tri)
        try:
            r["tokens_bpt"] = len(serializar_bpt(malla))
        except AssertionError:  # BPT original exige que el recorrido agote todos los grados
            r["tokens_bpt"] = np.nan
        r["tokens_ingenuo_tri"] = 9 * len(tri)
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta")
    ap.add_argument("--bpt", help="repo de BPT para comparar con la serialización original")
    ap.add_argument("--salida", default="ida_vuelta.csv")
    ap.add_argument("--bits", type=int, default=9)
    ap.add_argument("--despl", type=int, default=32, help="desplazamientos por eje dentro de cada bloque")
    a = ap.parse_args()
    bpt_q.configurar(a.bits, a.despl)
    print(f"BPT-Q a {a.bits} bits, bloques {bpt_q.BLOQUE}^3 x desplazamientos {bpt_q.DESPL}^3, vocabulario {bpt_q.VOCAB}")
    serializar_bpt = None
    if a.bpt:
        sys.path.insert(0, a.bpt)
        from model.serializaiton import BPT_serialize as serializar_bpt
    filas = [probar(p, serializar_bpt) for p in sorted(glob.glob(os.path.join(a.carpeta, "*.obj")))]
    df = pd.DataFrame(filas)
    df.to_csv(a.salida, index=False)
    print(f"Mallas: {len(df)}   ida y vuelta exacta (vértices y caras): {df.ida_vuelta_exacta.mean():.1%}   "
          f"con orientación de todas las caras: {df.orientacion_conservada.mean():.1%}")
    print(f"Caras degeneradas por cuantización: mediana {df.degeneradas_cuant.median():.0f}, "
          f"{(df.degeneradas_cuant > 0).mean():.0%} de mallas con alguna")
    print(df[[c for c in df.columns if c.startswith("tokens")]].describe().round(0).to_string())
    if "tokens_bpt" in df:
        print(f"\nBPT-Q / BPT (mediana del cociente): {(df.tokens_bptq / df.tokens_bpt).median():.3f}")
        print(f"BPT-Q / ingenuo triangular: {(df.tokens_bptq / df.tokens_ingenuo_tri).median():.3f}")


if __name__ == "__main__":
    main()
