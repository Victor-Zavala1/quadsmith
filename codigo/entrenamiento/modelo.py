"""Modelo QuadSmith: decodificador autorregresivo BPT-Q condicionado por la nube de puntos.

Reutiliza la arquitectura de BPT (Weng et al., 2024): codificador de nube de Michelangelo
(miche-256, 257 latentes) y decodificador x-transformers de 24 capas, d = 1 024, con atención
cruzada a los latentes. Cambia el vocabulario: BPT-Q a 9 bits (73 729 tokens, Lab 7), con
cuatro tipos de token (bloque, desplazamiento, bloque especial, desplazamiento opuesto).

Inicialización desde BPT: se copian el codificador, el decodificador, las posiciones y el token
de inicio; las embeddings de token y la capa de salida son nuevas porque el vocabulario cambió.
Requiere el repositorio de BPT en `bpt_dir` (miche y su configuración).
"""
import os
import sys

import torch
import torch.nn.functional as F
from torch import nn
from torch.utils.checkpoint import checkpoint

PAD = -1


def leer_checkpoint_bpt(ruta):
    """El checkpoint de BPT guarda objetos de deepspeed junto a los pesos; se sustituyen por vacíos."""
    import pickle
    import types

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
    pkg = torch.load(ruta, map_location="cpu", pickle_module=modulo, weights_only=False)
    return pkg["model"] if isinstance(pkg, dict) and "model" in pkg else pkg


class QuadSmith(nn.Module):
    def __init__(self, n_bloq, n_despl, bpt_dir, dim=1024, profundidad=24, cabezas=16, dim_cabeza=64,
                 max_seq_len=10000):
        super().__init__()
        sys.path.insert(0, bpt_dir)
        from x_transformers import Decoder
        cwd = os.getcwd()
        os.chdir(bpt_dir)  # miche lee su configuración con ruta relativa
        try:
            from model.miche_conditioner import PointConditioner
            self.conditioner = PointConditioner(model_name="miche-256-feature", freeze=False)
        finally:
            os.chdir(cwd)
        # límites de cada tipo de token; EOS es el último índice
        self.limites = (n_bloq, n_bloq + n_despl, 2 * n_bloq + n_despl, 2 * n_bloq + 2 * n_despl)
        self.eos = self.limites[-1]
        self.vocab = self.eos + 1
        self.token_embed = nn.Embedding(self.vocab, dim)
        self.tipo_embed = nn.Parameter(torch.randn(5, dim) * 0.02)  # bloque, despl, especial, opuesto, EOS
        self.abs_pos_emb = nn.Embedding(max_seq_len, dim)
        self.sos_token = nn.Parameter(torch.randn(dim))
        self.max_seq_len = max_seq_len
        self.decoder = Decoder(dim=dim, depth=profundidad, dim_head=dim_cabeza, heads=cabezas, attn_flash=True,
                               cross_attend=True, cross_attn_dim_context=self.conditioner.dim_latent,
                               cross_attn_num_mem_kv=4, ff_glu=True, num_mem_kv=4, attn_qk_norm=True)
        self.to_logits = nn.Linear(dim, self.vocab)
        nn.init.normal_(self.token_embed.weight, std=0.02)

    NUEVOS = ("token_embed", "tipo_embed", "to_logits")

    def cargar_bpt(self, sd):
        """Copia los pesos compatibles de un state_dict de BPT; devuelve (copiadas, omitidas)."""
        propio = self.state_dict()
        copiar, omitidas = {}, []
        for k, v in sd.items():
            if k.startswith(("decoder.", "conditioner.", "abs_pos_emb.", "sos_token")) and k in propio \
                    and propio[k].shape == v.shape:
                copiar[k] = v
            else:
                omitidas.append(k)
        # embeddings de tipo de BPT: bloque, desplazamiento, bloque especial; el opuesto parte del desplazamiento
        with torch.no_grad():
            for fila, k in ((0, "block_embed"), (1, "offset_embed"), (2, "sp_block_embed"), (3, "offset_embed")):
                if k in sd:
                    self.tipo_embed[fila].copy_(sd[k].reshape(-1).to(self.tipo_embed.dtype))
        self.load_state_dict(copiar, strict=False)
        return len(copiar), omitidas

    def grupos_parametros(self):
        nuevos, previos = [], []
        for n, p in self.named_parameters():
            (nuevos if n.startswith(self.NUEVOS) else previos).append(p)
        return nuevos, previos

    def _entrada(self, codigos):
        lim = torch.tensor(self.limites, device=codigos.device)
        c = codigos.clamp(min=0)
        tipo = torch.bucketize(c, lim, right=True)  # 0..4
        x = self.token_embed(c) + self.tipo_embed[tipo]
        x = x + self.abs_pos_emb(torch.arange(x.shape[1], device=x.device))
        sos = self.sos_token.expand(x.shape[0], 1, -1)
        return torch.cat([sos, x], 1)

    def forward(self, codigos, pc):
        """codigos: (B, L) con PAD = -1, ya con EOS si la ventana llega al final. Devuelve (pérdida, aciertos, n)."""
        # embed_pc en lugar de forward: el forward de BPT comprueba NaN con una sincronización en cada lote
        contexto = self.conditioner.embed_pc(pc)
        x = self._entrada(codigos[:, :-1])
        h = self.decoder(x, context=contexto)
        # sin indexar por máscara (obliga a sincronizar con la GPU): el relleno se ignora en la pérdida
        h, y = h.reshape(-1, h.shape[-1]), codigos.reshape(-1)
        # la capa de salida de 73 729 tokens no cabe entera en memoria: se calcula por trozos y se recalcula
        # en el paso hacia atrás en lugar de guardar los logits
        suma, aciertos = h.new_zeros((), dtype=torch.float32), torch.zeros((), device=h.device, dtype=torch.long)
        for i in range(0, len(y), self.TROZO):
            s, a = checkpoint(self._trozo, h[i:i + self.TROZO], y[i:i + self.TROZO], use_reentrant=False)
            suma, aciertos = suma + s, aciertos + a
        n = (codigos != PAD).sum()
        return suma / n.clamp(min=1), aciertos, n

    TROZO = 4096

    def _trozo(self, h, y):
        logits = self.to_logits(h).float()
        return F.cross_entropy(logits, y, ignore_index=PAD, reduction="sum"), ((logits.argmax(-1) == y) & (y != PAD)).sum()

    def compilar(self):
        """torch.compile del decodificador (24 capas), donde se lanza la mayoría de las operaciones pequeñas."""
        self.decoder = torch.compile(self.decoder, dynamic=True)
