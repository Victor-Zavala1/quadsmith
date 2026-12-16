"""Generación autorregresiva de mallas con QuadSmith: caché kv, gramática BPT-Q y ventana deslizante.

- Caché kv de x-transformers: en cada paso solo se calcula el token nuevo.
- Gramática: se enmascaran los tokens que no pueden seguir al anterior (p. ej., tras un bloque viene un
  desplazamiento; tras el inicio de parche, el desplazamiento del centro; el fin de secuencia solo tras un
  desplazamiento normal), de modo que la secuencia siempre se puede decodificar.
- Ventana deslizante (como Meshtron): el modelo se entrenó con ventanas de 8 192 tokens que empiezan al inicio
  de un parche, con posiciones desde 0. Cuando la ventana se llena, cada secuencia continúa desde su último
  inicio de parche que deje como máximo media ventana de contexto, y el lote se vuelve a llenar con relleno a
  la izquierda (seq_start_pos de x-transformers) para que las secuencias avancen juntas.
- Muestreo como BPT: temperatura 0,5, top-k 50 y top-p 0,95.
"""
import numpy as np
import torch
import torch.nn.functional as F


def _filtrar(logits, k, p):
    if k:
        v, _ = logits.topk(min(k, logits.shape[-1]), dim=-1)
        logits = logits.masked_fill(logits < v[:, -1:], float("-inf"))
    if p < 1.0:
        orden, idx = logits.sort(dim=-1, descending=True)
        acum = orden.softmax(-1).cumsum(-1)
        quitar = acum - orden.softmax(-1) > p  # conserva el token que cruza el umbral
        logits = logits.scatter(1, idx, orden.masked_fill(quitar, float("-inf")))
    return logits


class Gramatica:
    """Tokens permitidos según el tipo del último token (0 bloque, 1 desplazamiento, 2 inicio de parche,
    3 opuesto de quad, 4 fin, -1 nada aún)."""

    def __init__(self, limites, vocab, dispositivo):
        b, d, e, o = limites
        tipo = torch.full((vocab,), 4, dtype=torch.long)
        tipo[:b], tipo[b:d], tipo[d:e], tipo[e:o] = 0, 1, 2, 3
        self.tipo = tipo.to(dispositivo)
        permitidos = {-1: (0,), 0: (1, 3), 2: (1,), 3: (0, 1), 1: (0, 1, 2, 3, 4)}
        self.mascara = {k: torch.isin(self.tipo, torch.tensor(v, device=dispositivo)) for k, v in permitidos.items()}

    def aplicar(self, logits, ultimo_tipo):
        m = torch.stack([self.mascara[int(t)] for t in ultimo_tipo.tolist()])
        return logits.masked_fill(~m, float("-inf"))


def embeber(modelo, cod, pos):
    disp = cod.device
    tipo = torch.bucketize(cod, torch.tensor(modelo.limites, device=disp), right=True)
    return modelo.token_embed(cod) + modelo.tipo_embed[tipo] + modelo.abs_pos_emb(pos)


def prellenar(modelo, contexto, conservar):
    """Arma el lote [relleno, sos, tokens conservados] y devuelve (x, cache, inicio, posición siguiente, h).

    Cada secuencia se procesa sola, sin relleno, y después se juntan las cachés rellenando a la izquierda.
    Procesar el lote rellenado de una vez exige una máscara de atención explícita (lote × cabezas ×
    L × L) que impide la atención eficiente: con 16 secuencias de ~4 000 tokens pidió 8 GB y agotó la
    L40S en el primer intento. En los pasos de un token la máscara es pequeña y sí se usa en lote.
    """
    from x_transformers.attend import Intermediates
    from x_transformers.x_transformers import LayerIntermediates

    disp, B = contexto.device, len(conservar)
    L = max(len(c) for c in conservar) + 1
    x = torch.zeros(B, L, modelo.sos_token.shape[0], device=disp, dtype=modelo.sos_token.dtype)
    inicio = torch.tensor([L - 1 - len(c) for c in conservar], device=disp)
    caches, h = [], []
    for b, c in enumerate(conservar):
        xb = modelo.sos_token[None]
        if c:
            cod = torch.tensor(c, device=disp)
            xb = torch.cat([xb, embeber(modelo, cod, torch.arange(len(c), device=disp))], 0)
        x[b, inicio[b]:] = xb
        out, cb = modelo.decoder(xb[None], context=contexto[b:b + 1], return_hiddens=True)
        caches.append(cb.attn_intermediates)
        h.append(out[0, -1])
    capas = []
    for i in range(len(caches[0])):  # capa por capa, soltando las piezas para no duplicar la caché en memoria
        ks, vs = zip(*(c[i].cached_kv for c in caches))
        for c in caches:
            c[i] = None
        n = max(k.shape[-2] for k in ks)  # autoatención: L; atención cruzada: 257 (igual en todas)
        relleno = lambda t: F.pad(t, (0, 0, n - t.shape[-2], 0))  # noqa: E731
        capas.append(Intermediates(cached_kv=(torch.cat([relleno(k) for k in ks]), torch.cat([relleno(v) for v in vs]))))
    cache = LayerIntermediates(attn_intermediates=capas)
    pos = torch.tensor([len(c) for c in conservar], device=disp)
    return x, cache, inicio, pos, torch.stack(h)


@torch.no_grad()
def generar(modelo, pc, ventana=8192, max_tokens=30000, temperatura=0.5, top_k=50, top_p=0.95, semilla=0,
            registrar=None, forzados=None, no_repetir=0):
    """pc: (B, N, 6) en el marco de entrenamiento (×1,9). Devuelve (tokens sin EOS por secuencia, si terminó con
    EOS, log-probabilidad acumulada). Con `forzados` (lista de secuencias que terminan en EOS) no muestrea: recorre
    esas secuencias y acumula su log-probabilidad sin gramática ni filtros (sirve para pruebas y para DPO).

    `no_repetir` = n > 0 prohíbe el token que completaría un n-grama ya escrito en la misma secuencia: corta los
    bucles de repetición observados en la primera generación (Lab 13, 13.4). Los n-gramas cortos se repiten con
    normalidad en BPT-Q (un vértice compartido reaparece en varios parches), por eso n debe ser grande (p. ej. 16).
    Si el bloqueo dejara una secuencia sin tokens permitidos, en ese paso no se aplica."""
    disp = pc.device
    B = pc.shape[0]
    g = torch.Generator(device=disp).manual_seed(semilla)
    gram = Gramatica(modelo.limites, modelo.vocab, disp)
    base_especial, fin_especial = modelo.limites[1], modelo.limites[2]
    contexto = modelo.conditioner.embed_pc(pc)
    tokens = [[] for _ in range(B)]
    hecho = torch.zeros(B, dtype=torch.bool, device=disp)
    ultimo = torch.full((B,), -1, dtype=torch.long, device=disp)

    logp = torch.zeros(B, device=disp)
    vistos = [dict() for _ in range(B)]  # (n-1)-grama -> tokens que ya lo siguieron
    if forzados is not None:
        max_tokens = max(len(f) for f in forzados)
    x, cache, inicio, pos, h = prellenar(modelo, contexto, [[] for _ in range(B)])
    for paso in range(max_tokens):
        logits = modelo.to_logits(h).float()
        if forzados is not None:
            t = torch.tensor([int(f[paso]) if paso < len(f) else 0 for f in forzados], device=disp)
            lp = logits.log_softmax(-1).gather(1, t[:, None]).squeeze(1)
            logp += torch.where(hecho, torch.zeros_like(lp), lp)
        else:
            logits = gram.aplicar(logits, ultimo)
            if no_repetir:
                for b in torch.nonzero(~hecho).flatten().tolist():
                    prohibidos = vistos[b].get(tuple(tokens[b][-(no_repetir - 1):]))
                    if prohibidos and len(tokens[b]) >= no_repetir - 1:
                        fila = logits[b].clone()
                        fila[list(prohibidos)] = float("-inf")
                        if torch.isfinite(fila).any():
                            logits[b] = fila
            logits = _filtrar(logits / temperatura, top_k, top_p)
            t = torch.multinomial(logits.softmax(-1), 1, generator=g).squeeze(1)
        t = torch.where(hecho, torch.zeros_like(t), t)
        es_eos = (t == modelo.eos) & ~hecho
        for b in torch.nonzero(~hecho & ~es_eos).flatten().tolist():
            if no_repetir and len(tokens[b]) >= no_repetir - 1:
                vistos[b].setdefault(tuple(tokens[b][-(no_repetir - 1):]), set()).add(int(t[b]))
            tokens[b].append(int(t[b]))
        hecho |= es_eos
        ultimo = torch.where(hecho, ultimo, gram.tipo[t])
        if bool(hecho.all()):
            break
        if x.shape[1] >= ventana + 1:  # ventana llena: continuar desde un inicio de parche
            conservar = []
            cache = h = None  # liberar la caché llena antes de construir la nueva (con 16 secuencias ocupa ~26 GB)
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            for s in tokens:
                arr = np.asarray(s)
                inicios = np.flatnonzero((arr >= base_especial) & (arr < fin_especial))
                inicios = inicios[inicios >= len(arr) - ventana // 2]
                corte = int(inicios[0]) if len(inicios) else max(0, len(arr) - ventana // 2)
                conservar.append(s[corte:])
            x, cache, inicio, pos, h = prellenar(modelo, contexto, conservar)
            if registrar:
                registrar({"evento": "ventana", "paso": paso, "contexto": [len(c) for c in conservar]})
            continue
        x = torch.cat([x, embeber(modelo, t, pos)[:, None]], 1)
        pos = pos + 1
        out, cache = modelo.decoder(x, context=contexto, seq_start_pos=inicio, cache=cache, return_hiddens=True)
        h = out[:, -1]
    return [np.asarray(s, dtype=np.int64) for s in tokens], hecho.tolist(), logp.tolist()


def a_malla(tokens, bpt_q, escala=1.9):
    """Tokens BPT-Q -> (vértices en el marco del dataset, caras, tokens ignorados)."""
    q, caras, ignorados = bpt_q.deserializar(np.append(tokens, bpt_q.EOS))
    return bpt_q.descuantizar(q) / escala, caras, ignorados


def inicio_bucle(tokens, n=32):
    """Primera posición desde la que se repite exactamente un tramo de n tokens ya escrito (o None)."""
    vistos = set()
    for i in range(len(tokens) - n + 1):
        clave = tuple(tokens[i:i + n])
        if clave in vistos:
            return i
        vistos.add(clave)
    return None
