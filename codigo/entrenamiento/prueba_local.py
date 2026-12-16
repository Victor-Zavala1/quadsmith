"""Prueba local del entrenamiento con las 89 mallas del piloto (no reemplaza el piloto en Modal).

Tokeniza las mallas de artista a 9 bits, muestrea nubes de las entradas S2 locales y entrena unos
minutos para comprobar que el código corre, que los pesos de BPT se cargan y que la pérdida baja.

Uso:
    python prueba_local.py --bpt <repo de BPT> --ckpt <bpt-8-16-500m.pt> --profundidad 24 --ventana 2048
"""
import argparse
import glob
import json
import os
import sys

import numpy as np
import torch
import trimesh

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, ".."))
sys.path.insert(0, os.path.join(AQUI, "..", "tokenizacion"))
import bpt_q  # noqa: E402
from bucle import entrenar  # noqa: E402
from datos import ESCALA, Ventanas  # noqa: E402
from metricas_malla import leer_obj_poligonal  # noqa: E402
from modelo import QuadSmith, leer_checkpoint_bpt  # noqa: E402

DATOS = os.path.join(AQUI, "..", "..", "datos")


def cargar(rng):
    seqs, nubes = [], []
    for ruta in sorted(glob.glob(os.path.join(DATOS, "artista_quad", "*.obj"))):
        v, caras = leer_obj_poligonal(ruta)
        q, prep, _ = bpt_q.preparar(v * ESCALA, caras)
        seqs.append(bpt_q.serializar(q, prep))
        densa = trimesh.load(os.path.join(DATOS, "entrada_s2", os.path.basename(ruta)), process=False, force="mesh")
        pts, idx = trimesh.sample.sample_surface(densa, 16384, seed=int(rng.integers(1 << 31)))
        nubes.append(np.concatenate([pts, densa.face_normals[idx]], 1).astype(np.float16))
    return seqs, nubes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bpt", required=True)
    ap.add_argument("--ckpt")
    ap.add_argument("--profundidad", type=int, default=24)
    ap.add_argument("--ventana", type=int, default=2048)
    ap.add_argument("--presupuesto", type=int, default=2048)
    ap.add_argument("--minutos", type=float, default=5)
    a = ap.parse_args()
    bpt_q.configurar(9, 32)
    rng = np.random.default_rng(0)
    seqs, nubes = cargar(rng)
    kw = dict(eos=bpt_q.EOS, base_especial=bpt_q.BASE_ESPECIAL, fin_especial=bpt_q.BASE_OPUESTO, ventana=a.ventana)
    train = Ventanas(seqs[:80], nubes[:80], ruido=0.002, **kw)
    val = Ventanas(seqs[80:], nubes[80:], **kw)
    modelo = QuadSmith(bpt_q.N_BLOQ, bpt_q.N_DESPL, a.bpt, profundidad=a.profundidad)
    if a.ckpt:
        n, omitidas = modelo.cargar_bpt(leer_checkpoint_bpt(a.ckpt))
        print(f"BPT: {n} tensores copiados; omitidos: {omitidas}")
    modelo = modelo.cuda()
    cfg = dict(lr=1e-4, lr_nuevos=1e-3, weight_decay=0.01, epocas=100, tokens_por_paso=a.presupuesto * 2,
               presupuesto_lote=a.presupuesto, calentamiento=20, recorte=1.0, cada_registro=5, cada_val=40,
               val_lotes=8, limite_min=a.minutos)
    entrenar(modelo, train, val, cfg, "cuda", lambda r: print(json.dumps(r), flush=True))


if __name__ == "__main__":
    main()
