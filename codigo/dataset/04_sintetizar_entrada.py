"""Paso 4: genera la entrada densa sintética (S2) de cada malla de artista aceptada.

Imita la salida de un modelo image-to-3D: campo de distancia en una rejilla regular, extracción
de isosuperficie con marching cubes y perturbaciones (ruido, suavizado y agujeros pequeños).

Se usa la distancia sin signo con un espesor de 1,5 vóxeles porque muchas mallas de artista
están abiertas (planos, telas, hojas) y el signo de su SDF no está definido; así se obtiene una
cáscara cerrada, igual que en los generadores, que también engrosan las partes delgadas.

Uso:
    python 04_sintetizar_entrada.py --res 256
Salida: datos/entrada_s2/<uid>.obj y datos/pares.parquet
"""
import argparse
import os

import numpy as np
import open3d as o3d
import pandas as pd
import trimesh
from skimage.measure import marching_cubes

import comun as C

from metricas_util import leer_obj_poligonal, triangular


def campo_distancia(V, T, res):
    escena = o3d.t.geometry.RaycastingScene()
    escena.add_triangles(o3d.core.Tensor(V.astype(np.float32)), o3d.core.Tensor(T.astype(np.uint32)))
    borde = 0.05
    eje = np.linspace(-0.5 - borde, 0.5 + borde, res, dtype=np.float32)
    g = np.stack(np.meshgrid(eje, eje, eje, indexing="ij"), -1).reshape(-1, 3)
    d = escena.compute_distance(o3d.core.Tensor(g)).numpy().reshape(res, res, res)
    return d, eje


def perturbar(m, rng, voxel):
    # ruido normal a la superficie (0,25 vóxel) + suavizado laplaciano corto
    m.vertices += m.vertex_normals * rng.normal(0, 0.25 * voxel, (len(m.vertices), 1))
    trimesh.smoothing.filter_laplacian(m, lamb=0.5, iterations=int(rng.integers(0, 4)))
    # agujeros pequeños con probabilidad 0,3
    if rng.random() < 0.3:
        centros = m.vertices[rng.choice(len(m.vertices), int(rng.integers(1, 4)), replace=False)]
        cent = m.triangles_center
        quitar = np.zeros(len(m.faces), bool)
        for c in centros:
            quitar |= np.linalg.norm(cent - c, axis=1) < rng.uniform(1.5, 4) * voxel
        m.update_faces(~quitar)
        m.remove_unreferenced_vertices()
    return m


def procesar(uid, res, semilla):
    rng = np.random.default_rng(semilla)
    V, caras = leer_obj_poligonal(os.path.join(C.ARTISTA_DIR, f"{uid}.obj"))
    d, eje = campo_distancia(V, triangular(caras), res)
    voxel = float(eje[1] - eje[0])
    verts, faces, _, _ = marching_cubes(d, level=1.5 * voxel, spacing=(voxel,) * 3)
    verts += eje[0]
    m = trimesh.Trimesh(verts, faces, process=True)
    m = perturbar(m, rng, voxel)
    trimesh.exchange.export.export_mesh(m, os.path.join(C.DENSA_DIR, f"{uid}.obj"))
    return {"uid": uid, "caras_densa": len(m.faces), "vertices_densa": len(m.vertices), "res": res}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", type=int, default=256)
    args = ap.parse_args()
    os.makedirs(C.DENSA_DIR, exist_ok=True)
    reg = pd.read_parquet(C.REGISTRO)
    ok = reg[reg.estado == "ok"].reset_index(drop=True)
    filas = []
    for i, uid in enumerate(ok.uid):
        try:
            filas.append(procesar(uid, args.res, semilla=i))
        except Exception as e:
            filas.append({"uid": uid, "error_s2": repr(e)[:200]})
        if (i + 1) % 25 == 0:
            print(f"  {i + 1}/{len(ok)}", flush=True)
    pares = ok.merge(pd.DataFrame(filas), on="uid")
    pares.to_parquet(C.PARES, index=False)
    v = pares.dropna(subset=["caras_densa"])
    print(f"Pares S2: {len(v)}/{len(ok)}  caras densa mediana={v.caras_densa.median():.0f} "
          f"(p10={v.caras_densa.quantile(.1):.0f}, p90={v.caras_densa.quantile(.9):.0f})")


if __name__ == "__main__":
    main()
