import sys, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = sys.argv[1]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})

# ---------- Figura 1: corpus verificado por año y categoría ----------
corpus = {
    "Generación 3D desde imagen": [2023, 2024, 2024, 2024, 2024, 2024, 2025, 2025, 2025, 2025, 2025],
    "Mallas artista triangulares (AR)": [2020, 2023, 2024, 2024, 2024, 2024, 2025, 2025, 2025, 2025, 2025, 2025, 2025, 2025, 2026, 2026],
    "Mallas artista no AR (flujo)": [2026, 2026],
    "Quad / retopología neuronal": [2024, 2025, 2025, 2025, 2026, 2026],
    "Datasets 3D": [2022, 2023],
}
years = list(range(2020, 2027))
colors = ["#4C78A8", "#F58518", "#B279A2", "#54A24B", "#9D9D9D"]
fig, ax = plt.subplots(figsize=(7.5, 3.6), dpi=200)
bottom = [0] * len(years)
for (k, ys), c in zip(corpus.items(), colors):
    vals = [ys.count(y) for y in years]
    ax.bar(years, vals, bottom=bottom, color=c, label=k, edgecolor="white", linewidth=0.6)
    bottom = [b + v for b, v in zip(bottom, vals)]
for x, b in zip(years, bottom):
    ax.text(x, b + 0.2, str(b), ha="center", fontsize=9)
ax.set_ylabel("Estudios verificados")
ax.set_xticks(years, [str(y) if y < 2026 else "2026*" for y in years])
ax.spines[["top", "right"]].set_visible(False)
ax.legend(frameon=False, fontsize=8, loc="upper left")
ax.set_ylim(0, max(bottom) + 3)
fig.text(0.01, 0.01, "* hasta octubre de 2026. Año = primera versión en arXiv (n = 37).", fontsize=7, color="#555")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(os.path.join(OUT, "fig_corpus_por_anio.png"))
plt.close(fig)


def caja(ax, x, y, w, h, texto, color, fs=8.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=color, ec="#333", lw=0.8))
    ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center", fontsize=fs, wrap=True)


def flecha(ax, x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color="#333", lw=1))


# ---------- Figura 2: arquitectura del artefacto ----------
fig, ax = plt.subplots(figsize=(8.5, 3.4), dpi=200)
ax.set_xlim(0, 17); ax.set_ylim(0, 6.6); ax.axis("off")
caja(ax, 0.2, 3.6, 2.4, 1.6, "Texto (opcional)\n↓ modelo\ntexto-a-imagen", "#E8EEF7")
caja(ax, 0.2, 1.2, 2.4, 1.6, "Imagen de\nentrada (RGB)", "#E8EEF7")
caja(ax, 3.3, 2.2, 2.8, 2.0, "Modelo abierto\nimage-to-3D\n(TRELLIS.2,\nHunyuan3D 2.1,\nTripoSG)", "#FDEBD3", 8)
caja(ax, 6.8, 2.2, 2.3, 2.0, "Malla densa\n(10^5–10^6\ncaras, triángulos\nirregulares)", "#F6F6F6", 8)
caja(ax, 9.8, 1.0, 3.6, 4.4, "", "#E3F1E0")
ax.text(11.6, 5.05, "Modelo propuesto", ha="center", fontsize=9, weight="bold")
caja(ax, 10.0, 3.55, 3.2, 1.05, "Codificador de nube de\npuntos + normales (+ DINOv2)", "#FFFFFF", 7.5)
caja(ax, 10.0, 2.3, 3.2, 1.05, "Transformer hourglass AR\ntokenización tri/quad\n+ token de presupuesto", "#FFFFFF", 7.5)
caja(ax, 10.0, 1.15, 3.2, 0.95, "Ajuste por preferencias\ntopológicas (DPO)", "#FFFFFF", 7.5)
caja(ax, 14.1, 2.2, 2.7, 2.0, "Malla\nquad-dominante\n(500–25 000\ncaras)", "#D9EAD3", 8)
flecha(ax, 2.6, 4.4, 3.3, 3.6); flecha(ax, 2.6, 2.0, 3.3, 2.8)
flecha(ax, 6.1, 3.2, 6.8, 3.2); flecha(ax, 9.1, 3.2, 9.8, 3.2); flecha(ax, 13.4, 3.2, 14.1, 3.2)
flecha(ax, 11.6, 3.55, 11.6, 3.35); flecha(ax, 11.6, 2.3, 11.6, 2.1)
ax.text(15.45, 1.6, "→ API REST / complemento\nde Blender", ha="center", fontsize=7.5, color="#333")
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig_arquitectura_artefacto.png"))
plt.close(fig)

# ---------- Figura 3: ciclo DSR ----------
fig, ax = plt.subplots(figsize=(8.5, 2.6), dpi=200)
ax.set_xlim(0, 18); ax.set_ylim(0, 4); ax.axis("off")
pasos = ["1. Identificar\nproblema\n(Lab 1, 6)", "2. Objetivos\nde la solución\n(Lab 2, 4)", "3. Diseño y\ndesarrollo\n(Lab 7, 9)",
         "4. Demostración\n(Lab 10)", "5. Evaluación\n(Lab 8, 12, 13)", "6. Comunicación\n(Lab 14, 15)"]
for i, p in enumerate(pasos):
    caja(ax, 0.2 + i * 3.0, 1.2, 2.5, 1.8, p, "#E8EEF7" if i % 2 == 0 else "#E3F1E0", 8)
    if i < 5:
        flecha(ax, 2.7 + i * 3.0, 2.1, 3.2 + i * 3.0, 2.1)
ax.annotate("", xy=(7.45, 1.2), xytext=(13.45, 1.2), arrowprops=dict(arrowstyle="-|>", color="#B03A2E", lw=1,
            connectionstyle="arc3,rad=0.35"))
ax.text(10.45, 0.15, "iteración: los resultados de evaluación retroalimentan el diseño", ha="center", fontsize=7.5, color="#B03A2E")
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig_ciclo_dsr.png"))
plt.close(fig)

# ---------- Figura 4: flujo PRISMA (plantilla) ----------
fig, ax = plt.subplots(figsize=(7.0, 5.2), dpi=200)
ax.set_xlim(0, 12); ax.set_ylim(0, 10); ax.axis("off")
izq = [("Identificación", "Registros identificados\nScopus n = [__]  WoS n = [__]\nIEEE n = [__]  ACM n = [__]  arXiv n = [__]"),
       ("Cribado", "Registros cribados por título/resumen\nn = [__]"),
       ("Elegibilidad", "Textos completos evaluados\nn = [__]"),
       ("Inclusión", "Estudios incluidos en la síntesis\nn = 37 verificados (arXiv/actas)\n+ [__] de bases indexadas")]
der = ["Duplicados eliminados\nn = [__]", "Excluidos (fuera de tema,\nsin malla poligonal) n = [__]",
       "Excluidos con motivo\n(E1–E5) n = [__]", None]
for i, (fase, txt) in enumerate(izq):
    y = 8.0 - i * 2.4
    ax.text(0.1, y + 0.6, fase, fontsize=8.5, weight="bold", rotation=90, va="center")
    caja(ax, 0.8, y, 5.6, 1.4, txt, "#E8EEF7", 8)
    if der[i]:
        caja(ax, 7.3, y + 0.1, 4.4, 1.2, der[i], "#F6F6F6", 7.5)
        flecha(ax, 6.4, y + 0.7, 7.3, y + 0.7)
    if i < 3:
        flecha(ax, 3.6, y, 3.6, y - 1.0)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig_prisma.png"))
plt.close(fig)
print("figuras OK")
