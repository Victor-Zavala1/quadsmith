"""Paso 1: descarga la metadata de Objaverse y aplica los filtros F0 (licencia), F1 (tamaño) y F3 (escaneos).

Uso:
    python 01_metadatos.py --shards 10      # piloto (10 de 160 fragmentos = 50 000 objetos)
    python 01_metadatos.py --shards 160     # completo

Salida: datos/candidatos.parquet con una fila por objeto que pasa los filtros de metadata,
y un resumen del embudo de filtrado por consola.
"""
import argparse
import ast
import gzip
import json
import os

import pandas as pd
from huggingface_hub import hf_hub_download

import comun as C


def es_escaneo(meta):
    texto = " ".join([meta.get("name") or "", meta.get("description") or ""]).lower()
    tags = meta.get("tags") or []
    if isinstance(tags, str):
        tags = ast.literal_eval(tags)
    texto += " " + " ".join(t.get("name", "") for t in tags).lower()
    return any(t in texto for t in C.TERMINOS_ESCANEO)


def fila(uid, meta):
    glb = (meta.get("archives") or {}).get("glb") or {}
    cats = meta.get("categories") or []
    return {
        "uid": uid,
        "nombre": meta.get("name"),
        "licencia": meta.get("license"),
        "autor": (meta.get("user") or {}).get("username"),
        "url": meta.get("viewerUrl"),
        "categoria": cats[0]["name"] if cats else "sin-categoria",
        "tris_glb": glb.get("faceCount") or meta.get("faceCount"),
        "vertices_glb": glb.get("vertexCount"),
        "glb_mb": (glb.get("size") or 0) / 2**20,
        "animaciones": meta.get("animationCount") or 0,
        "restringido_edad": bool(meta.get("isAgeRestricted")),
        "escaneo": es_escaneo(meta),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", type=int, default=10)
    args = ap.parse_args()
    os.makedirs(C.META_DIR, exist_ok=True)

    filas = []
    for i in range(args.shards):
        nombre = f"metadata/000-{i:03d}.json.gz"
        ruta = hf_hub_download(C.REPO, nombre, repo_type="dataset", local_dir=C.META_DIR)
        with gzip.open(ruta) as f:
            filas.extend(fila(uid, m) for uid, m in json.load(f).items())
        print(f"fragmento {i + 1}/{args.shards}: {len(filas)} objetos acumulados", flush=True)

    df = pd.DataFrame(filas)
    embudo = [("Objetos en los fragmentos", len(df))]
    df = df[df.licencia.isin(C.LICENCIAS_OK)]
    embudo.append(("F0 licencia CC0 / BY / BY-SA", len(df)))
    df = df[~df.restringido_edad]
    embudo.append(("Sin restricción de edad", len(df)))
    df = df[df.tris_glb.between(C.MIN_TRIS, C.MAX_TRIS)]
    embudo.append((f"F1 {C.MIN_TRIS}–{C.MAX_TRIS} triángulos", len(df)))
    df = df[~df.escaneo]
    embudo.append(("F3 sin indicios de escaneo", len(df)))
    df = df[(df.glb_mb > 0) & (df.glb_mb <= C.MAX_GLB_MB)]
    embudo.append((f"GLB ≤ {C.MAX_GLB_MB} MB", len(df)))

    df.to_parquet(C.CANDIDATOS, index=False)
    for paso, n in embudo:
        print(f"{paso:35s} {n:>8,}")
    print(f"\nLicencias: {df.licencia.value_counts().to_dict()}")
    print(f"Descarga estimada: {df.glb_mb.sum() / 1024:.1f} GB")
    print(f"Guardado en {C.CANDIDATOS}")


if __name__ == "__main__":
    main()
