"""Métricas de fidelidad geométrica y calidad topológica para evaluar retopología.

Uso:
    python metricas_malla.py referencia.obj candidata.obj [--muestras 100000] [--tau 0.01]

Lee las caras poligonales tal como están en el archivo OBJ (sin triangular),
porque la proporción de quads y la valencia se pierden al triangular.
Las mallas se normalizan al cubo unitario [-0.5, 0.5]^3 usando la caja
envolvente de la referencia antes de medir distancias.
"""
import argparse
import json
from collections import Counter, defaultdict

import numpy as np
import trimesh
from scipy.spatial import cKDTree


def leer_obj_poligonal(ruta):
    """Devuelve (vértices Nx3, lista de caras con índices 0-based) sin triangular."""
    vertices, caras = [], []
    with open(ruta, encoding="utf-8", errors="ignore") as f:
        for linea in f:
            if linea.startswith("v "):
                vertices.append([float(x) for x in linea.split()[1:4]])
            elif linea.startswith("f "):
                idx = [int(tok.split("/")[0]) for tok in linea.split()[1:]]
                n = len(vertices)
                caras.append([i - 1 if i > 0 else n + i for i in idx])
    return np.asarray(vertices, dtype=np.float64), caras


def triangular(caras):
    """Triangulación en abanico, solo para muestreo de superficie y normales."""
    tris = []
    for c in caras:
        for k in range(1, len(c) - 1):
            tris.append([c[0], c[k], c[k + 1]])
    return np.asarray(tris, dtype=np.int64)


def normalizar(v, ref):
    centro = (ref.max(0) + ref.min(0)) / 2
    escala = (ref.max(0) - ref.min(0)).max()
    return (v - centro) / escala


def muestrear(v, caras, n, semilla=0):
    malla = trimesh.Trimesh(v, triangular(caras), process=False)
    puntos, idx = trimesh.sample.sample_surface(malla, n, seed=semilla)
    return puntos, malla.face_normals[idx]


def fidelidad(v_ref, f_ref, v_can, f_can, n=100_000, tau=0.01):
    p_ref, n_ref = muestrear(v_ref, f_ref, n, 0)
    p_can, n_can = muestrear(v_can, f_can, n, 1)
    d_rc, i_rc = cKDTree(p_can).query(p_ref)
    d_cr, i_cr = cKDTree(p_ref).query(p_can)
    precision = float((d_cr < tau).mean())
    recall = float((d_rc < tau).mean())
    # Consistencia de normales sin orientación (las salidas generativas pueden invertir caras).
    nc = 0.5 * (np.abs((n_ref * n_can[i_rc]).sum(1)).mean() + np.abs((n_can * n_ref[i_cr]).sum(1)).mean())
    return {
        "chamfer_l1": float(0.5 * (d_rc.mean() + d_cr.mean())),
        "chamfer_l2": float(0.5 * ((d_rc ** 2).mean() + (d_cr ** 2).mean())),
        "hausdorff": float(max(d_rc.max(), d_cr.max())),
        "normal_consistency": float(nc),
        f"f_score@{tau}": 0.0 if precision + recall == 0 else 2 * precision * recall / (precision + recall),
    }


def jacobiano_escalado_quad(v, c):
    """Mínimo del jacobiano escalado en las 4 esquinas de un quad (1 = cuadrado perfecto)."""
    p = v[c]
    normal = np.cross(p[2] - p[0], p[3] - p[1])
    normal /= np.linalg.norm(normal) + 1e-12
    valores = []
    for k in range(4):
        a = p[(k + 1) % 4] - p[k]
        b = p[(k - 1) % 4] - p[k]
        den = np.linalg.norm(a) * np.linalg.norm(b) + 1e-12
        valores.append(np.dot(np.cross(a, b), normal) / den)
    return float(min(valores))


def topologia(v, caras):
    tamanos = Counter(len(c) for c in caras)
    aristas = defaultdict(int)
    for c in caras:
        for k in range(len(c)):
            a, b = c[k], c[(k + 1) % len(c)]
            aristas[(min(a, b), max(a, b))] += 1
    usos = np.fromiter(aristas.values(), dtype=np.int64)
    valencia = Counter()
    for a, b in aristas:
        valencia[a] += 1
        valencia[b] += 1
    frontera = {x for (a, b), u in aristas.items() if u == 1 for x in (a, b)}
    interiores = [vid for vid in valencia if vid not in frontera]
    regulares = sum(1 for vid in interiores if valencia[vid] == 4)
    quads = [c for c in caras if len(c) == 4]
    sj = np.array([jacobiano_escalado_quad(v, c) for c in quads]) if quads else np.array([np.nan])
    euler = len(valencia) - len(aristas) + len(caras)
    return {
        "vertices": int(len(valencia)),
        "caras": int(len(caras)),
        "proporcion_quads": tamanos[4] / max(len(caras), 1),
        "proporcion_triangulos": tamanos[3] / max(len(caras), 1),
        "proporcion_ngons": sum(n for k, n in tamanos.items() if k > 4) / max(len(caras), 1),
        "vertices_regulares_val4": regulares / max(len(interiores), 1),
        "singularidades": int(len(interiores) - regulares),
        "jacobiano_escalado_medio": float(np.nanmean(sj)),
        "jacobiano_escalado_min": float(np.nanmin(sj)),
        "aristas_frontera_ratio": float((usos == 1).mean()),
        "aristas_no_manifold_ratio": float((usos > 2).mean()),
        "es_manifold": bool((usos <= 2).all()),
        "es_cerrada": bool((usos == 2).all()),
        "caracteristica_euler": int(euler),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("referencia")
    ap.add_argument("candidata")
    ap.add_argument("--muestras", type=int, default=100_000)
    ap.add_argument("--tau", type=float, default=0.01)
    args = ap.parse_args()
    v_ref, f_ref = leer_obj_poligonal(args.referencia)
    v_can, f_can = leer_obj_poligonal(args.candidata)
    v_can_n, v_ref_n = normalizar(v_can, v_ref), normalizar(v_ref, v_ref)
    resultado = {
        "fidelidad": fidelidad(v_ref_n, f_ref, v_can_n, f_can, args.muestras, args.tau),
        "topologia_candidata": topologia(v_can_n, f_can),
        "reduccion_caras": 1 - len(f_can) / max(len(f_ref), 1),
    }
    print(json.dumps(resultado, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
