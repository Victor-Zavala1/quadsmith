"""Pasos 1 y 2 en Modal: tokens BPT-Q del dataset y líneas base sin entrenamiento.

No entrena ningún modelo. Usa el volumen `openretopo-data` creado por quadsmith_datos.py.

Etapas (desde codigo/modal):
    python -m modal run quadsmith_lineabase.py --etapa tokens                 # CPU, todo el dataset
    python -m modal run quadsmith_lineabase.py --etapa clasicos               # CPU, QEM e Instant Meshes
    python -m modal run quadsmith_lineabase.py --etapa bpt --n 50             # GPU L40S
    python -m modal run quadsmith_lineabase.py --etapa mav2 --n 50            # GPU L40S
    python -m modal run quadsmith_lineabase.py --etapa evaluar                # CPU, métricas

Estructura nueva en el volumen:
    /vol/tokens/bptq9/<particion>.npz          tokens int32 concatenados, desplazamientos y uids
    /vol/tokens/bptq9/estadisticas.parquet     longitud, pérdida por cuantización e ida y vuelta
    (/vol/tokens/bptq7 conserva la primera tokenización a 7 bits, int16, ya no usada para entrenar)
    /vol/lineabase/<metodo>/<uid>.obj          salida de cada línea base
    /vol/lineabase/registro_<metodo>.parquet   tiempos y estado por objeto
    /vol/lineabase/metricas.parquet            fidelidad y topología frente a la malla del artista
"""
import os
import sys
import time

import modal

AQUI = os.path.dirname(os.path.abspath(__file__))
CODIGO = os.path.join(AQUI, "..")

VOLUMEN = modal.Volume.from_name("openretopo-data")
RAIZ_VOL = "/vol"
DATOS = f"{RAIZ_VOL}/datos"
BITS, DESPL = 9, 32  # BPT-Q a 9 bits: bloques 16^3 x desplazamientos 32^3 (Lab 7)
TOKENS = f"{RAIZ_VOL}/tokens/bptq{BITS}"
LB = f"{RAIZ_VOL}/lineabase"
ESCALA_BPT = 1.9  # el dataset está en [-0.5, 0.5]; BPT y BPT-Q trabajan en [-0.95, 0.95]

# commits revisados de los repositorios oficiales
BPT_REPO, BPT_COMMIT = "https://github.com/Tencent-Hunyuan/bpt", "4e6510e7ebaac6d21f558252ad7eb573aed0234a"
MAV2_REPO, MAV2_COMMIT = "https://github.com/buaacyw/MeshAnythingV2", "461d3b6ed750ab3443281b2e4a0e30e8ee98097e"
FLASH_WHL = ("https://github.com/Dao-AILab/flash-attention/releases/download/v2.5.8/"
             "flash_attn-2.5.8+cu122torch2.1cxx11abiFALSE-cp311-cp311-linux_x86_64.whl")

img_cpu = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("libgl1", "libgomp1", "libegl1", "libglib2.0-0", "libx11-6", "libusb-1.0-0")
    .pip_install("numpy==2.4.6", "scipy==1.17.1", "pandas==3.0.6", "pyarrow==24.0.0", "trimesh==5.1.0",
                 "open3d==0.20.0", "PyNanoInstantMeshes==0.0.3")
    .add_local_file(os.path.join(CODIGO, "tokenizacion", "bpt_q.py"), "/root/bpt_q.py")
    .add_local_file(os.path.join(CODIGO, "metricas_malla.py"), "/root/metricas_malla.py")
)

# BPT y MeshAnythingV2 comparten torch 2.1.2 y numpy 1.26 (versiones de sus requirements)
img_gpu = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("git", "libgl1", "libglib2.0-0", "libgomp1")
    .pip_install("torch==2.1.2", index_url="https://download.pytorch.org/whl/cu121")
    .pip_install("numpy==1.26.4", "scipy==1.13.1", "pandas==2.2.3", "pyarrow==17.0.0", "trimesh==4.2.3",
                 "scikit-image==0.24.0", "networkx", "six", "pyyaml", "tqdm", "omegaconf==2.3.0",
                 "einops==0.7.0", "einx==0.1.3", "beartype", "x-transformers==1.26.6",
                 "pytorch-custom-utils==0.0.21", "transformers==4.39.3", "optimum==1.18.0",
                 "accelerate==0.28.0", "safetensors", "huggingface_hub")
    .pip_install(FLASH_WHL)
    .pip_install("opencv-python-headless==4.9.0.80")  # lo importa miche de MeshAnythingV2
    .run_commands(f"git clone {BPT_REPO} /opt/bpt && git -C /opt/bpt checkout {BPT_COMMIT}",
                  f"git clone {MAV2_REPO} /opt/mav2 && git -C /opt/mav2 checkout {MAV2_COMMIT}")
    .env({"HF_HUB_DISABLE_PROGRESS_BARS": "1", "TQDM_DISABLE": "1"})
    .add_local_file(os.path.join(CODIGO, "tokenizacion", "bpt_q.py"), "/root/bpt_q.py")
)

# QuadriFlow (MIT) y QuadWild con el solver Bi-MDF (GPL-3.0, sin Gurobi), compilados desde sus repositorios oficiales
QF_REPO, QW_REPO = "https://github.com/hjwdzh/QuadriFlow", "https://github.com/cgg-bern/quadwild-bimdf"
img_quad = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("libgl1", "libgomp1", "git", "build-essential", "cmake", "libboost-all-dev", "libeigen3-dev")
    .pip_install("numpy==2.4.6", "scipy==1.17.1", "pandas==3.0.6", "pyarrow==24.0.0", "trimesh==5.1.0",
                 "fast-simplification==0.1.11")
    .run_commands(f"git clone {QF_REPO} /opt/quadriflow && cd /opt/quadriflow && mkdir build && cd build && "
                  "cmake .. -DCMAKE_BUILD_TYPE=release && make -j8",
                  f"git clone --recursive {QW_REPO} /opt/quadwild && cd /opt/quadwild && "
                  "cmake . -B build -DCMAKE_BUILD_TYPE=Release -DSATSUMA_ENABLE_BLOSSOM5=0 -DQUADRETOPOLOGY_WITH_GUROBI=0 && "
                  "cmake --build build -j8",
                  "ls /opt/quadriflow/build /opt/quadwild/build/Build/bin")
    .add_local_file(os.path.join(CODIGO, "metricas_malla.py"), "/root/metricas_malla.py")
)

app = modal.App("quadsmith-lineabase")
VOL = {RAIZ_VOL: VOLUMEN}


# ---------------------------------------------------------------- paso 1: tokens BPT-Q

@app.function(image=img_cpu, cpu=1, memory=2048, timeout=3600, max_containers=16, volumes=VOL)
def tokenizar_lote(lote: int, uids: list):
    import numpy as np
    sys.path.insert(0, "/root")
    import bpt_q
    from metricas_malla import leer_obj_poligonal

    bpt_q.configurar(BITS, DESPL)
    os.makedirs(f"{TOKENS}/lotes", exist_ok=True)
    stats, seqs = [], []
    for uid in uids:
        t0 = time.time()
        v, caras = leer_obj_poligonal(f"{DATOS}/artista_quad/{uid}.obj")
        v = v * ESCALA_BPT
        q, prep, degeneradas = bpt_q.preparar(v, caras)
        tok = bpt_q.serializar(q, prep)
        q2, c2, _ = bpt_q.deserializar(np.append(tok, bpt_q.EOS))
        clave = lambda qq, cc: sorted(tuple(sorted(tuple(qq[i]) for i in c)) for c in cc)  # noqa: E731
        stats.append({
            "uid": uid, "caras": len(caras), "caras_q": len(prep), "quads_q": sum(len(c) == 4 for c in prep),
            "tokens": len(tok), "ida_vuelta_exacta": clave(q, prep) == clave(q2, c2),
            **{f"perdida_{b}b": bpt_q.perdida_cuantizacion(v, caras, b) for b in (7, 8, 9, 10)},
            "t_s": time.time() - t0,
        })
        seqs.append(tok.astype(np.int32))  # el vocabulario de 9 bits (73 729) no cabe en int16
    np.savez_compressed(f"{TOKENS}/lotes/{lote:05d}.npz", uids=np.array(uids),
                        tokens=np.concatenate(seqs), longitudes=np.array([len(s) for s in seqs]))
    import pandas as pd
    pd.DataFrame(stats).to_parquet(f"{TOKENS}/lotes/{lote:05d}.parquet", index=False)
    VOLUMEN.commit()
    return len(uids)


@app.function(image=img_cpu, cpu=2, memory=8192, timeout=1800, volumes=VOL)
def consolidar_tokens():
    import glob

    import numpy as np
    import pandas as pd

    VOLUMEN.reload()
    pares = pd.read_parquet(f"{DATOS}/pares.parquet")[["uid", "particion", "posible_escena"]]
    est = pd.concat([pd.read_parquet(p) for p in sorted(glob.glob(f"{TOKENS}/lotes/*.parquet"))]).merge(pares, on="uid")
    seq = {}
    for p in sorted(glob.glob(f"{TOKENS}/lotes/*.npz")):
        z = np.load(p)
        for u, s in zip(z["uids"], np.split(z["tokens"], np.cumsum(z["longitudes"])[:-1])):
            seq[str(u)] = s
    for part, df in est.groupby("particion"):
        uids = df.uid.tolist()
        np.savez(f"{TOKENS}/{part}.npz", uids=np.array(uids), tokens=np.concatenate([seq[u] for u in uids]),
                 desplazamientos=np.concatenate([[0], np.cumsum([len(seq[u]) for u in uids])]))
    est.to_parquet(f"{TOKENS}/estadisticas.parquet", index=False)
    VOLUMEN.commit()
    s = est[~est.posible_escena]
    return {
        "mallas": len(est), "sin_escenas": len(s), "ida_vuelta_exacta": float(est.ida_vuelta_exacta.mean()),
        "tokens_mediana": float(s.tokens.median()), "tokens_p90": float(s.tokens.quantile(0.9)),
        "tokens_por_epoca_M": float(s[s.particion == "train"].tokens.sum() / 1e6),
        "mayor_8192": float((s.tokens > 8192).mean()), "mayor_10000": float((s.tokens > 10000).mean()),
        **{f"perdida_{b}b_mediana": float(s[f"perdida_{b}b"].median()) for b in (7, 8, 9, 10)},
        **{f"aptas_{b}b_(<=5%)": int((s[f"perdida_{b}b"] <= 0.05).sum()) for b in (7, 8, 9, 10)},
    }


# ---------------------------------------------------------------- paso 2: líneas base

@app.function(image=img_cpu, cpu=1, memory=1024, volumes=VOL)
def seleccionar(n: int, semilla: int = 0):
    """Objetos de prueba sin posibles escenas; `n` > 0 toma una submuestra fija para las GPU."""
    import pandas as pd
    p = pd.read_parquet(f"{DATOS}/pares.parquet")
    p = p[(p.particion == "test") & ~p.posible_escena].sort_values("uid")
    if n:
        p = p.sample(n=min(n, len(p)), random_state=semilla).sort_values("uid")
    return p.uid.tolist()


def _escribir_obj(ruta, v, caras):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w") as f:
        f.writelines(f"v {x:.6f} {y:.6f} {z:.6f}\n" for x, y, z in v)
        f.writelines("f " + " ".join(str(int(i) + 1) for i in c) + "\n" for c in caras)


def _instant_meshes(V, F, n_vertices):
    import numpy as np
    import pynanoinstantmeshes as nim
    vq, fq = nim.remesh(V.astype(np.float32), F.astype(np.uint32), n_vertices, rosy=4, posy=4)
    return np.asarray(vq), np.asarray(fq)


@app.function(image=img_cpu, cpu=2, memory=8192, timeout=900, max_containers=16, volumes=VOL)
def clasicos(uid: str, limite_s: int = 180):
    """QEM (presupuesto = triángulos del artista) e Instant Meshes (presupuesto = caras del artista).

    Instant Meshes se ejecuta en un proceso aparte con límite de tiempo: en algunas entradas no
    termina y, como no libera el GIL, bloquearía el contenedor. Se omiten salidas ya existentes.
    """
    import multiprocessing as mp

    import numpy as np
    import open3d as o3d
    sys.path.insert(0, "/root")
    from metricas_malla import leer_obj_poligonal, triangular

    d = np.load(f"{DATOS}/entrada_s2/{uid}.npz")
    V, F = d["vertices"].astype(np.float64), d["caras"].astype(np.int64)
    va, ca = leer_obj_poligonal(f"{DATOS}/artista_quad/{uid}.obj")
    filas = []

    t0 = time.time()
    if not os.path.exists(f"{LB}/qem/{uid}.obj"):
        m = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(V), o3d.utility.Vector3iVector(F))
        s = m.simplify_quadric_decimation(target_number_of_triangles=len(triangular(ca)))
        _escribir_obj(f"{LB}/qem/{uid}.obj", np.asarray(s.vertices), np.asarray(s.triangles))
    filas.append({"metodo": "qem", "uid": uid, "t_s": time.time() - t0, "estado": "ok"})

    t0 = time.time()
    if os.path.exists(f"{LB}/instant_meshes/{uid}.obj"):
        filas.append({"metodo": "instant_meshes", "uid": uid, "t_s": np.nan, "estado": "ok"})
        VOLUMEN.commit()
        return filas
    pool = mp.get_context("fork").Pool(1)
    try:
        # Instant Meshes subdivide al final cada cara en quads (~4 caras por vértice objetivo)
        vq, fq = pool.apply_async(_instant_meshes, (V, F, max(len(ca) // 4, 8))).get(timeout=limite_s)
        caras = []
        for c in np.asarray(fq).tolist():  # los triángulos llegan como quads con un vértice repetido
            c = [x for k, x in enumerate(c) if x != c[k - 1]]
            if len(c) >= 3:
                caras.append(c)
        _escribir_obj(f"{LB}/instant_meshes/{uid}.obj", np.asarray(vq), caras)
        filas.append({"metodo": "instant_meshes", "uid": uid, "t_s": time.time() - t0, "estado": "ok"})
    except Exception as e:
        filas.append({"metodo": "instant_meshes", "uid": uid, "t_s": time.time() - t0, "estado": repr(e)[:200]})
    finally:
        pool.terminate()
    VOLUMEN.commit()
    return filas


def _quadwild(entrada, carpeta, escala, limite_s):
    """QuadWild-BiMDF en dos pasos (README del repositorio); `escala` es scaleFact de ambas configuraciones."""
    import glob
    import subprocess
    os.makedirs(carpeta, exist_ok=True)
    prep, main = f"{carpeta}/prep.txt", f"{carpeta}/main.txt"
    for origen, copia in (("prep_config/basic_setup.txt", prep), ("main_config/flow_noalign_lemon.txt", main)):
        with open(f"/opt/quadwild/config/{origen}") as f:
            lineas = [f"scaleFact {escala}\n" if l.startswith("scaleFact") else l for l in f]
        open(copia, "w").writelines(lineas)
    base = f"{carpeta}/malla.obj"
    # el lector de QuadWild rechaza algunas entradas S2 ("Wrong mesh filename"): se limpian antes con trimesh
    import trimesh
    m = trimesh.load(entrada, process=True, force="mesh")
    m.update_faces(m.nondegenerate_faces())
    m.update_faces(m.unique_faces())
    m.remove_unreferenced_vertices()
    # su preparación (remallado y detección de rasgos) no termina en 10 min con ~500 000 caras: se reduce antes
    # a 50 000 triángulos con QEM, como se suele hacer al usar QRemeshify
    if len(m.faces) > 50_000:
        m = m.simplify_quadric_decimation(face_count=50_000)
    _escribir_obj(base, m.vertices, m.faces)
    t0 = time.time()
    r = subprocess.run(["/opt/quadwild/build/Build/bin/quadwild", base, "2", prep], cwd="/opt/quadwild", check=True,
                       capture_output=True, text=True, timeout=limite_s)
    if not os.path.exists(f"{carpeta}/malla_rem_p0.obj"):
        raise RuntimeError("quadwild sin _rem_p0: " + " | ".join((r.stdout + r.stderr).splitlines()[-8:]))
    resto = max(10, limite_s - (time.time() - t0))
    subprocess.run(["/opt/quadwild/build/Build/bin/quad_from_patches", f"{carpeta}/malla_rem_p0.obj", "123", main],
                   cwd="/opt/quadwild", check=True, capture_output=True, timeout=resto)
    salidas = sorted(glob.glob(f"{carpeta}/*quadrangulation*.obj"), key=os.path.getmtime)
    if not salidas:
        raise RuntimeError("sin salida: " + ", ".join(os.listdir(carpeta)))
    return salidas[-1]


@app.function(image=img_quad, cpu=2, memory=8192, timeout=3600, max_containers=16, volumes=VOL)
def quad_clasicos(uid: str, con_quadwild: bool = True, limite_s: int = 600, limite_qw: int = 1500):
    """QuadriFlow (presupuesto = caras del artista, opción -f) y QuadWild-BiMDF (sin control directo de caras:
    una corrida con scaleFact 1 y, si hace falta, otra con la escala corregida para acercarse a las caras del artista)."""
    import subprocess
    import tempfile

    import numpy as np
    sys.path.insert(0, "/root")
    from metricas_malla import leer_obj_poligonal

    d = np.load(f"{DATOS}/entrada_s2/{uid}.npz")
    va, ca = leer_obj_poligonal(f"{DATOS}/artista_quad/{uid}.obj")
    tmp = tempfile.mkdtemp()
    entrada = f"{tmp}/entrada.obj"
    _escribir_obj(entrada, d["vertices"], d["caras"])
    filas = []

    t0 = time.time()
    destino = f"{LB}/quadriflow/{uid}.obj"
    try:
        if not os.path.exists(destino):
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            subprocess.run(["/opt/quadriflow/build/quadriflow", "-i", entrada, "-o", destino, "-f", str(len(ca))],
                           check=True, capture_output=True, timeout=limite_s)
        filas.append({"metodo": "quadriflow", "uid": uid, "t_s": time.time() - t0, "estado": "ok"})
    except Exception as e:
        filas.append({"metodo": "quadriflow", "uid": uid, "t_s": time.time() - t0, "estado": repr(e)[:200]})

    t0 = time.time()
    destino = f"{LB}/quadwild/{uid}.obj"
    if not con_quadwild:
        VOLUMEN.commit()
        return filas
    try:
        if not os.path.exists(destino):
            ruta = _quadwild(entrada, f"{tmp}/qw1", 1.0, limite_qw)
            _, c1 = leer_obj_poligonal(ruta)
            escala = 1.0
            # caras ~ 1/escala^2; la segunda corrida solo si la primera fue rápida, por el límite de la función
            if not 0.5 <= len(c1) / len(ca) <= 2.0 and time.time() - t0 < 900:
                escala = float(np.clip(np.sqrt(len(c1) / len(ca)), 0.1, 10.0))
                ruta = _quadwild(entrada, f"{tmp}/qw2", escala, limite_qw)
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            import shutil
            shutil.copy(ruta, destino)
            filas.append({"metodo": "quadwild", "uid": uid, "t_s": time.time() - t0, "estado": "ok", "escala": escala})
        else:
            filas.append({"metodo": "quadwild", "uid": uid, "t_s": np.nan, "estado": "ok"})
    except Exception as e:
        filas.append({"metodo": "quadwild", "uid": uid, "t_s": time.time() - t0, "estado": repr(e)[:500]})
    VOLUMEN.commit()
    return filas


def _nube(uid, n_puntos, rng):
    import numpy as np
    z = np.load(f"{DATOS}/nubes_s2/{uid}.npz")
    p, nrm = z["puntos"].astype(np.float32), z["normales"].astype(np.float32)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    idx = rng.choice(len(p), n_puntos, replace=False)
    lo, hi = p.min(0), p.max(0)
    return p[idx], nrm[idx], (lo + hi) / 2, float((hi - lo).max())


def _cargar_sin_deepspeed(ruta):
    """El checkpoint de BPT guarda objetos de deepspeed junto a los pesos; se sustituyen por vacíos."""
    import pickle
    import types

    import torch

    class Vacio:
        def __init__(self, *a, **k):
            pass

        def __setstate__(self, estado):
            pass

    class Lector(pickle.Unpickler):
        def find_class(self, modulo, nombre):
            if modulo.startswith("deepspeed"):
                return Vacio
            return super().find_class(modulo, nombre)

    modulo = types.ModuleType("pickle_sin_deepspeed")
    modulo.Unpickler, modulo.load = Lector, pickle.load
    pkg = torch.load(ruta, map_location="cpu", pickle_module=modulo)
    return pkg["model"] if isinstance(pkg, dict) and "model" in pkg else pkg


@app.function(image=img_gpu, gpu="L40S", cpu=4, memory=32768, timeout=4 * 3600, volumes=VOL)
def generar_bpt(uids: list, lote: int = 16, temperatura: float = 0.5, semilla: int = 0):
    """BPT preentrenado (bpt-8-16-500m) tal como lo publican sus autores: 4 096 puntos, top-k 50, top-p 0,95."""
    import numpy as np
    import pandas as pd
    import torch
    import yaml
    os.chdir("/opt/bpt")
    sys.path.insert(0, "/opt/bpt")
    from model.data_utils import to_mesh
    from model.model import MeshTransformer
    from model.serializaiton import BPT_deserialize
    from utils import joint_filter

    cfg = yaml.safe_load(open("config/BPT-open-8k-8-16.yaml"))
    modelo = MeshTransformer(
        dim=cfg["dim"], attn_depth=cfg["depth"], max_seq_len=cfg["max_seq_len"], dropout=cfg["dropout"],
        mode=cfg["mode"], num_discrete_coors=2 ** int(cfg["quant_bit"]), block_size=cfg["block_size"],
        offset_size=cfg["offset_size"], conditioned_on_pc=cfg["conditioned_on_pc"],
        use_special_block=cfg["use_special_block"], encoder_name=cfg["encoder_name"],
        encoder_freeze=cfg["encoder_freeze"])
    sd = _cargar_sin_deepspeed(f"{RAIZ_VOL}/modelos/whaohan__bpt/bpt-8-16-500m.pt")
    faltan = modelo.load_state_dict(sd, strict=False)
    print("claves faltantes:", faltan.missing_keys[:5], "inesperadas:", faltan.unexpected_keys[:5], flush=True)
    # bf16 en lugar del fp16 de los autores: con lotes > 1 el fp16 desborda y produce probabilidades NaN
    modelo = modelo.eval().to(torch.bfloat16).cuda()
    torch.manual_seed(semilla)
    rng = np.random.default_rng(semilla)

    def filtro(logits, **kw):
        return joint_filter(torch.nan_to_num(logits.float(), nan=-1e4, posinf=1e4, neginf=-1e4), **kw)

    def generar(pcs):
        with torch.no_grad():
            return modelo.generate(batch_size=len(pcs), temperature=temperatura,
                                   pc=torch.tensor(np.stack(pcs)).cuda().to(torch.bfloat16), filter_logits_fn=filtro,
                                   filter_kwargs=dict(k=50, p=0.95), return_codes=True)

    filas = []
    for i in range(0, len(uids), lote):
        grupo, pcs, marcos = uids[i:i + lote], [], []
        for u in grupo:
            p, nrm, c, s = _nube(u, 4096, rng)
            pcs.append(np.concatenate([(p - c) / s * 2 * 0.95, nrm], 1))
            marcos.append((c, s))
        torch.cuda.synchronize()
        t0 = time.time()
        try:
            codigos = list(generar(pcs))
        except RuntimeError as e:  # si un lote falla, se repite malla por malla
            print(f"lote {i // lote + 1} falló ({repr(e)[:80]}); se repite de a una", flush=True)
            codigos = []
            for pc in pcs:
                try:
                    codigos.append(generar([pc])[0])
                except RuntimeError:
                    codigos.append(None)
        torch.cuda.synchronize()
        dt = time.time() - t0
        for j, u in enumerate(grupo):
            fila = {"metodo": "bpt", "uid": u, "t_lote_s": dt, "tam_lote": len(grupo)}
            if codigos[j] is None:
                filas.append({**fila, "estado": "fallo_generacion", "tokens": 0})
                continue
            cod = codigos[j]
            cod = cod[cod != modelo.pad_id].cpu().numpy()
            fila.update(tokens=len(cod), truncada=len(cod) >= cfg["max_seq_len"] - 1)
            try:
                vert = BPT_deserialize(cod, block_size=modelo.block_size, offset_size=modelo.offset_size,
                                       use_special_block=modelo.use_special_block)
                malla = to_mesh(vert, torch.arange(1, len(vert) + 1).view(-1, 3), transpose=False, post_process=True)
                c, s = marcos[j]
                _escribir_obj(f"{LB}/bpt/{u}.obj", np.asarray(malla.vertices) / (2 * 0.95) * s + c, malla.faces)
                fila["estado"] = "ok"
            except Exception as e:
                fila["estado"] = repr(e)[:200]
            filas.append(fila)
        print(f"lote {i // lote + 1}: {len(grupo)} mallas, {dt / 60:.1f} min", flush=True)
        pd.DataFrame(filas).to_parquet(f"{LB}/registro_bpt.parquet", index=False)
        VOLUMEN.commit()
    return filas


@app.function(image=img_gpu, gpu="L40S", cpu=4, memory=32768, timeout=4 * 3600, volumes=VOL)
def generar_mav2(uids: list, lote: int = 16, semilla: int = 0):
    """MeshAnythingV2 (350M) con su configuración de inferencia por defecto: 8 192 puntos, decodificación voraz."""
    import numpy as np
    import pandas as pd
    import torch
    import trimesh
    os.chdir("/opt/mav2")
    sys.path.insert(0, "/opt/mav2")
    from accelerate.utils import set_seed
    from MeshAnything.models.meshanything_v2 import MeshAnythingV2

    set_seed(semilla)
    modelo = MeshAnythingV2.from_pretrained(f"{RAIZ_VOL}/modelos/Yiwen-ntu__MeshAnythingV2").cuda().eval()
    rng = np.random.default_rng(semilla)
    filas = []
    for i in range(0, len(uids), lote):
        grupo, pcs, marcos = uids[i:i + lote], [], []
        for u in grupo:
            p, nrm, _, _ = _nube(u, 8192, rng)
            lo, hi = p.min(0), p.max(0)  # normalización de su Dataset: centro de la caja y máximo absoluto
            c = (lo + hi) / 2
            m = float(np.abs(p - c).max()) / 0.9995
            pcs.append(np.concatenate([(p - c) / m, nrm], 1))
            marcos.append((c, m))
        torch.cuda.synchronize()
        t0 = time.time()
        with torch.no_grad(), torch.autocast("cuda", dtype=torch.float16):
            salida = modelo(torch.tensor(np.stack(pcs), dtype=torch.float16).cuda(), sampling=False)
        torch.cuda.synchronize()
        dt = time.time() - t0
        for j, u in enumerate(grupo):
            fila = {"metodo": "meshanythingv2", "uid": u, "t_lote_s": dt, "tam_lote": len(grupo)}
            try:
                r = salida[j]
                r = r[torch.all(~torch.isnan(r.reshape(-1, 9)), dim=1)]
                v = r.reshape(-1, 3).float().cpu().numpy()
                malla = trimesh.Trimesh(vertices=v, faces=np.arange(len(v)).reshape(-1, 3), process=False)
                malla.merge_vertices()
                malla.update_faces(malla.nondegenerate_faces())
                malla.update_faces(malla.unique_faces())
                malla.remove_unreferenced_vertices()
                c, m = marcos[j]
                # salida en [-0.5, 0.5] para una nube en [-1, 1]
                _escribir_obj(f"{LB}/meshanythingv2/{u}.obj", np.asarray(malla.vertices) * 2 * m + c, malla.faces)
                fila.update(estado="ok", caras=len(malla.faces))
            except Exception as e:
                fila["estado"] = repr(e)[:200]
            filas.append(fila)
        print(f"lote {i // lote + 1}: {len(grupo)} mallas, {dt / 60:.1f} min", flush=True)
        pd.DataFrame(filas).to_parquet(f"{LB}/registro_meshanythingv2.parquet", index=False)
        VOLUMEN.commit()
    return filas


METODOS = ("qem", "instant_meshes", "quadriflow", "quadwild", "bpt", "meshanythingv2", "quadsmith")


@app.function(image=img_cpu, cpu=2, memory=8192, timeout=1800, max_containers=16, volumes=VOL)
def evaluar_uno(uid: str):
    """Métricas frente a la malla del artista. Cada malla se normaliza a su propia caja (como metrics.py de BPT)."""
    import numpy as np
    sys.path.insert(0, "/root")
    from metricas_malla import fidelidad, leer_obj_poligonal, normalizar, topologia

    va, ca = leer_obj_poligonal(f"{DATOS}/artista_quad/{uid}.obj")
    va = normalizar(va, va)
    filas = [{"metodo": "artista", "uid": uid, **topologia(va, ca)}]
    for m in METODOS:
        ruta = f"{LB}/{m}/{uid}.obj"
        if not os.path.exists(ruta):
            continue
        v, c = leer_obj_poligonal(ruta)
        if len(c) == 0:
            filas.append({"metodo": m, "uid": uid, "caras": 0, "vacia": True})
            continue
        v = normalizar(v, v)
        filas.append({"metodo": m, "uid": uid, "vacia": False, **fidelidad(va, ca, v, c), **topologia(v, c)})
    return filas


@app.function(image=img_cpu, cpu=1, memory=4096, timeout=3600, volumes=VOL)
def evaluar(uids: list):
    import pandas as pd
    VOLUMEN.reload()
    filas = [f for r in evaluar_uno.map(uids, return_exceptions=True) if not isinstance(r, Exception) for f in r]
    df = pd.DataFrame(filas)
    df.to_parquet(f"{LB}/metricas.parquet", index=False)
    VOLUMEN.commit()
    return len(df)


@app.local_entrypoint()
def main(etapa: str, n: int = 50, lote: int = 16, tam_lote: int = 50):
    import json
    t0 = time.time()
    if etapa == "tokens":
        uids = seleccionar_todos.remote()
        lotes = [uids[i:i + tam_lote] for i in range(0, len(uids), tam_lote)]
        print(f"{len(uids)} mallas en {len(lotes)} lotes")
        print(sum(tokenizar_lote.starmap(list(enumerate(lotes)))), "tokenizadas")
        print(json.dumps(consolidar_tokens.remote(), indent=1, ensure_ascii=False))
    elif etapa == "clasicos":
        uids = seleccionar.remote(0)
        filas = [f for r in clasicos.map(uids, return_exceptions=True) if not isinstance(r, Exception) for f in r]
        import pandas as pd
        df = pd.DataFrame(filas)
        print(df.groupby("metodo").agg(n=("uid", "size"), ok=("estado", lambda s: (s == "ok").sum()),
                                       t_mediana_s=("t_s", "median")))
        guardar_registro.remote("clasicos", filas)
    elif etapa == "quad":
        # QuadriFlow en los 278 objetos; QuadWild (minutos por malla) solo en los 49 comunes con las líneas base neuronales
        uids = seleccionar.remote(n) if n else seleccionar.remote(0)
        comunes = set(open(os.path.join(AQUI, "..", "..", "datos", "lineabase", "uids_49.txt")).read().split())
        filas = [f for r in quad_clasicos.starmap([(u, u in comunes or bool(n)) for u in uids], return_exceptions=True)
                 if not isinstance(r, Exception) for f in r]
        import pandas as pd
        df = pd.DataFrame(filas)
        print(df.groupby("metodo").agg(n=("uid", "size"), ok=("estado", lambda s: (s == "ok").sum()),
                                       t_mediana_s=("t_s", "median")))
        print(df[df.estado != "ok"][["metodo", "estado"]].head(6).to_string())
        guardar_registro.remote("quad", filas)
    elif etapa == "bpt":
        filas = generar_bpt.remote(seleccionar.remote(n), lote)
        print(f"{sum(f['estado'] == 'ok' for f in filas)}/{len(filas)} ok")
    elif etapa == "mav2":
        filas = generar_mav2.remote(seleccionar.remote(n), lote)
        print(f"{sum(f['estado'] == 'ok' for f in filas)}/{len(filas)} ok")
    elif etapa == "evaluar":
        print(evaluar.remote(seleccionar.remote(0)), "filas de métricas")
    else:
        raise SystemExit(f"etapa desconocida: {etapa}")
    print(f"Tiempo total: {(time.time() - t0) / 60:.1f} min")


@app.function(image=img_cpu, cpu=1, memory=1024, volumes=VOL)
def seleccionar_todos():
    import pandas as pd
    return pd.read_parquet(f"{DATOS}/pares.parquet").uid.tolist()


@app.function(image=img_cpu, cpu=1, memory=1024, volumes=VOL)
def guardar_registro(nombre: str, filas: list):
    import pandas as pd
    os.makedirs(LB, exist_ok=True)
    pd.DataFrame(filas).to_parquet(f"{LB}/registro_{nombre}.parquet", index=False)
    VOLUMEN.commit()
