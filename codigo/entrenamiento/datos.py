"""Ventanas de entrenamiento y lotes por presupuesto de tokens.

Cada malla aporta por época ceil(L / ventana) ventanas (como en estimar_entrenamiento.py). Las
secuencias que caben en la ventana se usan completas; las más largas se cortan en una ventana
que empieza al inicio de un parche (token de bloque especial), como el entrenamiento truncado de
Meshtron. El EOS solo se añade cuando la ventana llega al final de la secuencia.

La condición es una nube de 4 096 puntos con normales muestreada en cada paso de la nube de la
entrada S2, en el mismo marco que los tokens (dataset en [-0.5, 0.5] escalado por 1,9).
"""
import math

import numpy as np
import torch

from modelo import PAD

ESCALA = 1.9


class Ventanas:
    def __init__(self, secuencias, nubes, eos, base_especial, fin_especial, ventana=8192, n_puntos=4096,
                 ruido=0.0, semilla=0):
        self.seq, self.nubes, self.eos = secuencias, nubes, eos
        self.ventana, self.n_puntos, self.ruido = ventana, n_puntos, ruido
        self.rng = np.random.default_rng(semilla)
        self.inicios = [np.flatnonzero((s >= base_especial) & (s < fin_especial)) for s in secuencias]

    def ventana_de(self, i, rng):
        s, w = self.seq[i], self.ventana
        if len(s) + 1 <= w:
            return np.append(s, self.eos)
        candidatos = self.inicios[i][self.inicios[i] <= len(s) + 1 - w // 2]
        a = int(rng.choice(candidatos)) if len(candidatos) else 0
        trozo = s[a:a + w]
        return np.append(trozo, self.eos) if a + w > len(s) else trozo

    def nube_de(self, i, rng):
        p = self.nubes[i]
        idx = rng.choice(len(p), self.n_puntos, replace=len(p) < self.n_puntos)
        pc = p[idx].astype(np.float32)
        pc[:, :3] *= ESCALA
        if self.ruido:
            pc[:, :3] += rng.normal(0, self.ruido, (len(pc), 3)).astype(np.float32)
        return pc

    def epoca(self, presupuesto, rng=None):
        """Lotes de una época: listas de índices de malla con suma de longitudes acotada por `presupuesto`."""
        rng = rng or self.rng
        items = [i for i, s in enumerate(self.seq) for _ in range(max(1, math.ceil((len(s) + 1) / self.ventana)))]
        rng.shuffle(items)
        lotes = []
        for g in range(0, len(items), 256):  # se ordena por longitud dentro de grupos para rellenar poco
            grupo = sorted(items[g:g + 256], key=lambda i: min(len(self.seq[i]) + 1, self.ventana))
            actual = []
            for i in grupo:
                largo = min(len(self.seq[i]) + 1, self.ventana)
                if actual and largo * (len(actual) + 1) > presupuesto:
                    lotes.append(actual)
                    actual = []
                actual.append(i)
            if actual:
                lotes.append(actual)
        rng.shuffle(lotes)
        return lotes

    def tensores(self, lote, rng=None):
        rng = rng or self.rng
        vent = [self.ventana_de(i, rng) for i in lote]
        # longitud redondeada a múltiplos de 256: pocas formas distintas para torch.compile
        largo = -(-max(len(v) for v in vent) // 256) * 256
        cod = np.full((len(vent), largo), PAD, dtype=np.int64)
        for k, v in enumerate(vent):
            cod[k, :len(v)] = v
        pc = np.stack([self.nube_de(i, rng) for i in lote])
        return torch.from_numpy(cod), torch.from_numpy(pc)
