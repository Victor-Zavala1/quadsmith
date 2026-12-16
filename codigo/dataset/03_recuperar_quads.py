"""Paso 3: une los triángulos del GLB en cuadriláteros y aplica los filtros F2 (validez) y F4 (quads).

Objaverse guarda los modelos en GLB, que solo admite triángulos: cada quad del modelo original
llega partido en dos triángulos por su diagonal. Para reconstruirlo:

1. Se sueldan los vértices duplicados por costuras UV y normales.
2. Para cada arista interior compartida por dos triángulos se forma el cuadrilátero candidato
   y se mide su calidad: ángulo diedro entre los triángulos, convexidad y ángulos interiores.
3. Se emparejan los triángulos de forma voraz, de mayor a menor calidad (aproximación al
   emparejamiento máximo ponderado, que con 10^4–10^5 caras es demasiado costoso de forma exacta).
   Los exportadores suelen escribir los dos triángulos de un quad de forma consecutiva; esa
   señal se usa como bonificación y se reporta como diagnóstico.

Uso:
    python 03_recuperar_quads.py [--procesos 6]
Salida: datos/artista_quad/<uid>.obj y datos/registro_procesamiento.parquet
"""
import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import trimesh

import comun as C

MAX_DIEDRO = np.deg2rad(10.0)    # tolerancia de no planaridad del quad
ANG_MIN, ANG_MAX = np.deg2rad(40.0), np.deg2rad(140.0)
BONO_CONSECUTIVO = 0.25


def cargar(glb):
    escena = trimesh.load(glb, force="scene", process=False)
    mallas = []
    for nombre_nodo in escena.graph.nodes_geometry:
        tf, nombre_geo = escena.graph[nombre_nodo]
        g = escena.geometry[nombre_geo]
        if isinstance(g, trimesh.Trimesh) and len(g.faces):
            m = trimesh.Trimesh(g.vertices.copy(), g.faces.copy(), process=False)
            m.apply_transform(tf)
            mallas.append(m)
    if not mallas:
        return None
    m = trimesh.util.concatenate(mallas)
    # soldar vértices partidos por UV/normales sin reordenar caras
    m.merge_vertices(merge_tex=True, merge_norm=True)
    m.update_faces(m.nondegenerate_faces(height=1e-9))
    m.update_faces(m.unique_faces())
    m.remove_unreferenced_vertices()
    return m


def normalizar(m):
    lo, hi = m.bounds
    m.apply_translation(-(lo + hi) / 2)
    m.apply_scale(1.0 / max((hi - lo).max(), 1e-12))
    return m


def angulos_quad(p):
    """Ángulos interiores de un polígono de 4 vértices ordenados (radianes)."""
    out = []
    for k in range(4):
        a = p[(k - 1) % 4] - p[k]
        b = p[(k + 1) % 4] - p[k]
        cos = np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12)
        out.append(np.arccos(np.clip(cos, -1, 1)))
    return np.array(out)


def recuperar_quads(m):
    V, F = m.vertices, m.faces
    normales = m.face_normals
    adj = m.face_adjacency                 # pares de caras que comparten arista
    aristas = m.face_adjacency_edges       # arista compartida (u, v)
    no_comp = m.face_adjacency_unshared    # vértice opuesto en cada cara
    candidatos = []
    for (f1, f2), (u, v), (w1, w2) in zip(adj, aristas, no_comp):
        if np.arccos(np.clip(np.dot(normales[f1], normales[f2]), -1, 1)) > MAX_DIEDRO:
            continue
        quad = [w1, u, w2, v]              # la diagonal (u, v) queda entre esquinas opuestas
        ang = angulos_quad(V[quad])
        if ang.min() < ANG_MIN or ang.max() > ANG_MAX or abs(ang.sum() - 2 * np.pi) > 0.05:
            continue                        # no convexo o demasiado deformado
        calidad = 1 - np.abs(ang - np.pi / 2).max() / (np.pi / 2)
        consecutivo = abs(int(f1) - int(f2)) == 1
        candidatos.append((calidad + BONO_CONSECUTIVO * consecutivo, f1, f2, quad, consecutivo))
    candidatos.sort(key=lambda c: -c[0])

    usado = np.zeros(len(F), bool)
    quads, n_consec = [], 0
    for _, f1, f2, quad, consecutivo in candidatos:
        if usado[f1] or usado[f2]:
            continue
        usado[f1] = usado[f2] = True
        # orientar el quad igual que el primer triángulo
        a, b, c, d = quad
        n = np.cross(V[b] - V[a], V[d] - V[a])
        quads.append([a, b, c, d] if np.dot(n, normales[f1]) >= 0 else [a, d, c, b])
        n_consec += consecutivo
    tris = F[~usado].tolist()
    return quads, tris, n_consec


def validez(m):
    aristas = np.sort(m.edges, axis=1)
    _, usos = np.unique(aristas, axis=0, return_counts=True)
    return {
        "aristas_no_manifold": float((usos > 2).mean()),
        "aristas_frontera": float((usos == 1).mean()),
        "componentes": int(len(trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(m.faces))))),
    }


def escribir_obj(ruta, V, caras):
    with open(ruta, "w") as f:
        f.writelines(f"v {x:.6f} {y:.6f} {z:.6f}\n" for x, y, z in V)
        f.writelines("f " + " ".join(str(i + 1) for i in c) + "\n" for c in caras)


def procesar(fila):
    uid, glb = fila["uid"], fila["glb"]
    r = {"uid": uid}
    try:
        m = cargar(glb)
        if m is None:
            return {**r, "estado": "sin_geometria"}
        m = normalizar(m)
        r.update(tris=len(m.faces), vertices=len(m.vertices), **validez(m))
        if r["aristas_no_manifold"] > 0.01:
            return {**r, "estado": "F2_no_manifold"}
        quads, tris, n_consec = recuperar_quads(m)
        caras = quads + tris
        r.update(caras=len(caras), quads=len(quads), prop_quads=len(quads) / max(len(caras), 1),
                 quads_consecutivos=n_consec / max(len(quads), 1))
        if r["prop_quads"] < C.MIN_QUADS:
            return {**r, "estado": "F4_pocos_quads"}
        if not (200 <= len(caras) <= 25_000):
            return {**r, "estado": "F1_caras_fuera_de_rango"}
        escribir_obj(os.path.join(C.ARTISTA_DIR, f"{uid}.obj"), m.vertices, caras)
        return {**r, "estado": "ok"}
    except Exception as e:  # un GLB corrupto no debe detener el lote
        return {**r, "estado": "error", "error": repr(e)[:200]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--procesos", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    args = ap.parse_args()
    os.makedirs(C.ARTISTA_DIR, exist_ok=True)
    df = pd.read_parquet(os.path.join(C.RAIZ, "descargados.parquet"))
    filas = df[["uid", "glb"]].to_dict("records")
    with ProcessPoolExecutor(args.procesos) as ex:
        res = list(ex.map(procesar, filas, chunksize=4))
    reg = df.merge(pd.DataFrame(res), on="uid")
    reg.to_parquet(C.REGISTRO, index=False)
    print(reg.estado.value_counts().to_string())
    ok = reg[reg.estado == "ok"]
    if len(ok):
        print(f"\nAceptados: {len(ok)}/{len(reg)}  caras mediana={ok.caras.median():.0f}  "
              f"prop_quads mediana={ok.prop_quads.median():.3f}  "
              f"quads de triángulos consecutivos={ok.quads_consecutivos.median():.3f}")
    todos = reg[reg.prop_quads.notna()]
    print(f"Distribución de prop_quads (todos los procesados): "
          f"{np.percentile(todos.prop_quads, [10, 25, 50, 75, 90]).round(3).tolist()}")


if __name__ == "__main__":
    sys.exit(main())
