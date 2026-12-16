"""Estimación del tiempo y costo de entrenamiento de QuadSmith a partir del dataset real.

No entrena ni ejecuta el modelo: toma las longitudes de secuencia BPT-Q medidas en el paso 1
(tokens/bptq9/estadisticas.parquet) o, si no se dan, las aproxima desde las caras de pares.parquet,
y aplica un modelo de costo por FLOPs con supuestos explícitos (ver SUPUESTOS). Los rangos
bajo/alto reflejan la incertidumbre de la utilización de la GPU (MFU).

Uso:
    python -m modal volume get openretopo-data tokens/bptq9/estadisticas.parquet tokens_estadisticas.parquet
    python estimar_entrenamiento.py tokens_estadisticas.parquet
"""
import json
import sys

import numpy as np
import pandas as pd

SUPUESTOS = {
    # Tokenización tipo BPT: ~0,26 de la secuencia ingenua (3 coordenadas x vértices por cara)
    "ratio_compresion": 0.26,
    "tokens_especiales_por_malla": 4,          # inicio, fin, presupuesto, tipo de modo
    # Modelo: decodificador de ~500 M (como bpt-8-16-500m), 24 capas, d = 1024
    "parametros": 500e6, "capas": 24, "d_modelo": 1024,
    "contexto": 8192,                          # ventana de entrenamiento (secuencias truncadas)
    "tokens_condicion": 2048,                  # latentes de la nube de puntos (atención cruzada)
    # Fase 1: ajuste fino desde BPT; épocas efectivas con aumentación (rotación/escala)
    "epocas_fase1": (20, 40),
    # Fase 2: DPO; prompts y candidatos por prompt (generación autorregresiva)
    "prompts_dpo": 2000, "candidatos_dpo": 4, "epocas_dpo": 2,
    # generación medida con BPT en L40S (paso 2): 16 x 10 000 tokens en ~1 080 s = ~148 tokens/s agregados;
    # el máximo supone lote 64 y una implementación de inferencia optimizada (x4, no medido)
    "gpu_generacion": ("L40S", 1.95), "tokens_por_s_generacion": (148, 592),
    # GPU: pico bf16 denso (TFLOP/s) y MFU esperado para un transformer de secuencia larga
    "gpus": {"H100": (989, 3.95), "A100-80GB": (312, 2.50)},  # (TFLOP/s, USD/h en Modal)
    "mfu": (0.25, 0.40),
    "num_gpus": (1, 4, 8),
}


def tokens_por_malla(df, s):
    if "tokens" in df:  # longitudes BPT-Q medidas
        return df.tokens + s["tokens_especiales_por_malla"]
    ingenuo = df.quads * 12 + (df.caras - df.quads) * 9
    return ingenuo * s["ratio_compresion"] + s["tokens_especiales_por_malla"]


def flops_por_token(s):
    L, d, ctx = s["capas"], s["d_modelo"], s["contexto"]
    denso = 6 * s["parametros"]                          # forward + backward de las capas lineales
    atencion = 6 * L * d * (ctx / 2)                     # autoatención causal (promedio ctx/2)
    cruzada = 6 * L * d * s["tokens_condicion"]          # atención a los latentes de la condición
    return denso + atencion + cruzada


def main(ruta):
    s = SUPUESTOS
    df = pd.read_parquet(ruta)
    df = df[~df.posible_escena] if "posible_escena" in df else df
    df = df[df.particion == "train"] if "particion" in df else df
    tok = tokens_por_malla(df, s)
    ventanas = np.ceil(tok / s["contexto"])
    por_epoca = float(tok.sum())
    fpt = flops_por_token(s)

    print(f"Pares de entrenamiento (sin escenas): {len(df):,}")
    print(f"Tokens por malla: mediana {np.median(tok):,.0f}  p90 {np.percentile(tok, 90):,.0f}  máx {tok.max():,.0f}")
    print(f"Mallas que exceden el contexto de {s['contexto']}: {(tok > s['contexto']).mean():.1%} "
          f"(ventanas medias por malla {ventanas.mean():.2f})")
    print(f"Tokens por época: {por_epoca / 1e6:,.1f} M   FLOPs/token: {fpt / 1e9:.2f} GFLOP\n")

    filas = []
    for gpu, (pico, usd_h) in s["gpus"].items():
        for epocas in s["epocas_fase1"]:
            flops = por_epoca * epocas * fpt
            for n in s["num_gpus"]:
                h_alto = flops / (pico * 1e12 * s["mfu"][0] * n * 0.9 ** (n > 1)) / 3600
                h_bajo = flops / (pico * 1e12 * s["mfu"][1] * n * 0.9 ** (n > 1)) / 3600
                filas.append({"fase": "1 ajuste fino", "gpu": gpu, "epocas": epocas, "n_gpu": n,
                              "horas": f"{h_bajo:.1f}–{h_alto:.1f}",
                              "USD": f"{h_bajo * n * usd_h:.0f}–{h_alto * n * usd_h:.0f}"})
        # DPO, entrenamiento sobre los pares de preferencia: política y referencia (≈ 1,5x un paso normal)
        tok_dpo = s["prompts_dpo"] * s["candidatos_dpo"] * float(np.median(tok))
        ent = tok_dpo * s["epocas_dpo"] * fpt * 1.5
        ent_h = (ent / (pico * 1e12 * s["mfu"][1]) / 3600, ent / (pico * 1e12 * s["mfu"][0]) / 3600)
        filas.append({"fase": "2 DPO (entrenamiento)", "gpu": gpu, "epocas": s["epocas_dpo"], "n_gpu": 1,
                      "horas": f"{ent_h[0]:.1f}–{ent_h[1]:.1f}", "USD": f"{ent_h[0] * usd_h:.0f}–{ent_h[1] * usd_h:.0f}"})
    # DPO, generación de candidatos con la velocidad medida
    gpu_g, usd_g = s["gpu_generacion"]
    g_lo, g_hi = s["tokens_por_s_generacion"]
    gen_h = (tok_dpo / g_hi / 3600, tok_dpo / g_lo / 3600)
    filas.append({"fase": "2 DPO (generación)", "gpu": gpu_g, "epocas": "-", "n_gpu": 1,
                  "horas": f"{gen_h[0]:.1f}–{gen_h[1]:.1f}", "USD": f"{gen_h[0] * usd_g:.0f}–{gen_h[1] * usd_g:.0f}"})
    tabla = pd.DataFrame(filas)
    print(tabla.to_string(index=False))
    print("\nSupuestos:", json.dumps({k: v for k, v in s.items()}, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "pares_vol.parquet")
