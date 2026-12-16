"""Paso 3 y 4 en Modal: piloto corto y ajuste fino de QuadSmith (fase 1, entropía cruzada).

Usa los tokens BPT-Q a 9 bits (/vol/tokens/bptq9) y las nubes S2 (/vol/datos/nubes_s2) del
volumen `openretopo-data`, sin posibles escenas, e inicializa desde bpt-8-16-500m.

    python -m modal run quadsmith_entrenamiento.py --etapa nubes       # CPU, una vez
    python -m modal run quadsmith_entrenamiento.py --etapa piloto      # H100, ~30 min de entrenamiento
    python -m modal run --detach quadsmith_entrenamiento.py --etapa fase1

Salidas en /vol/entrenamiento/<etapa>/: registro.jsonl (pérdida, velocidad, memoria) y modelo.pt.
"""
import json
import os
import sys
import time

import modal

AQUI = os.path.dirname(os.path.abspath(__file__))
CODIGO = os.path.join(AQUI, "..")

VOLUMEN = modal.Volume.from_name("openretopo-data")
RAIZ_VOL = "/vol"
DATOS = f"{RAIZ_VOL}/datos"
TOKENS = f"{RAIZ_VOL}/tokens/bptq9"
CKPT_BPT = f"{RAIZ_VOL}/modelos/whaohan__bpt/bpt-8-16-500m.pt"
BPT_REPO, BPT_COMMIT = "https://github.com/Tencent-Hunyuan/bpt", "4e6510e7ebaac6d21f558252ad7eb573aed0234a"

img = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("git", "libgl1", "libglib2.0-0", "libgomp1")
    # torch 2.5: torch.compile con triton para el decodificador (el piloto con 2.1 estaba limitado por la CPU)
    .pip_install("torch==2.5.1", index_url="https://download.pytorch.org/whl/cu124")
    .pip_install("numpy==1.26.4", "pandas==2.2.3", "pyarrow==17.0.0", "trimesh==4.2.3", "scikit-image==0.24.0",
                 "omegaconf==2.3.0", "einops==0.7.0", "einx==0.1.3", "beartype", "x-transformers==1.26.6",
                 "pytorch-custom-utils==0.0.21", "transformers==4.39.3", "tqdm", "pyyaml")
    .run_commands(f"git clone {BPT_REPO} /opt/bpt && git -C /opt/bpt checkout {BPT_COMMIT}")
    .env({"TQDM_DISABLE": "1", "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True"})
    .add_local_file(os.path.join(CODIGO, "tokenizacion", "bpt_q.py"), "/root/ent/bpt_q.py")
    .add_local_dir(os.path.join(CODIGO, "entrenamiento"), "/root/ent", ignore=["__pycache__", "prueba_local.py"])
)

app = modal.App("quadsmith-entrenamiento")

ETAPAS = {
    # piloto: misma configuración que la fase 1, cortado por tiempo para medir velocidad y comprobar que aprende
    "piloto": dict(epocas=20, limite_min=30, cada_registro=10, cada_val=100, val_lotes=24, cada_guardado=0),
    # fase 1: 24 h es el máximo de una función de Modal; si no alcanza, se relanza y continúa desde estado.pt
    "fase1": dict(epocas=20, limite_min=60 * 23, cada_registro=50, cada_val=1000, val_lotes=64, cada_guardado=1000,
                  compilar=True, presupuesto_lote=24576),  # 24 576 tokens: la variante más rápida medida (38 500 tokens/s)
}
# medición de velocidad: (nombre, tokens por micro-lote, compilar), ~3,5 min cada una
VELOCIDAD = [("sin_compilar_16k", 16384, False), ("compilado_16k", 16384, True), ("compilado_24k", 24576, True)]
COMUN = dict(lr=1e-4, lr_nuevos=1e-3, weight_decay=0.01, tokens_por_paso=65536, presupuesto_lote=16384,
             ventana=8192, calentamiento=500, recorte=1.0)


NUBES = f"{RAIZ_VOL}/entrenamiento/nubes"


def _seleccion(particion):
    import numpy as np
    import pandas as pd
    pares = pd.read_parquet(f"{DATOS}/pares.parquet").set_index("uid")
    z = np.load(f"{TOKENS}/{particion}.npz")
    sel = [k for k, u in enumerate(z["uids"]) if not pares.loc[str(u), "posible_escena"]]
    return z, sel


@app.function(image=img, cpu=8, memory=16384, timeout=3600, volumes={RAIZ_VOL: VOLUMEN})
def empaquetar_nubes():
    """En CPU, antes de la GPU: 16 384 puntos por malla en un solo archivo por partición (leer miles de
    archivos pequeños del volumen tardó 13,6 min con la H100 ociosa en el primer intento del piloto)."""
    import concurrent.futures as cf

    import numpy as np
    os.makedirs(NUBES, exist_ok=True)
    for particion in ("train", "val"):
        z, sel = _seleccion(particion)
        uids = [str(z["uids"][k]) for k in sel]

        def nube(par):
            k, u = par
            d = np.load(f"{DATOS}/nubes_s2/{u}.npz")
            p = np.concatenate([d["puntos"], d["normales"]], 1)
            rng = np.random.default_rng(k)
            return p[rng.choice(len(p), 16384, replace=len(p) < 16384)].astype(np.float16)

        with cf.ThreadPoolExecutor(32) as ex:
            nubes = np.stack(list(ex.map(nube, enumerate(uids))))
        np.save(f"{NUBES}/{particion}.npy", nubes)
        np.save(f"{NUBES}/{particion}_uids.npy", np.array(uids))
        print(particion, nubes.shape, flush=True)
    VOLUMEN.commit()


def _cargar(particion, bpt_q):
    import numpy as np
    z, sel = _seleccion(particion)
    assert [str(z["uids"][k]) for k in sel] == np.load(f"{NUBES}/{particion}_uids.npy").tolist()
    nubes = np.load(f"{NUBES}/{particion}.npy")
    tok, desp = z["tokens"], z["desplazamientos"]
    return [tok[desp[k]:desp[k + 1]].astype(np.int64) for k in sel], list(nubes)


def _sondear(modelo, datos, presupuesto, dispositivo, max_GB=65):
    """Reduce el presupuesto de tokens por micro-lote hasta que un lote de ventanas completas quepa con margen
    para los estados de AdamW (~7 GB), que aún no existen durante el sondeo."""
    import torch
    while presupuesto >= datos.ventana:
        torch.cuda.reset_peak_memory_stats()
        lote = sorted(range(len(datos.seq)), key=lambda i: -len(datos.seq[i]))[:presupuesto // datos.ventana]
        try:
            cod, pc = (t.to(dispositivo) for t in datos.tensores(lote))
            with torch.autocast("cuda", dtype=torch.bfloat16):
                p, _, _ = modelo(cod, pc)
            p.backward()
            modelo.zero_grad(set_to_none=True)
            mem = torch.cuda.max_memory_allocated() / 1e9
            if mem <= max_GB or presupuesto == datos.ventana:
                return presupuesto, mem
            presupuesto //= 2
        except torch.cuda.OutOfMemoryError:
            modelo.zero_grad(set_to_none=True)
            torch.cuda.empty_cache()
            presupuesto //= 2
    raise RuntimeError("ni una ventana cabe en memoria")


def _preparar(cfg, registrar):
    import torch
    sys.path.insert(0, "/root/ent")
    import bpt_q
    from datos import Ventanas
    from modelo import QuadSmith, leer_checkpoint_bpt

    t0 = time.time()
    bpt_q.configurar(9, 32)
    train_s, train_n = _cargar("train", bpt_q)
    val_s, val_n = _cargar("val", bpt_q)
    kw = dict(eos=bpt_q.EOS, base_especial=bpt_q.BASE_ESPECIAL, fin_especial=bpt_q.BASE_OPUESTO, ventana=cfg["ventana"])
    train = Ventanas(train_s, train_n, ruido=0.002, **kw)
    val = Ventanas(val_s, val_n, **kw)
    registrar({"evento": "datos", "train": len(train_s), "val": len(val_s), "min_carga": (time.time() - t0) / 60, "cfg": cfg})
    torch.backends.cuda.matmul.allow_tf32 = True
    modelo = QuadSmith(bpt_q.N_BLOQ, bpt_q.N_DESPL, "/opt/bpt")
    n, omitidas = modelo.cargar_bpt(leer_checkpoint_bpt(CKPT_BPT))
    registrar({"evento": "bpt", "copiados": n, "omitidos": omitidas})
    return modelo, train, val


def _registro(salida):
    f_reg = open(f"{salida}/registro.jsonl", "a")

    def registrar(r):
        r = {"t": time.time(), **r}
        print(json.dumps(r), flush=True)
        f_reg.write(json.dumps(r) + "\n")
        f_reg.flush()
    return registrar


def _pesos(m):
    """state_dict sin el prefijo que añade torch.compile, para que el archivo cargue con o sin compilar."""
    return {k.replace("_orig_mod.", ""): v for k, v in m.state_dict().items()}


def _entrenar(etapa):
    import torch
    sys.path.insert(0, "/root/ent")
    from bucle import entrenar

    cfg = {**COMUN, **ETAPAS[etapa]}
    salida = f"{RAIZ_VOL}/entrenamiento/{etapa}"
    os.makedirs(salida, exist_ok=True)
    registrar = _registro(salida)
    modelo, train, val = _preparar(cfg, registrar)
    estado = None
    if os.path.exists(f"{salida}/estado.pt"):  # reanudar una corrida cortada por el límite de tiempo
        modelo.load_state_dict(torch.load(f"{salida}/modelo.pt", map_location="cpu")["modelo"])
        estado = torch.load(f"{salida}/estado.pt", map_location="cpu")
        registrar({"evento": "estado_cargado", "paso": estado["paso"]})
    modelo = modelo.cuda()
    if cfg.get("compilar"):  # antes del sondeo: compilado usa menos memoria
        modelo.compilar()
    cfg["presupuesto_lote"], mem = _sondear(modelo, train, cfg["presupuesto_lote"], "cuda")
    registrar({"evento": "sondeo", "presupuesto_lote": cfg["presupuesto_lote"], "mem_GB": mem})

    def guardar(m, est):
        torch.save({"modelo": _pesos(m), "paso": est["paso"], "cfg": cfg}, f"{salida}/modelo.pt")
        torch.save(est, f"{salida}/estado.pt")  # optimizador, paso y tokens vistos
        VOLUMEN.commit()

    final = entrenar(modelo, train, val, cfg, "cuda", registrar, guardar, estado)
    VOLUMEN.commit()
    return final


def _velocidad():
    """Misma configuración que la fase 1, ~3,5 min por variante, sin guardar pesos; reporta tokens/s."""
    import statistics

    import torch
    sys.path.insert(0, "/root/ent")
    from bucle import entrenar

    salida = f"{RAIZ_VOL}/entrenamiento/velocidad"
    os.makedirs(salida, exist_ok=True)
    registros = []

    def registrar(r):
        registros.append(r)
        base(r)
    base = _registro(salida)
    modelo, train, val = _preparar(COMUN, registrar)
    modelo = modelo.cuda()
    compilado, resultados = False, {}
    for nombre, presupuesto, compilar in VELOCIDAD:
        if compilar and not compilado:
            modelo.compilar()
            compilado = True
        cfg = {**COMUN, "presupuesto_lote": presupuesto, "epocas": 20, "limite_min": 3.5, "cada_registro": 10,
               "cada_val": 10 ** 9, "val_lotes": 2}
        registros.clear()
        torch.cuda.reset_peak_memory_stats()
        try:
            entrenar(modelo, train, val, cfg, "cuda", registrar)
            v = [r["tokens_s"] for r in registros if r["evento"] == "paso"][1:]  # sin la primera ventana (compilación)
            resultados[nombre] = {"tokens_s": statistics.median(v) if v else None, "ventanas": len(v),
                                  "mem_GB": torch.cuda.max_memory_allocated() / 1e9}
        except torch.cuda.OutOfMemoryError:
            resultados[nombre] = "sin memoria"
            torch.cuda.empty_cache()
        base({"evento": "resultado", "variante": nombre, **({"r": resultados[nombre]})})
    return resultados


RECURSOS = dict(image=img, gpu="H100", cpu=8, memory=65536, volumes={RAIZ_VOL: VOLUMEN})


@app.function(timeout=75 * 60, **RECURSOS)  # tope de costo del piloto: 75 min de H100
def piloto():
    return _entrenar("piloto")


@app.function(timeout=24 * 3600, **RECURSOS)
def fase1():
    return _entrenar("fase1")


@app.function(timeout=40 * 60, **RECURSOS)  # tope de costo: 40 min de H100 (~USD 2,6)
def velocidad():
    return _velocidad()


def _seleccion_prueba(n, semilla=0):
    """La misma submuestra fija de prueba que las líneas base neuronales (seleccionar de quadsmith_lineabase.py)."""
    import pandas as pd
    p = pd.read_parquet(f"{DATOS}/pares.parquet")
    p = p[(p.particion == "test") & ~p.posible_escena].sort_values("uid")
    if n:
        p = p.sample(n=min(n, len(p)), random_state=semilla).sort_values("uid")
    return p.uid.tolist()


@app.function(image=img, gpu="L40S", cpu=4, memory=32768, timeout=6 * 3600, volumes={RAIZ_VOL: VOLUMEN})
def generar_prueba(n: int = 50, lote: int = 16, semilla: int = 0, max_tokens: int = 30000):
    """Genera con los pesos de la fase 1 una malla por objeto de la submuestra de prueba y la guarda en
    /vol/lineabase/quadsmith/<uid>.obj para evaluarla con las líneas base (etapa evaluar de quadsmith_lineabase.py).

    Condición: 4 096 puntos con normales de la nube S2, en el marco de entrenamiento (×1,9). Los objetos se
    ordenan por la longitud de la secuencia del artista solo para agrupar lotes de duración parecida; ese dato
    también fija un tope de 1,5 veces la secuencia más larga del lote (como máximo `max_tokens`), para que una
    secuencia sin fin no alargue el lote. El modelo no recibe ningún dato del artista.
    """
    import numpy as np
    import pandas as pd
    import torch
    sys.path.insert(0, "/root/ent")
    import bpt_q
    from generacion import a_malla, generar
    from modelo import QuadSmith

    bpt_q.configurar(9, 32)
    modelo = QuadSmith(bpt_q.N_BLOQ, bpt_q.N_DESPL, "/opt/bpt")
    modelo.load_state_dict(torch.load(f"{RAIZ_VOL}/entrenamiento/fase1/modelo.pt", map_location="cpu")["modelo"])
    modelo = modelo.cuda().eval()
    destino = f"{RAIZ_VOL}/lineabase/quadsmith"
    os.makedirs(destino, exist_ok=True)
    largos = pd.read_parquet(f"{TOKENS}/estadisticas.parquet").set_index("uid").tokens
    uids = [u for u in _seleccion_prueba(n, semilla) if not os.path.exists(f"{destino}/{u}.obj")]
    uids.sort(key=lambda u: largos[u])
    rng = np.random.default_rng(semilla)
    filas = []
    for i in range(0, len(uids), lote):
        grupo = uids[i:i + lote]
        pcs = []
        for u in grupo:
            z = np.load(f"{DATOS}/nubes_s2/{u}.npz")
            p = np.concatenate([z["puntos"], z["normales"]], 1).astype(np.float32)
            p = p[rng.choice(len(p), 4096, replace=False)]
            p[:, :3] *= 1.9
            pcs.append(p)
        tope = int(min(max_tokens, 1.5 * max(largos[u] for u in grupo) + 1000))
        t0 = time.time()
        with torch.autocast("cuda", dtype=torch.bfloat16):
            toks, fin, _ = generar(modelo, torch.tensor(np.stack(pcs)).cuda(), max_tokens=tope, semilla=semilla + i)
        dt = time.time() - t0
        for u, t, f in zip(grupo, toks, fin):
            fila = {"uid": u, "tokens": len(t), "tokens_artista": int(largos[u]), "termino_eos": f, "tope": tope,
                    "t_lote_s": dt, "tam_lote": len(grupo)}
            try:
                v, caras, ign = a_malla(t, bpt_q)
                with open(f"{destino}/{u}.obj", "w") as fo:
                    fo.writelines(f"v {x:.6f} {y:.6f} {w:.6f}\n" for x, y, w in v)
                    fo.writelines("f " + " ".join(str(k + 1) for k in c) + "\n" for c in caras)
                fila.update(estado="ok", vertices=len(v), caras=len(caras), tokens_ignorados=ign,
                            quads=sum(len(c) == 4 for c in caras))
            except Exception as e:
                fila["estado"] = repr(e)[:200]
            filas.append(fila)
        print(f"lote {i // lote + 1}: {len(grupo)} mallas, tope {tope}, {dt / 60:.1f} min, "
              f"{sum(len(t) for t in toks) / dt:.0f} tokens/s", flush=True)
        pd.DataFrame(filas).to_parquet(f"{RAIZ_VOL}/lineabase/registro_quadsmith.parquet", index=False)
        VOLUMEN.commit()
    return filas


# prueba de muestreo (ideas 1 y 2): mismas 16 mallas cortas del primer lote de generar_prueba, misma nube y semilla
MUESTREO = [("t05", 0.5, 0), ("t08", 0.8, 0), ("t10", 1.0, 0), ("t08_nr16", 0.8, 16)]  # (nombre, temperatura, no_repetir)


@app.function(image=img, gpu="L40S", cpu=4, memory=32768, timeout=2 * 3600, volumes={RAIZ_VOL: VOLUMEN})
def probar_muestreo(n: int = 50, lote: int = 16, semilla: int = 0):
    """Genera el primer lote de la submuestra con varias configuraciones de muestreo y guarda mallas y tokens
    (/vol/lineabase/muestreo/<config>/) para diagnosticar dónde empiezan los bucles."""
    import numpy as np
    import pandas as pd
    import torch
    sys.path.insert(0, "/root/ent")
    import bpt_q
    from generacion import a_malla, generar
    from modelo import QuadSmith

    bpt_q.configurar(9, 32)
    modelo = QuadSmith(bpt_q.N_BLOQ, bpt_q.N_DESPL, "/opt/bpt")
    modelo.load_state_dict(torch.load(f"{RAIZ_VOL}/entrenamiento/fase1/modelo.pt", map_location="cpu")["modelo"])
    modelo = modelo.cuda().eval()
    largos = pd.read_parquet(f"{TOKENS}/estadisticas.parquet").set_index("uid").tokens
    grupo = sorted(_seleccion_prueba(n, semilla), key=lambda u: largos[u])[:lote]
    rng = np.random.default_rng(semilla)  # misma secuencia de muestreo de puntos que el primer lote de generar_prueba
    pcs = []
    for u in grupo:
        z = np.load(f"{DATOS}/nubes_s2/{u}.npz")
        p = np.concatenate([z["puntos"], z["normales"]], 1).astype(np.float32)
        p = p[rng.choice(len(p), 4096, replace=False)]
        p[:, :3] *= 1.9
        pcs.append(p)
    pc = torch.tensor(np.stack(pcs)).cuda()
    tope = int(min(30000, 1.5 * max(largos[u] for u in grupo) + 1000))
    filas = []
    for nombre, temperatura, no_repetir in MUESTREO:
        destino = f"{RAIZ_VOL}/lineabase/muestreo/{nombre}"
        os.makedirs(destino, exist_ok=True)
        t0 = time.time()
        with torch.autocast("cuda", dtype=torch.bfloat16):
            toks, fin, _ = generar(modelo, pc, max_tokens=tope, temperatura=temperatura, semilla=semilla,
                                   no_repetir=no_repetir)
        dt = time.time() - t0
        np.savez_compressed(f"{destino}/tokens.npz", **{u: t for u, t in zip(grupo, toks)})
        for u, t, f in zip(grupo, toks, fin):
            v, caras, ign = a_malla(t, bpt_q)
            with open(f"{destino}/{u}.obj", "w") as fo:
                fo.writelines(f"v {x:.6f} {y:.6f} {w:.6f}\n" for x, y, w in v)
                fo.writelines("f " + " ".join(str(k + 1) for k in c) + "\n" for c in caras)
            filas.append({"config": nombre, "temperatura": temperatura, "no_repetir": no_repetir, "uid": u,
                          "tokens": len(t), "tokens_artista": int(largos[u]), "termino_eos": f, "tope": tope,
                          "vertices": len(v), "caras": len(caras), "t_config_s": dt})
        print(f"{nombre}: {dt / 60:.1f} min, {sum(fin)}/{len(fin)} con EOS", flush=True)
        pd.DataFrame(filas).to_parquet(f"{RAIZ_VOL}/lineabase/muestreo/registro.parquet", index=False)
        VOLUMEN.commit()
    return filas


@app.local_entrypoint()
def main(etapa: str = "piloto"):
    t0 = time.time()
    if etapa == "nubes":
        empaquetar_nubes.remote()
        return
    if etapa == "muestreo":
        filas = probar_muestreo.remote()
        print(f"{len(filas)} mallas generadas")
        return
    if etapa == "generar":
        filas = generar_prueba.remote()
        print(f"{sum(f['estado'] == 'ok' for f in filas)}/{len(filas)} mallas; "
              f"{sum(bool(f['termino_eos']) for f in filas)} terminaron con EOS")
        return
    print(json.dumps({"piloto": piloto, "fase1": fase1, "velocidad": velocidad}[etapa].remote(), indent=1))
    print(f"Tiempo total: {(time.time() - t0) / 60:.1f} min")
