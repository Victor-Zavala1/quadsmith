"""BPT-Q: tokenización por bloques y parches extendida a mallas quad-dominantes.

Parte de Blocked and Patchified Tokenization (BPT; Weng et al., 2024): las coordenadas se
cuantizan y cada vértice se escribe como (bloque, desplazamiento); el bloque se omite si no
cambia. BPT usa 7 bits con una grilla 8^3 x 16^3; aquí la resolución es configurable
(`configurar`) y por defecto es de 9 bits con bloques 16^3 y desplazamientos 32^3, porque a 7 bits
se pierde una mediana de 24 % de las caras del dataset (Lab 7). Las caras se agrupan en parches alrededor de
un vértice central y se escribe el centro seguido del anillo de vecinos.

Extensión para quads: en un parche, una cara triangular aporta un vértice nuevo al anillo y
un quad aporta dos (el opuesto al centro y el siguiente vecino). El vértice opuesto se marca
con un rango propio de tokens de desplazamiento, de modo que la marca no alarga la secuencia.

Vocabulario, con B = bloques y D = desplazamientos por eje:
    [0, B^3)                    bloque
    [B^3, B^3+D^3)              desplazamiento de vértice del anillo o centro
    [B^3+D^3, 2B^3+D^3)         bloque que inicia un parche (bloque especial de BPT)
    [2B^3+D^3, 2B^3+2D^3)       desplazamiento de vértice opuesto de un quad (nuevo)
    2B^3+2D^3                   fin de secuencia
Con 7 bits y 8^3 x 16^3 son 9 217 tokens y los primeros 5 120 coinciden con BPT; con 9 bits y
16^3 x 32^3 son 73 729 tokens.
"""
import numpy as np


def configurar(bits=9, despl=32):
    """Fija la resolución: 2^bits niveles por eje, `despl` desplazamientos por eje dentro de cada bloque."""
    global BITS, NIVELES, BLOQUE, DESPL, N_BLOQ, N_DESPL, BASE_DESPL, BASE_ESPECIAL, BASE_OPUESTO, EOS, VOCAB
    assert 2 ** bits % despl == 0
    BITS, NIVELES, DESPL = bits, 2 ** bits, despl
    BLOQUE = NIVELES // DESPL
    N_BLOQ, N_DESPL = BLOQUE ** 3, DESPL ** 3
    BASE_DESPL = N_BLOQ
    BASE_ESPECIAL = N_BLOQ + N_DESPL
    BASE_OPUESTO = BASE_ESPECIAL + N_BLOQ
    EOS = BASE_OPUESTO + N_DESPL
    VOCAB = EOS + 1


configurar()


def cuantizar(v, rango=(-1.0, 1.0)):
    lo, hi = rango
    t = (np.asarray(v, dtype=np.float64) - lo) / (hi - lo) * NIVELES - 0.5
    return np.clip(np.round(t), 0, NIVELES - 1).astype(np.int64)


def descuantizar(q, rango=(-1.0, 1.0)):
    lo, hi = rango
    return (np.asarray(q, dtype=np.float64) + 0.5) / NIVELES * (hi - lo) + lo


def preparar(vertices, caras):
    """Cuantiza, fusiona vértices repetidos y ordena vértices y caras como BPT.

    `vertices` debe estar en [-1, 1] y se cuantiza a 2^BITS niveles. Devuelve (q Nx3 enteros, caras como listas) y cuántas
    caras se degeneraron por la cuantización (un quad con dos vértices fusionados pasa a triángulo).
    """
    q = cuantizar(vertices)
    q, inv = np.unique(q, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    # orden por bloque grueso (4^3 bloques) y luego z, y, x, como quantize_process_mesh de BPT
    g = NIVELES // 4
    bloque = (q[:, 2] // g) * 16 + (q[:, 1] // g) * 4 + (q[:, 0] // g)
    orden = np.lexsort((q[:, 0], q[:, 1], q[:, 2], bloque))
    rango = np.empty_like(orden)
    rango[orden] = np.arange(len(orden))
    q = q[orden]
    nuevas, degeneradas = [], 0
    for c in caras:
        c = [int(rango[inv[i]]) for i in c]
        limpia = [x for k, x in enumerate(c) if x != c[k - 1]]  # quita repetidos consecutivos (cíclico)
        if len(limpia) != len(c):
            degeneradas += 1
        if len(limpia) < 3 or len(set(limpia)) != len(limpia):
            continue
        k = int(np.argmin(limpia))
        nuevas.append(limpia[k:] + limpia[:k])  # empieza en el menor índice sin cambiar la orientación
    nuevas.sort(key=lambda c: tuple(sorted(c)))
    usados = np.unique(np.concatenate([np.asarray(c) for c in nuevas])) if nuevas else np.array([], int)
    reindice = -np.ones(len(q), dtype=np.int64)
    reindice[usados] = np.arange(len(usados))
    return q[usados], [[int(reindice[x]) for x in c] for c in nuevas], degeneradas


def _parches(n_vertices, caras):
    """Agrupa las caras en parches (centro, anillo) recorriendo el abanico de cada centro."""
    caras_de = [[] for _ in range(n_vertices)]
    for fi, c in enumerate(caras):
        for x in c:
            caras_de[x].append(fi)
    restantes = np.array([len(l) for l in caras_de])
    visitada = np.zeros(len(caras), dtype=bool)
    parches = []
    f0 = 0
    while f0 < len(caras):
        if visitada[f0]:
            f0 += 1
            continue
        # el recorrido puede cubrir otro tramo del abanico; se repite hasta visitar f0
        c0 = caras[f0]
        centro = c0[int(np.argmax(restantes[c0]))]
        # cada cara del abanico: sus dos vecinos del centro (u < v), el opuesto si es quad y su índice
        abanico = []
        for fi in caras_de[centro]:
            if visitada[fi]:
                continue
            c = caras[fi]
            k = c.index(centro)
            sig, ant = c[(k + 1) % len(c)], c[k - 1]
            op = c[(k + 2) % 4] if len(c) == 4 else None
            u, v = sorted((sig, ant))
            abanico.append((u, v, fi, sig, op))
        abanico.sort()
        cuenta = {}
        for u, v, *_ in abanico:
            cuenta[u] = cuenta.get(u, 0) + 1
            cuenta[v] = cuenta.get(v, 0) + 1
        extremos = [x for x, n in cuenta.items() if n == 1]
        x = min(extremos) if extremos else abanico[0][0]
        anillo, usadas, orient = [(x, False)], [], None
        while True:
            for u, v, fi, sig, op in abanico:
                if fi not in usadas and x in (u, v):
                    y = v if x == u else u
                    if orient is None:
                        orient = x == sig  # positivo: (centro, x, ..., y) sigue el orden cíclico de la cara
                    if op is not None:
                        anillo.append((op, True))
                    anillo.append((y, False))
                    usadas.append(fi)
                    x = y
                    break
            else:
                break
            if len(usadas) == len(abanico):
                break
        if not orient:
            anillo = anillo[::-1]
        for fi in usadas:
            visitada[fi] = True
            for z in caras[fi]:
                restantes[z] -= 1
        parches.append((centro, anillo))
    return parches


def serializar(q, caras):
    """Convierte una malla preparada (ver `preparar`) en la secuencia de tokens BPT-Q (sin EOS)."""
    tokens, bloque_actual = [], None
    for n_parche, (centro, anillo) in enumerate(_parches(len(q), caras)):
        for k, (vid, opuesto) in enumerate([(centro, False)] + anillo):
            p = q[vid]
            b = int((p[0] // DESPL) * BLOQUE ** 2 + (p[1] // DESPL) * BLOQUE + p[2] // DESPL)
            d = int((p[0] % DESPL) * DESPL ** 2 + (p[1] % DESPL) * DESPL + p[2] % DESPL)
            if k == 0 and n_parche > 0:
                tokens.append(BASE_ESPECIAL + b)      # inicio de parche (siempre lleva bloque)
            elif b != bloque_actual:
                tokens.append(b)
            bloque_actual = b
            tokens.append((BASE_OPUESTO if opuesto else BASE_DESPL) + d)
    return np.asarray(tokens, dtype=np.int64)


def _coordenada(b, d):
    bx, by, bz = b // BLOQUE ** 2, (b // BLOQUE) % BLOQUE, b % BLOQUE
    dx, dy, dz = d // DESPL ** 2, (d // DESPL) % DESPL, d % DESPL
    return (bx * DESPL + dx, by * DESPL + dy, bz * DESPL + dz)


def deserializar(tokens):
    """Reconstruye (q Nx3 enteros, caras) desde tokens. Tolera secuencias generadas mal formadas:
    descarta lo que no forma caras válidas y devuelve cuántos tokens se ignoraron."""
    parches, actual, bloque, ignorados = [], [], None, 0
    for t in np.asarray(tokens).tolist():
        if t == EOS:
            break
        if BASE_ESPECIAL <= t < BASE_OPUESTO:
            if actual:
                parches.append(actual)
            actual, bloque = [], t - BASE_ESPECIAL
        elif 0 <= t < N_BLOQ:
            bloque = t
        elif bloque is not None and BASE_DESPL <= t < BASE_ESPECIAL:
            actual.append((_coordenada(bloque, t - BASE_DESPL), False))
        elif bloque is not None and BASE_OPUESTO <= t < EOS:
            actual.append((_coordenada(bloque, t - BASE_OPUESTO), True))
        else:
            ignorados += 1
    if actual:
        parches.append(actual)

    indice, caras = {}, []

    def vid(p):
        return indice.setdefault(p, len(indice))

    for parche in parches:
        if len(parche) < 3 or parche[0][1]:
            ignorados += len(parche)
            continue
        centro, anillo = parche[0][0], parche[1:]
        if anillo[0][1]:
            ignorados += 1
            anillo = anillo[1:]
        k = 0
        while k + 1 < len(anillo):
            a = anillo[k][0]
            if anillo[k + 1][1]:  # quad: a, opuesto, b
                if k + 2 >= len(anillo) or anillo[k + 2][1]:
                    ignorados += 1
                    k += 1
                    continue
                cara, k = [centro, a, anillo[k + 1][0], anillo[k + 2][0]], k + 2
            else:
                cara, k = [centro, a, anillo[k + 1][0]], k + 1
            if len(set(cara)) == len(cara):
                caras.append([vid(p) for p in cara])
    q = np.array(sorted(indice, key=indice.get), dtype=np.int64).reshape(-1, 3)
    return q, caras, ignorados


def perdida_cuantizacion(vertices, caras, bits):
    """Proporción de caras que desaparecen al cuantizar a `bits` (vértices fusionados o caras repetidas)."""
    t = (np.asarray(vertices, dtype=np.float64) + 1.0) / 2.0 * 2 ** bits - 0.5
    q = np.clip(np.round(t), 0, 2 ** bits - 1).astype(np.int64)
    _, inv = np.unique(q, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    vivas = set()
    for c in caras:
        c = [int(inv[i]) for i in c]
        limpia = [x for k, x in enumerate(c) if x != c[k - 1]]
        if len(limpia) >= 3 and len(set(limpia)) == len(limpia):
            vivas.add(tuple(sorted(limpia)))
    return 1.0 - len(vivas) / max(len(caras), 1)


def a_bpt(vertices, caras_tri):
    """Malla triangular en el formato que espera BPT original (trimesh sin reprocesar)."""
    import trimesh
    return trimesh.Trimesh(vertices=vertices, faces=np.asarray(caras_tri), process=False)


def caras_canonicas(caras):
    """Conjunto de caras invariante a rotación cíclica, para comparar mallas."""
    out = set()
    for c in caras:
        k = int(np.argmin(c))
        out.add(tuple(c[k:] + c[:k]))
    return out
