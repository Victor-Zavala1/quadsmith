"""Paso 5: F5 deduplicación geométrica, particiones 90/5/5 sin fuga y figura de muestra.

Descriptor de forma: histograma D2 (distancias entre pares de puntos de la superficie, 64 bins)
más las dimensiones ordenadas de la caja envolvente. Dos objetos son casi-duplicados si la
distancia L1 entre histogramas es menor que UMBRAL_D2 y sus cajas difieren menos de 2 %.
Los grupos de casi-duplicados se asignan completos a una sola partición.

Uso:
    python 05_particiones.py
Salida: datos/pares.parquet (columnas grupo y particion) y figuras/fig_dataset_muestra.png
"""
import os

import matplotlib
import numpy as np
import pandas as pd
import trimesh

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402

import comun as C  # noqa: E402
from metricas_util import leer_obj_poligonal, triangular  # noqa: E402

UMBRAL_D2 = 0.08
FIG = os.path.abspath(os.path.join(C.RAIZ, "..", "figuras", "fig_dataset_muestra.png"))


def descriptor(uid, rng):
    V, caras = leer_obj_poligonal(os.path.join(C.ARTISTA_DIR, f"{uid}.obj"))
    m = trimesh.Trimesh(V, triangular(caras), process=False)
    p, _ = trimesh.sample.sample_surface(m, 4000, seed=int(rng.integers(1 << 31)))
    i, j = rng.integers(0, len(p), (2, 20000))
    d = np.linalg.norm(p[i] - p[j], axis=1)
    h, _ = np.histogram(d, bins=64, range=(0, np.sqrt(3)))
    return h / h.sum(), np.sort(m.extents)


def agrupar(desc):
    n = len(desc)
    padre = list(range(n))

    def raiz(a):
        while padre[a] != a:
            padre[a] = padre[padre[a]]
            a = padre[a]
        return a

    H = np.stack([d[0] for d in desc])
    E = np.stack([d[1] for d in desc])
    for a in range(n):
        dist = np.abs(H[a + 1:] - H[a]).sum(1)
        caja = np.abs(E[a + 1:] - E[a]).max(1)
        for b in np.nonzero((dist < UMBRAL_D2) & (caja < 0.02))[0] + a + 1:
            padre[raiz(b)] = raiz(a)
    return [raiz(a) for a in range(n)]


def particionar(grupos, semilla=0):
    rng = np.random.default_rng(semilla)
    unicos = rng.permutation(sorted(set(grupos)))
    n = len(unicos)
    corte1, corte2 = int(round(0.90 * n)), int(round(0.95 * n))
    destino = {g: ("train" if k < corte1 else "val" if k < corte2 else "test") for k, g in enumerate(unicos)}
    return [destino[g] for g in grupos]


def dibujar(ax, V, caras, color, titulo, max_caras=None, aristas=True):
    if max_caras and len(caras) > max_caras:
        idx = np.random.default_rng(0).choice(len(caras), max_caras, replace=False)
        caras = [caras[i] for i in idx]
    polis = [V[c] for c in caras]
    if not aristas:  # sombreado lambertiano simple para que se vea la superficie
        n = np.array([np.cross(p[1] - p[0], p[2] - p[0]) for p in polis])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        luz = np.array([0.4, -0.6, 0.7]) / np.linalg.norm([0.4, -0.6, 0.7])
        color = plt.cm.Greys(0.25 + 0.5 * np.abs(n @ luz))
    pc = Poly3DCollection(polis, facecolor=color,
                          edgecolor="#222" if aristas else "none", linewidths=0.15)
    ax.add_collection3d(pc)
    ax.set_xlim(-0.5, 0.5); ax.set_ylim(-0.5, 0.5); ax.set_zlim(-0.5, 0.5)
    ax.view_init(elev=15, azim=35)
    ax.set_box_aspect((1, 1, 1))
    ax.axis("off")
    ax.set_title(titulo, fontsize=8)


def densa_para_figura(uid, caras=30000):
    """Simplifica la entrada densa solo para dibujarla (el archivo del dataset no cambia)."""
    import open3d as o3d
    m = o3d.io.read_triangle_mesh(os.path.join(C.DENSA_DIR, f"{uid}.obj"))
    m = m.simplify_quadric_decimation(caras)
    return np.asarray(m.vertices), np.asarray(m.triangles).tolist()


def figura(pares, n=4):
    pares = pares[~pares.posible_escena]
    filas = pares.sort_values("caras").iloc[np.linspace(0, len(pares) - 1, n).astype(int)]
    fig = plt.figure(figsize=(2.3 * n, 4.6), dpi=170)
    for k, (_, r) in enumerate(filas.iterrows()):
        Va, ca = leer_obj_poligonal(os.path.join(C.ARTISTA_DIR, f"{r.uid}.obj"))
        Vd, cd = densa_para_figura(r.uid)
        # glTF usa Y arriba; matplotlib, Z arriba
        Va, Vd = Va[:, [0, 2, 1]], Vd[:, [0, 2, 1]]
        dibujar(fig.add_subplot(2, n, k + 1, projection="3d"), Vd, cd, "#d9d9d9",
                f"Entrada S2: {int(r.caras_densa):,} caras".replace(",", " "), aristas=False)
        dibujar(fig.add_subplot(2, n, n + k + 1, projection="3d"), Va, ca, "#cfe3c9",
                f"Objetivo: {len(ca):,} caras, {r.prop_quads:.0%} quads".replace(",", " "))
    fig.tight_layout()
    fig.savefig(FIG)


def main():
    pares = pd.read_parquet(C.PARES).dropna(subset=["caras_densa"]).reset_index(drop=True)
    if "categoria" not in pares:
        pares = pares.merge(pd.read_parquet(C.CANDIDATOS)[["uid", "categoria"]], on="uid", how="left")
    # Las escenas (edificios, objeto sobre un plano) no son buenos objetivos de retopología; el
    # número de componentes no las separa de objetos con muchas piezas, así que se marcan para
    # revisión manual en lugar de descartarlas.
    pares["posible_escena"] = (pares.categoria == "architecture") | (pares.componentes > 200)
    rng = np.random.default_rng(0)
    desc = [descriptor(u, rng) for u in pares.uid]
    pares["grupo"] = agrupar(desc)
    pares["particion"] = particionar(pares.grupo.tolist())
    pares.to_parquet(C.PARES, index=False)
    n_grupos = pares.grupo.nunique()
    print(f"Pares: {len(pares)}  grupos únicos: {n_grupos}  casi-duplicados: {len(pares) - n_grupos}")
    print(pares.particion.value_counts().to_string())
    print(f"Marcados como posible escena (revisión manual): {int(pares.posible_escena.sum())}")
    fuga = pares.groupby("grupo").particion.nunique().max()
    print(f"Máx. particiones por grupo (debe ser 1): {fuga}")
    figura(pares)
    print(f"Figura: {FIG}")


if __name__ == "__main__":
    main()
