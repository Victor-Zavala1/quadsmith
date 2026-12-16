"""App de Modal que construye QuadSmith-Pairs y guarda datos y pesos en un volumen persistente.

Todo corre en contenedores de CPU (sin GPU): solo descarga, procesa y escribe en el volumen
`openretopo-data`, que permanece aunque la app termine.

Uso (desde codigo/modal):
    python -m modal run quadsmith_datos.py --etapa metadatos --shards 10
    python -m modal run quadsmith_datos.py --etapa dataset --limite 300   # prueba
    python -m modal run quadsmith_datos.py --etapa dataset                # todos los candidatos
    python -m modal run --detach quadsmith_datos.py --etapa completar   # todo en la nube + consolidar
    python -m modal run quadsmith_datos.py --etapa consolidar
    python -m modal run quadsmith_datos.py --etapa modelos

Estructura del volumen:
    /vol/datos/candidatos.parquet          candidatos tras F0, F1 y F3
    /vol/datos/artista_quad/<uid>.obj      objetivo quad-dominante normalizado
    /vol/datos/entrada_s2/<uid>.npz        malla densa S2 (vertices float32, caras int32)
    /vol/datos/nubes_s2/<uid>.npz          65 536 puntos + normales de la malla densa (float16)
    /vol/datos/registros/<lote>.parquet    estado y tiempos por objeto
    /vol/datos/pares.parquet               pares aceptados con grupo y partición
    /vol/modelos/<repo>/                   pesos de Hugging Face
"""
import os
import time

import modal

AQUI = os.path.dirname(os.path.abspath(__file__))
DATASET_SRC = os.path.join(AQUI, "..", "dataset")
METRICAS_SRC = os.path.join(AQUI, "..", "metricas_malla.py")

VOLUMEN = modal.Volume.from_name("openretopo-data", create_if_missing=True)
RAIZ_VOL = "/vol"
DATOS = f"{RAIZ_VOL}/datos"

imagen = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("libgl1", "libgomp1", "libegl1", "libglib2.0-0", "libx11-6", "libusb-1.0-0")
    .pip_install("numpy==2.4.6", "scipy==1.17.1", "pandas==3.0.6", "pyarrow==24.0.0", "trimesh==5.1.0",
                 "scikit-image==0.26.0", "open3d==0.20.0", "matplotlib", "huggingface_hub", "hf_transfer")
    .env({"QUADSMITH_DATOS": DATOS, "HF_HUB_ENABLE_HF_TRANSFER": "1", "HF_HUB_DISABLE_PROGRESS_BARS": "1"})
    .add_local_dir(DATASET_SRC, "/root/dataset", ignore=["__pycache__"])
    .add_local_file(METRICAS_SRC, "/root/metricas_malla.py")
)

app = modal.App("quadsmith-datos", image=imagen)

# Modelos que se dejan en el volumen (repo de Hugging Face, uso en la tesis)
MODELOS = {
    "whaohan/bpt": "inicialización del modelo propuesto y línea base",
    "zzzrw/DeepMesh": "línea base con DPO",
    "Yiwen-ntu/MeshAnythingV2": "línea base",
    "VAST-AI/TripoSG": "generador image-to-3D para entradas S1",
    "briaai/RMBG-1.4": "quitar fondo (dependencia de TripoSG)",
    "microsoft/TRELLIS.2-4B": "generador image-to-3D para entradas S1",
    "tencent/Hunyuan3D-2.1": "generador image-to-3D para entradas S1",
    "facebook/dinov2-base": "rasgos de imagen del condicionador",
}


def _modulos():
    import importlib
    import sys
    sys.path[:0] = ["/root/dataset", "/root"]
    return importlib.import_module("03_recuperar_quads"), importlib.import_module("04_sintetizar_entrada")


@app.function(cpu=2, memory=4096, timeout=3600, volumes={RAIZ_VOL: VOLUMEN})
def metadatos(shards: int):
    import subprocess
    subprocess.run(["python", "/root/dataset/01_metadatos.py", "--shards", str(shards)], check=True, cwd="/root/dataset")
    VOLUMEN.commit()


@app.function(cpu=2, memory=6144, timeout=3600, retries=1, max_containers=16, volumes={RAIZ_VOL: VOLUMEN})
def procesar_lote(lote: int, filas: list, res: int = 256):
    import numpy as np
    import pandas as pd
    import trimesh
    from huggingface_hub import hf_hub_download
    from skimage.measure import marching_cubes

    rq, s2 = _modulos()
    import comun as C
    for d in ("artista_quad", "entrada_s2", "nubes_s2", "registros"):
        os.makedirs(f"{DATOS}/{d}", exist_ok=True)

    salida = []
    for i, f in enumerate(filas):
        r = {"uid": f["uid"]}
        t0 = time.time()
        try:
            glb = hf_hub_download(C.REPO, f["ruta"], repo_type="dataset", local_dir="/tmp/glbs")
            r["t_descarga"] = time.time() - t0
            t1 = time.time()
            m = rq.cargar(glb)
            os.remove(glb)
            if m is None:
                salida.append({**r, "estado": "sin_geometria"})
                continue
            m = rq.normalizar(m)
            r.update(tris=len(m.faces), vertices=len(m.vertices), **rq.validez(m))
            if r["aristas_no_manifold"] > 0.01:
                salida.append({**r, "estado": "F2_no_manifold", "t_quads": time.time() - t1})
                continue
            quads, tris, n_consec = rq.recuperar_quads(m)
            caras = quads + tris
            r.update(caras=len(caras), quads=len(quads), prop_quads=len(quads) / max(len(caras), 1),
                     quads_consecutivos=n_consec / max(len(quads), 1), t_quads=time.time() - t1)
            if r["prop_quads"] < C.MIN_QUADS:
                salida.append({**r, "estado": "F4_pocos_quads"})
                continue
            if not (200 <= len(caras) <= 25_000):
                salida.append({**r, "estado": "F1_caras_fuera_de_rango"})
                continue
            rq.escribir_obj(f"{DATOS}/artista_quad/{f['uid']}.obj", m.vertices, caras)

            # S2: misma síntesis que 04_sintetizar_entrada.py, guardada en binario
            t2 = time.time()
            rng = np.random.default_rng(int(f["uid"][:8], 16))  # semilla reproducible por objeto
            tri = np.array([[c[0], c[k], c[k + 1]] for c in caras for k in range(1, len(c) - 1)])
            dist, eje = s2.campo_distancia(np.asarray(m.vertices), tri, res)
            voxel = float(eje[1] - eje[0])
            v, fc, _, _ = marching_cubes(dist, level=1.5 * voxel, spacing=(voxel,) * 3)
            densa = s2.perturbar(trimesh.Trimesh(v + eje[0], fc, process=True), rng, voxel)
            np.savez_compressed(f"{DATOS}/entrada_s2/{f['uid']}.npz",
                                vertices=densa.vertices.astype(np.float32), caras=densa.faces.astype(np.int32))
            pts, idx = trimesh.sample.sample_surface(densa, 65536, seed=0)
            np.savez_compressed(f"{DATOS}/nubes_s2/{f['uid']}.npz", puntos=pts.astype(np.float16),
                                normales=densa.face_normals[idx].astype(np.float16))
            salida.append({**r, "estado": "ok", "caras_densa": len(densa.faces), "res": res, "t_s2": time.time() - t2})
        except Exception as e:  # un GLB corrupto no debe detener el lote
            salida.append({**r, "estado": "error", "error": repr(e)[:200]})
        finally:
            r["t_total"] = time.time() - t0
            salida[-1]["t_total"] = r["t_total"]
    pd.DataFrame(salida).to_parquet(f"{DATOS}/registros/{lote:05d}.parquet", index=False)
    VOLUMEN.commit()
    return pd.DataFrame(salida).estado.value_counts().to_dict()


@app.function(cpu=2, memory=8192, timeout=3600, volumes={RAIZ_VOL: VOLUMEN})
def consolidar():
    import glob

    import numpy as np
    import pandas as pd
    import sys
    sys.path[:0] = ["/root/dataset", "/root"]
    import importlib
    part = importlib.import_module("05_particiones")
    import comun as C

    VOLUMEN.reload()
    reg = pd.concat([pd.read_parquet(p) for p in sorted(glob.glob(f"{DATOS}/registros/*.parquet"))])
    reg = reg.drop_duplicates("uid", keep="last")
    reg.to_parquet(C.REGISTRO, index=False)
    pares = reg[reg.estado == "ok"].merge(pd.read_parquet(C.CANDIDATOS)[["uid", "categoria", "licencia", "autor", "url"]], on="uid")
    pares["posible_escena"] = (pares.categoria == "architecture") | (pares.componentes > 200)
    rng = np.random.default_rng(0)
    pares["grupo"] = part.agrupar([part.descriptor(u, rng) for u in pares.uid])
    pares["particion"] = part.particionar(pares.grupo.tolist())
    pares.to_parquet(C.PARES, index=False)
    VOLUMEN.commit()
    tiempos = reg[["t_descarga", "t_quads", "t_s2", "t_total"]].describe().round(2).to_dict()
    return {
        "estados": reg.estado.value_counts().to_dict(),
        "pares": len(pares),
        "particiones": pares.particion.value_counts().to_dict(),
        "posibles_escenas": int(pares.posible_escena.sum()),
        "casi_duplicados": int(len(pares) - pares.grupo.nunique()),
        "caras_mediana": float(pares.caras.median()),
        "prop_quads_mediana": float(pares.prop_quads.median()),
        "tiempos_s": tiempos,
    }


@app.function(cpu=2, memory=4096, timeout=4 * 3600, volumes={RAIZ_VOL: VOLUMEN})
def descargar_modelos():
    from huggingface_hub import snapshot_download

    hechos = {}
    for repo in MODELOS:
        destino = f"{RAIZ_VOL}/modelos/{repo.replace('/', '__')}"
        t0 = time.time()
        snapshot_download(repo, local_dir=destino)
        tam = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(destino) for f in fs)
        hechos[repo] = {"GB": round(tam / 2**30, 2), "min": round((time.time() - t0) / 60, 1)}
        VOLUMEN.commit()
    return hechos


@app.function(cpu=1, memory=2048, volumes={RAIZ_VOL: VOLUMEN})
def candidatos_pendientes(limite: int):
    import gzip
    import json

    import pandas as pd
    from huggingface_hub import hf_hub_download

    VOLUMEN.reload()
    cand = pd.read_parquet(f"{DATOS}/candidatos.parquet")
    hechos = set()
    for p in os.listdir(f"{DATOS}/registros") if os.path.isdir(f"{DATOS}/registros") else []:
        hechos |= set(pd.read_parquet(f"{DATOS}/registros/{p}", columns=["uid"]).uid)
    rutas = json.load(gzip.open(hf_hub_download("allenai/objaverse", "object-paths.json.gz", repo_type="dataset",
                                                local_dir="/tmp")))
    cand = cand[~cand.uid.isin(hechos) & cand.uid.isin(rutas)].sample(frac=1, random_state=0)
    if limite:
        cand = cand.head(limite)
    return [{"uid": u, "ruta": rutas[u]} for u in cand.uid], len(hechos)


@app.function(cpu=0.25, memory=1024, timeout=6 * 3600)
def orquestar(limite: int = 0, tam_lote: int = 25):
    """Reparte los candidatos pendientes en lotes y consolida al final, todo dentro de Modal.

    Con `modal run --detach` sigue corriendo aunque se cierre la terminal local.
    """
    filas, previos = candidatos_pendientes.remote(limite)
    lotes = [filas[i:i + tam_lote] for i in range(0, len(filas), tam_lote)]
    print(f"{len(filas)} pendientes en {len(lotes)} lotes (ya procesados: {previos})", flush=True)
    base = int(time.time()) % 100000 * 1000
    total, t0 = {}, time.time()
    for k, res in enumerate(procesar_lote.starmap([(base + i, l) for i, l in enumerate(lotes)], return_exceptions=True), 1):
        if isinstance(res, Exception):
            print("lote con error:", repr(res)[:200], flush=True)
            continue
        for e, n in res.items():
            total[e] = total.get(e, 0) + n
        if k % 50 == 0 or k == len(lotes):
            print(f"lotes {k}/{len(lotes)} {total} {(time.time() - t0) / 60:.1f} min", flush=True)
    resumen = consolidar.remote()
    print(resumen, flush=True)
    return resumen


@app.local_entrypoint()
def main(etapa: str, shards: int = 10, limite: int = 0, tam_lote: int = 25):
    t0 = time.time()
    if etapa == "metadatos":
        metadatos.remote(shards)
    elif etapa == "dataset":
        filas, previos = candidatos_pendientes.remote(limite)
        lotes = [filas[i:i + tam_lote] for i in range(0, len(filas), tam_lote)]
        print(f"{len(filas)} objetos pendientes en {len(lotes)} lotes (ya procesados: {previos})")
        base = int(time.time()) % 100000 * 1000  # identificadores de lote únicos entre ejecuciones
        total = {}
        for k, res in enumerate(procesar_lote.starmap([(base + i, l) for i, l in enumerate(lotes)], return_exceptions=True), 1):
            if isinstance(res, Exception):
                print("lote con error:", repr(res)[:200])
                continue
            for e, n in res.items():
                total[e] = total.get(e, 0) + n
            if k % 20 == 0 or k == len(lotes):
                print(f"  lotes {k}/{len(lotes)}  {total}  {(time.time() - t0) / 60:.1f} min", flush=True)
    elif etapa == "completar":
        import json
        print(json.dumps(orquestar.remote(limite, tam_lote), indent=1, ensure_ascii=False, default=str))
    elif etapa == "consolidar":
        import json
        print(json.dumps(consolidar.remote(), indent=1, ensure_ascii=False))
    elif etapa == "modelos":
        for repo, info in descargar_modelos.remote().items():
            print(f"{repo:28s} {info}")
    else:
        raise SystemExit(f"etapa desconocida: {etapa}")
    print(f"Tiempo total: {(time.time() - t0) / 60:.1f} min")
