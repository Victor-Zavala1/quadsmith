"""Bucle de entrenamiento con entropía cruzada (fase 1) y medición de rendimiento.

AdamW con dos tasas (parámetros nuevos y heredados de BPT), calentamiento lineal y decaimiento
coseno, bfloat16 con autocast, recorte de gradiente y acumulación hasta `tokens_por_paso`.
Se detiene al agotar las épocas o el límite de minutos, lo que ocurra primero, y puede reanudarse
desde un estado guardado (pesos, optimizador, paso y tokens vistos).

Rendimiento: el piloto mostró que el paso estaba limitado por la CPU (lanzar operaciones desde
Python), no por la GPU. Por eso no hay sincronizaciones con la GPU dentro de los micro-lotes (las
métricas se acumulan como tensores y se leen solo al registrar) y el lote siguiente se prepara en un
hilo mientras la GPU calcula el actual.
"""
import math
import queue
import threading
import time

import numpy as np
import torch

from modelo import PAD


def _prefetch(lotes, datos, dispositivo, rng=None, profundidad=3):
    """Prepara los tensores de los lotes en un hilo (memoria fijada) y los entrega ya enviados a la GPU."""
    cola = queue.Queue(maxsize=profundidad)

    def productor():
        for lote in lotes:
            cod, pc = datos.tensores(lote, rng)
            if torch.cuda.is_available():
                cod, pc = cod.pin_memory(), pc.pin_memory()
            cola.put((cod, pc, int((cod != PAD).sum())))
        cola.put(None)

    threading.Thread(target=productor, daemon=True).start()
    while (item := cola.get()) is not None:
        cod, pc, n = item
        yield cod.to(dispositivo, non_blocking=True), pc.to(dispositivo, non_blocking=True), n


def evaluar(modelo, datos, presupuesto, dispositivo, max_lotes=None, semilla=123):
    rng = np.random.default_rng(semilla)  # mismas ventanas y nubes en cada evaluación
    lotes = datos.epoca(presupuesto, rng)[:max_lotes] if max_lotes else datos.epoca(presupuesto, rng)
    modelo.eval()
    suma = torch.zeros((), device=dispositivo)
    aciertos = torch.zeros((), device=dispositivo, dtype=torch.long)
    n = 0
    with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
        for cod, pc, m in _prefetch(lotes, datos, dispositivo, rng):
            p, a, _ = modelo(cod, pc)
            suma, aciertos, n = suma + p * m, aciertos + a, n + m
    modelo.train()
    return {"val_perdida": suma.item() / max(n, 1), "val_acierto": aciertos.item() / max(n, 1), "val_tokens": n}


def entrenar(modelo, train, val, cfg, dispositivo, registrar, guardar=None, estado=None):
    nuevos, previos = modelo.grupos_parametros()
    opt = torch.optim.AdamW([{"params": nuevos, "lr": cfg["lr_nuevos"]}, {"params": previos, "lr": cfg["lr"]}],
                            betas=(0.9, 0.95), weight_decay=cfg["weight_decay"], fused=torch.cuda.is_available())
    bases = [g["lr"] for g in opt.param_groups]
    paso, vistos = 0, 0
    if estado:  # reanudar: el calendario de la tasa sigue desde el paso guardado
        opt.load_state_dict(estado["opt"])
        paso, vistos = estado["paso"], estado["vistos"]
    tokens_epoca = sum(min(len(s) + 1, train.ventana) * max(1, math.ceil((len(s) + 1) / train.ventana))
                       for s in train.seq)
    pasos_total = max(1, int(cfg["epocas"] * tokens_epoca / cfg["tokens_por_paso"]))
    calentamiento = min(cfg["calentamiento"], pasos_total // 10 + 1)

    def tasa(paso):
        if paso < calentamiento:
            return (paso + 1) / calentamiento
        t = (paso - calentamiento) / max(1, pasos_total - calentamiento)
        return 0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * min(t, 1.0)))

    def guardar_ahora():
        if guardar:
            guardar(modelo, {"opt": opt.state_dict(), "paso": paso, "vistos": vistos})

    registrar({"evento": "inicio" if not estado else "reanudacion", "tokens_epoca": tokens_epoca,
               "pasos_total": pasos_total, "paso": paso, "parametros_M": sum(p.numel() for p in modelo.parameters()) / 1e6,
               **evaluar(modelo, val, cfg["presupuesto_lote"], dispositivo, cfg.get("val_lotes"))})
    t_inicio = time.time()
    acumulados, tok_ventana, t_ventana = 0, 0, time.time()
    suma_p = torch.zeros((), device=dispositivo)
    suma_a = torch.zeros((), device=dispositivo, dtype=torch.long)
    suma_n = 0
    norma = torch.zeros(())
    fin = paso >= pasos_total
    while not fin:
        for cod, pc, n in _prefetch(train.epoca(cfg["presupuesto_lote"]), train, dispositivo):
            with torch.autocast("cuda", dtype=torch.bfloat16):
                p, a, _ = modelo(cod, pc)
            # pérdida ponderada por tokens para que la acumulación promedie por token
            (p * (n / cfg["tokens_por_paso"])).backward()
            acumulados += n
            suma_p, suma_a, suma_n = suma_p + p.detach() * n, suma_a + a, suma_n + n
            if acumulados < cfg["tokens_por_paso"]:
                continue
            for g, b in zip(opt.param_groups, bases):
                g["lr"] = b * tasa(paso)
            norma = torch.nn.utils.clip_grad_norm_(modelo.parameters(), cfg["recorte"])
            opt.step()
            opt.zero_grad(set_to_none=True)
            paso += 1
            tok_ventana += acumulados
            vistos += acumulados
            acumulados = 0
            minutos = (time.time() - t_inicio) / 60
            if paso % cfg["cada_registro"] == 0:
                perdida, acierto = suma_p.item() / suma_n, suma_a.item() / suma_n  # única sincronización
                dt = time.time() - t_ventana
                registrar({"evento": "paso", "paso": paso, "epocas_vistas": vistos / tokens_epoca,
                           "perdida": perdida, "acierto": acierto, "lr": opt.param_groups[1]["lr"],
                           "norma_grad": float(norma), "tokens_s": tok_ventana / dt, "minutos": minutos,
                           "mem_GB": torch.cuda.max_memory_allocated() / 1e9 if torch.cuda.is_available() else 0})
                suma_p.zero_(), suma_a.zero_()
                suma_n, tok_ventana, t_ventana = 0, 0, time.time()
            if paso % cfg["cada_val"] == 0:
                registrar({"evento": "val", "paso": paso, "minutos": minutos,
                           **evaluar(modelo, val, cfg["presupuesto_lote"], dispositivo, cfg.get("val_lotes"))})
            if cfg.get("cada_guardado") and paso % cfg["cada_guardado"] == 0:
                guardar_ahora()
            if paso >= pasos_total or minutos >= cfg["limite_min"]:
                fin = True
                break
    final = evaluar(modelo, val, cfg["presupuesto_lote"], dispositivo, cfg.get("val_lotes"))
    registrar({"evento": "fin", "paso": paso, "pasos_total": pasos_total, "minutos": (time.time() - t_inicio) / 60, **final})
    guardar_ahora()
    return final
