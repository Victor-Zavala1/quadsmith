"""Prueba de humo de metricas_malla.py con mallas sintéticas (no es un resultado experimental).

Referencia: icosfera triangular densa (20 480 caras), análoga a la salida densa de un modelo image-to-3D.
Candidata: esfera de cubo proyectado con caras quad (6 x n x n), análoga a una retopología ideal.
"""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
import trimesh


def esfera_quad(n):
    vertices, indice, caras = [], {}, []

    def vid(p):
        clave = tuple(np.round(p, 9))
        if clave not in indice:
            indice[clave] = len(vertices)
            vertices.append(p / np.linalg.norm(p))
        return indice[clave]

    t = np.linspace(-1, 1, n + 1)
    for eje in range(3):
        for signo in (-1, 1):
            for i in range(n):
                for j in range(n):
                    esquinas = []
                    for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                        p = np.zeros(3)
                        p[eje] = signo
                        p[(eje + 1) % 3], p[(eje + 2) % 3] = t[a], t[b]
                        esquinas.append(vid(p))
                    caras.append(esquinas if signo > 0 else esquinas[::-1])
    return np.array(vertices), caras


def escribir_obj(ruta, v, caras):
    with open(ruta, "w") as f:
        for p in v:
            f.write(f"v {p[0]:.6f} {p[1]:.6f} {p[2]:.6f}\n")
        for c in caras:
            f.write("f " + " ".join(str(i + 1) for i in c) + "\n")


if __name__ == "__main__":
    tmp = tempfile.mkdtemp()
    ico = trimesh.creation.icosphere(subdivisions=5)
    escribir_obj(os.path.join(tmp, "ref.obj"), ico.vertices, ico.faces.tolist())
    v, f = esfera_quad(12)
    escribir_obj(os.path.join(tmp, "cand.obj"), v, f)
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "metricas_malla.py")
    out = subprocess.run([sys.executable, script, os.path.join(tmp, "ref.obj"), os.path.join(tmp, "cand.obj"),
                          "--muestras", "50000"], capture_output=True, text=True, check=True).stdout
    r = json.loads(out)
    print(out)
    assert r["topologia_candidata"]["proporcion_quads"] == 1.0
    assert r["topologia_candidata"]["es_cerrada"]
    assert r["topologia_candidata"]["caracteristica_euler"] == 2
    assert r["topologia_candidata"]["singularidades"] == 8
    assert r["fidelidad"]["chamfer_l1"] < 0.01
    print("OK: prueba de humo superada")
