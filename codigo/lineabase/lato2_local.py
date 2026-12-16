"""Línea base LATO.2 (Long et al., 2026) en la GPU local, sobre los 49 objetos de prueba comunes a las demás líneas base.

Usa el ejecutor de ComfyUI-LATO2 (runners/lato2_runner.py) fuera de ComfyUI: corre LATO.2 en Windows sin compilar
extensiones y reconstruye una superficie manifold desde las aristas predichas. Se desactiva --solidify (quitar
cáscaras interiores) porque las entradas S2 salen de marching cubes y ya son una sola superficie.

Presupuesto: el número de vértices de la malla del artista, acotado al rango de LATO.2 (200–5 000).

Requisitos (una vez, en ..\\externos\\ComfyUI-LATO2):
    python install_lato2.py --models-dir "..\\externos\\lato2_modelos"

Uso:
    python lato2_local.py            # genera las 49 salidas y evalúa
    python lato2_local.py --solo_evaluar
"""
import argparse
import os
import subprocess
import sys
import time

import numpy as np
import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, ".."))
from metricas_malla import fidelidad, leer_obj_poligonal, normalizar, topologia  # noqa: E402

RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
EXT = os.path.abspath(os.path.join(RAIZ, "..", "externos"))
NODO = os.path.join(EXT, "ComfyUI-LATO2")
MODELOS = os.path.join(EXT, "lato2_modelos")
ENTRADAS = os.path.join(RAIZ, "datos", "lineabase", "entradas_49")
SALIDA = os.path.join(RAIZ, "datos", "lineabase", "lato2")


def escribir_obj(ruta, v, caras):
    with open(ruta, "w") as f:
        f.writelines(f"v {x:.6f} {y:.6f} {z:.6f}\n" for x, y, z in v)
        f.writelines("f " + " ".join(str(int(i) + 1) for i in c) + "\n" for c in caras)


def generar(uids, limite_s):
    py = os.path.join(NODO, "envs", "lato2", "Scripts" if os.name == "nt" else "bin", "python" + (".exe" if os.name == "nt" else ""))
    os.makedirs(os.path.join(SALIDA, "tmp"), exist_ok=True)
    filas = []
    for k, u in enumerate(uids, 1):
        destino = os.path.join(SALIDA, f"{u}.obj")
        va, _ = leer_obj_poligonal(os.path.join(ENTRADAS, "artista_quad", f"{u}.obj"))
        n_vert = int(np.clip(len(va), 200, 5000))
        fila = {"uid": u, "vert_objetivo": n_vert, "vert_artista": len(va)}
        if os.path.exists(destino):
            filas.append({**fila, "estado": "ok", "t_s": np.nan})
            continue
        d = np.load(os.path.join(ENTRADAS, "entrada_s2", f"{u}.npz"))
        entrada = os.path.join(SALIDA, "tmp", f"{u}.obj")
        escribir_obj(entrada, d["vertices"], d["caras"])
        t0 = time.time()
        try:
            r = subprocess.run([py, os.path.join(NODO, "runners", "lato2_runner.py"), "--repo", os.path.join(NODO, "vendor", "LATO.2"),
                                "--ckpt", MODELOS, "--dino_hub_dir", os.path.join(MODELOS, "dinov2"), "--input", entrada,
                                "--output", destino, "--vert_num", str(n_vert), "--seed", "42", "--no-solidify"],
                               capture_output=True, text=True, timeout=limite_s)
            fila["estado"] = "ok" if r.returncode == 0 and os.path.exists(destino) else f"error: {r.stderr[-300:]}"
        except subprocess.TimeoutExpired:
            fila["estado"] = "timeout"
        fila["t_s"] = time.time() - t0
        os.remove(entrada)
        filas.append(fila)
        print(f"{k}/{len(uids)} {u} {fila['estado'][:60]} {fila['t_s']:.0f} s", flush=True)
        pd.DataFrame(filas).to_parquet(os.path.join(RAIZ, "datos", "lineabase", "registro_lato2.parquet"), index=False)
    return pd.DataFrame(filas)


def evaluar(uids):
    filas = []
    for u in uids:
        ruta = os.path.join(SALIDA, f"{u}.obj")
        if not os.path.exists(ruta):
            continue
        va, ca = leer_obj_poligonal(os.path.join(ENTRADAS, "artista_quad", f"{u}.obj"))
        va = normalizar(va, va)
        v, c = leer_obj_poligonal(ruta)
        if len(c) == 0:
            filas.append({"metodo": "lato2", "uid": u, "caras": 0, "vacia": True})
            continue
        v = normalizar(v, v)
        filas.append({"metodo": "lato2", "uid": u, "vacia": False, **fidelidad(va, ca, v, c), **topologia(v, c)})
    df = pd.DataFrame(filas)
    df.to_parquet(os.path.join(RAIZ, "datos", "lineabase", "metricas_lato2.parquet"), index=False)
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--solo_evaluar", action="store_true")
    ap.add_argument("--limite_s", type=int, default=600)
    a = ap.parse_args()
    uids = open(os.path.join(RAIZ, "datos", "lineabase", "uids_49.txt")).read().split()
    if not a.solo_evaluar:
        reg = generar(uids, a.limite_s)
        print(reg.estado.value_counts().to_string(), f"\ntiempo mediano: {reg.t_s.median():.0f} s")
    df = evaluar(uids)
    cols = ["chamfer_l1", "hausdorff", "normal_consistency", "f_score@0.01", "caras", "proporcion_quads",
            "vertices_regulares_val4", "es_manifold"]
    print(f"\nLATO.2: {len(df)} salidas evaluadas (medianas; es_manifold = proporción de mallas)")
    print(df[~df.vacia][cols].median(numeric_only=True).round(4).to_string())
    print("es_manifold (media):", round(float(df[~df.vacia].es_manifold.mean()), 3))


if __name__ == "__main__":
    main()
