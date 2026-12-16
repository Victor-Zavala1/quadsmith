"""Paso 2: descarga los GLB de una muestra estratificada por categoría de candidatos.json.

Uso:
    python 02_descargar.py --n 300 --hilos 8
    python 02_descargar.py --n 0            # todos los candidatos

Los GLB quedan en datos/glbs/<fragmento>/<uid>.glb (misma ruta que en el repositorio);
las descargas ya presentes se omiten, así que el script se puede relanzar.
"""
import argparse
import gzip
import json
import os
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd
from huggingface_hub import hf_hub_download

import comun as C


def muestra_estratificada(df, n, semilla=0):
    if n <= 0 or n >= len(df):
        return df
    m = df.groupby("categoria").sample(frac=n / len(df), random_state=semilla)
    faltan = n - len(m)
    if faltan > 0:  # el redondeo por categoría puede quedarse corto
        m = pd.concat([m, df.drop(m.index).sample(faltan, random_state=semilla)])
    return m.sample(min(n, len(m)), random_state=semilla)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--hilos", type=int, default=8)
    ap.add_argument("--semilla", type=int, default=0)
    args = ap.parse_args()

    df = pd.read_parquet(C.CANDIDATOS)
    rutas_json = hf_hub_download(C.REPO, "object-paths.json.gz", repo_type="dataset", local_dir=C.RAIZ)
    with gzip.open(rutas_json) as f:
        rutas = json.load(f)
    sel = muestra_estratificada(df, args.n, args.semilla)
    sel = sel[sel.uid.isin(rutas)]
    print(f"Descargando {len(sel)} objetos ({sel.glb_mb.sum() / 1024:.2f} GB estimados)", flush=True)

    def bajar(uid):
        destino = os.path.join(C.RAIZ, rutas[uid])
        if not os.path.exists(destino):
            hf_hub_download(C.REPO, rutas[uid], repo_type="dataset", local_dir=C.RAIZ)
        return uid

    fallos = []
    with ThreadPoolExecutor(args.hilos) as ex:
        futuros = {ex.submit(bajar, u): u for u in sel.uid}
        for k, fut in enumerate(as_completed(futuros), 1):
            try:
                fut.result()
            except Exception as e:  # se registra y se sigue con el resto
                fallos.append((futuros[fut], repr(e)[:120]))
            if k % 50 == 0:
                print(f"  {k}/{len(sel)}", flush=True)

    sel = sel.assign(glb=[os.path.join(C.RAIZ, rutas[u]) for u in sel.uid])
    sel = sel[sel.glb.map(os.path.exists)]
    sel.to_parquet(os.path.join(C.RAIZ, "descargados.parquet"), index=False)
    print(f"Descargados: {len(sel)}  Fallos: {len(fallos)}")
    for u, e in fallos[:10]:
        print("  ", u, e)


if __name__ == "__main__":
    main()
