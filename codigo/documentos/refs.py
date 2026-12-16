"""Base de referencias APA 7 y resolución de citas {clave} / {clave:n}."""
import os
import re
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
NS = {"a": "http://www.w3.org/2005/Atom"}

# clave -> id arXiv
ARXIV = {
    "polygen": "2002.10880", "meshgpt": "2311.15475", "meshanything": "2406.10163", "meshanythingv2": "2408.02555",
    "bpt": "2411.07025", "meshtron": "2412.09548", "nautilus": "2501.14317", "treemeshgpt": "2503.11629",
    "deepmesh": "2503.15265", "meshrft": "2505.16761", "silksong": "2507.02477", "fastmesh": "2508.19188",
    "rawobs": "2509.12501", "meshmosaic": "2509.19995", "hifimesh": "2601.21314", "face": "2603.01515",
    "meshflow": "2606.04621", "polyflow": "2606.30673", "quadgpt": "2509.21420", "qmagic": "2610.19777",
    "quadlink": "2605.16813", "point2quad": "2504.19545", "neurcross": "2405.13745", "crossgen": "2506.07020",
    "trellis": "2412.01506", "trellis2": "2512.14692", "hunyuan20": "2501.12202", "hunyuan21": "2506.15442",
    "triposg": "2502.06608", "triposr": "2403.02151", "step1x": "2505.07747", "instantmesh": "2404.07191",
    "sf3d": "2408.00653", "lrm": "2311.04400", "clay": "2406.13897", "objaverse": "2212.08051",
    "objaversexl": "2307.05663",
}

# Publicaciones con versión arbitrada verificada: (año, fuente APA)
VENUE = {
    "polygen": (2020, "En Proceedings of the 37th International Conference on Machine Learning (PMLR 119, pp. 7220–7229)."),
    "meshgpt": (2024, "En Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR) (pp. 19615–19625)."),
    "meshanything": (2025, "En International Conference on Learning Representations (ICLR 2025)."),
    "meshanythingv2": (2025, "En Proceedings of the IEEE/CVF International Conference on Computer Vision (ICCV)."),
    "bpt": (2025, "En Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR) (pp. 11093–11103)."),
    "treemeshgpt": (2025, "En Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)."),
    "deepmesh": (2025, "En Proceedings of the IEEE/CVF International Conference on Computer Vision (ICCV)."),
    "quadgpt": (2026, "En International Conference on Learning Representations (ICLR 2026)."),
    "trellis": (2025, "En Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)."),
    "lrm": (2024, "En International Conference on Learning Representations (ICLR 2024)."),
    "objaverse": (2023, "En Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR) (pp. 13142–13153)."),
    "objaversexl": (2023, "En Advances in Neural Information Processing Systems 36 (NeurIPS 2023)."),
    "point2quad": (2025, "IEEE Transactions on Circuits and Systems for Video Technology. https://doi.org/10.1109/TCSVT.2025.3556130"),
}

# Referencias no arXiv: clave -> (autores APA, año, resto, cita corta)
MANUAL = {
    "instantmeshes": ("Jakob, W., Tarini, M., Panozzo, D., & Sorkine-Hornung, O.", 2015,
                      "Instant field-aligned meshes. ACM Transactions on Graphics, 34(6), Artículo 189. https://doi.org/10.1145/2816795.2818078", "Jakob et al."),
    "quadriflow": ("Huang, J., Zhou, Y., Nießner, M., Shewchuk, J. R., & Guibas, L. J.", 2018,
                   "QuadriFlow: A scalable and robust method for quadrangulation. Computer Graphics Forum, 37(5), 147–160. https://doi.org/10.1111/cgf.13498", "Huang et al."),
    "quadwild": ("Pietroni, N., Nuvoli, S., Alderighi, T., Cignoni, P., & Tarini, M.", 2021,
                 "Reliable feature-line driven quad-remeshing. ACM Transactions on Graphics, 40(4), Artículo 155. https://doi.org/10.1145/3450626.3459941", "Pietroni et al."),
    "bommes2013": ("Bommes, D., Lévy, B., Pietroni, N., Puppo, E., Silva, C., Tarini, M., & Zorin, D.", 2013,
                   "Quad-mesh generation and processing: A survey. Computer Graphics Forum, 32(6), 51–76. https://doi.org/10.1111/cgf.12014", "Bommes et al."),
    "miq": ("Bommes, D., Zimmer, H., & Kobbelt, L.", 2009,
            "Mixed-integer quadrangulation. ACM Transactions on Graphics, 28(3), Artículo 77. https://doi.org/10.1145/1531326.1531383", "Bommes et al."),
    "qem": ("Garland, M., & Heckbert, P. S.", 1997,
            "Surface simplification using quadric error metrics. En Proceedings of the 24th Annual Conference on Computer Graphics and Interactive Techniques (SIGGRAPH '97) (pp. 209–216). https://doi.org/10.1145/258734.258849", "Garland y Heckbert"),
    "marchingcubes": ("Lorensen, W. E., & Cline, H. E.", 1987,
                      "Marching cubes: A high resolution 3D surface construction algorithm. ACM SIGGRAPH Computer Graphics, 21(4), 163–169. https://doi.org/10.1145/37402.37422", "Lorensen y Cline"),
    "botsch": ("Botsch, M., Kobbelt, L., Pauly, M., Alliez, P., & Lévy, B.", 2010,
               "Polygon mesh processing. A K Peters/CRC Press.", "Botsch et al."),
    "vaswani": ("Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, Ł., & Polosukhin, I.", 2017,
                "Attention is all you need. En Advances in Neural Information Processing Systems 30 (pp. 5998–6008).", "Vaswani et al."),
    "dpo": ("Rafailov, R., Sharma, A., Mitchell, E., Ermon, S., Manning, C. D., & Finn, C.", 2023,
            "Direct preference optimization: Your language model is secretly a reward model. En Advances in Neural Information Processing Systems 36 (NeurIPS 2023).", "Rafailov et al."),
    "lora": ("Hu, E. J., Shen, Y., Wallis, P., Allen-Zhu, Z., Li, Y., Wang, S., Wang, L., & Chen, W.", 2022,
             "LoRA: Low-rank adaptation of large language models. En International Conference on Learning Representations (ICLR 2022).", "Hu et al."),
    "hourglass": ("Nawrot, P., Tworkowski, S., Tyrolski, M., Kaiser, Ł., Wu, Y., Szegedy, C., & Michalewski, H.", 2022,
                  "Hierarchical transformers are more efficient language models. En Findings of the Association for Computational Linguistics: NAACL 2022 (pp. 1559–1571). https://doi.org/10.18653/v1/2022.findings-naacl.117", "Nawrot et al."),
    "dinov2": ("Oquab, M., Darcet, T., Moutakanni, T., Vo, H., Szafraniec, M., Khalidov, V., Fernandez, P., Haziza, D., Massa, F., El-Nouby, A., Assran, M., Ballas, N., Galuba, W., Howes, R., Huang, P.-Y., Li, S.-W., Misra, I., Rabbat, M., Sharma, V., … Bojanowski, P.", 2024,
               "DINOv2: Learning robust visual features without supervision. Transactions on Machine Learning Research.", "Oquab et al."),
    "vecset": ("Zhang, B., Tang, J., Nießner, M., & Wonka, P.", 2023,
               "3DShape2VecSet: A 3D shape representation for neural fields and generative diffusion models. ACM Transactions on Graphics, 42(4), Artículo 92. https://doi.org/10.1145/3592442", "Zhang et al."),
    "flowmatching": ("Lipman, Y., Chen, R. T. Q., Ben-Hamu, H., Nickel, M., & Le, M.", 2023,
                     "Flow matching for generative modeling. En International Conference on Learning Representations (ICLR 2023).", "Lipman et al."),
    "ddpm": ("Ho, J., Jain, A., & Abbeel, P.", 2020,
             "Denoising diffusion probabilistic models. En Advances in Neural Information Processing Systems 33 (pp. 6840–6851).", "Ho et al."),
    "hevner": ("Hevner, A. R., March, S. T., Park, J., & Ram, S.", 2004,
               "Design science in information systems research. MIS Quarterly, 28(1), 75–105. https://doi.org/10.2307/25148625", "Hevner et al."),
    "peffers": ("Peffers, K., Tuunanen, T., Rothenberger, M. A., & Chatterjee, S.", 2007,
                "A design science research methodology for information systems research. Journal of Management Information Systems, 24(3), 45–77. https://doi.org/10.2753/MIS0742-1222240302", "Peffers et al."),
    "gregor": ("Gregor, S., & Hevner, A. R.", 2013,
               "Positioning and presenting design science research for maximum impact. MIS Quarterly, 37(2), 337–355. https://doi.org/10.25300/MISQ/2013/37.2.01", "Gregor y Hevner"),
    "gregorjones": ("Gregor, S., & Jones, D.", 2007,
                    "The anatomy of a design theory. Journal of the Association for Information Systems, 8(5), 312–335. https://doi.org/10.17705/1jais.00129", "Gregor y Jones"),
    # verificado en Crossref (DOI 10.1057/ejis.2014.36) el 2 de diciembre de 2026
    "venable": ("Venable, J., Pries-Heje, J., & Baskerville, R.", 2016,
                "FEDS: A framework for evaluation in design science research. European Journal of Information Systems, 25(1), 77–89. https://doi.org/10.1057/ejis.2014.36", "Venable et al."),
    "simon": ("Simon, H. A.", 1996, "The sciences of the artificial (3.ª ed.). MIT Press.", "Simon"),
    "popper": ("Popper, K. R.", 1959, "The logic of scientific discovery. Hutchinson.", "Popper"),
    "prisma": ("Page, M. J., McKenzie, J. E., Bossuyt, P. M., Boutron, I., Hoffmann, T. C., Mulrow, C. D., Shamseer, L., Tetzlaff, J. M., Akl, E. A., Brennan, S. E., Chou, R., Glanville, J., Grimshaw, J. M., Hróbjartsson, A., Lalu, M. M., Li, T., Loder, E. W., Mayo-Wilson, E., McDonald, S., … Moher, D.", 2021,
               "The PRISMA 2020 statement: An updated guideline for reporting systematic reviews. BMJ, 372, n71. https://doi.org/10.1136/bmj.n71", "Page et al."),
    "kitchenham": ("Kitchenham, B., & Charters, S.", 2007,
                   "Guidelines for performing systematic literature reviews in software engineering (EBSE Technical Report EBSE-2007-01). Keele University y Durham University.", "Kitchenham y Charters"),
    "datasheets": ("Gebru, T., Morgenstern, J., Vecchione, B., Vaughan, J. W., Wallach, H., Daumé III, H., & Crawford, K.", 2021,
                   "Datasheets for datasets. Communications of the ACM, 64(12), 86–92. https://doi.org/10.1145/3458723", "Gebru et al."),
    "modelcards": ("Mitchell, M., Wu, S., Zaldivar, A., Barnes, P., Vasserman, L., Hutchinson, B., Spitzer, E., Raji, I. D., & Gebru, T.", 2019,
                   "Model cards for model reporting. En Proceedings of the Conference on Fairness, Accountability, and Transparency (FAT* '19) (pp. 220–229). https://doi.org/10.1145/3287560.3287596", "Mitchell et al."),
    "fair": ("Wilkinson, M. D., Dumontier, M., Aalbersberg, I. J., Appleton, G., Axton, M., Baak, A., Blomberg, N., Boiten, J.-W., da Silva Santos, L. B., Bourne, P. E., Bouwman, J., Brookes, A. J., Clark, T., Crosas, M., Dillo, I., Dumon, O., Edmunds, S., Evelo, C. T., Finkers, R., … Mons, B.", 2016,
             "The FAIR guiding principles for scientific data management and stewardship. Scientific Data, 3, 160018. https://doi.org/10.1038/sdata.2016.18", "Wilkinson et al."),
    "demsar": ("Demšar, J.", 2006, "Statistical comparisons of classifiers over multiple data sets. Journal of Machine Learning Research, 7, 1–30.", "Demšar"),
    "wilcoxon": ("Wilcoxon, F.", 1945, "Individual comparisons by ranking methods. Biometrics Bulletin, 1(6), 80–83. https://doi.org/10.2307/3001968", "Wilcoxon"),
    "friedman": ("Friedman, M.", 1937, "The use of ranks to avoid the assumption of normality implicit in the analysis of variance. Journal of the American Statistical Association, 32(200), 675–701. https://doi.org/10.1080/01621459.1937.10503522", "Friedman"),
    "holm": ("Holm, S.", 1979, "A simple sequentially rejective multiple test procedure. Scandinavian Journal of Statistics, 6(2), 65–70.", "Holm"),
    "shapiro": ("Shapiro, S. S., & Wilk, M. B.", 1965, "An analysis of variance test for normality (complete samples). Biometrika, 52(3–4), 591–611. https://doi.org/10.1093/biomet/52.3-4.591", "Shapiro y Wilk"),
    "bootstrap": ("Efron, B., & Tibshirani, R. J.", 1993, "An introduction to the bootstrap. Chapman & Hall/CRC.", "Efron y Tibshirani"),
    "cliff": ("Cliff, N.", 1993, "Dominance statistics: Ordinal analyses to answer ordinal questions. Psychological Bulletin, 114(3), 494–509. https://doi.org/10.1037/0033-2909.114.3.494", "Cliff"),
    "krippendorff": ("Krippendorff, K.", 2018, "Content analysis: An introduction to its methodology (4.ª ed.). SAGE.", "Krippendorff"),
    "saaty": ("Saaty, T. L.", 1980, "The analytic hierarchy process. McGraw-Hill.", "Saaty"),
    "toys4k": ("Stojanov, S., Thai, A., & Rehg, J. M.", 2021,
               "Using shape to categorize: Low-shot learning with an explicit shape bias. En Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR) (pp. 1798–1808).", "Stojanov et al."),
    "gso": ("Downs, L., Francis, A., Koenig, N., Kinman, B., Hickman, R., Reymann, K., McHugh, T. B., & Vanhoucke, V.", 2022,
            "Google Scanned Objects: A high-quality dataset of 3D scanned household items. En 2022 International Conference on Robotics and Automation (ICRA) (pp. 2553–2560). https://doi.org/10.1109/ICRA46639.2022.9811809", "Downs et al."),
    "shapenet": ("Chang, A. X., Funkhouser, T., Guibas, L., Hanrahan, P., Huang, Q., Li, Z., Savarese, S., Savva, M., Song, S., Su, H., Xiao, J., Yi, L., & Yu, F.", 2015,
                 "ShapeNet: An information-rich 3D model repository. arXiv. https://doi.org/10.48550/arXiv.1512.03012", "Chang et al."),
    "abo": ("Collins, J., Goel, S., Deng, K., Luthra, A., Xu, L., Gundogdu, E., Zhang, X., Yago Vicente, T. F., Dideriksen, T., Arora, H., Guillaumin, M., & Malik, J.", 2022,
            "ABO: Dataset and benchmarks for real-world 3D object understanding. En Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR) (pp. 21126–21136).", "Collins et al."),
    "thingi10k": ("Zhou, Q., & Jacobson, A.", 2016, "Thingi10K: A dataset of 10,000 3D-printing models. arXiv. https://doi.org/10.48550/arXiv.1605.04797", "Zhou y Jacobson"),
    # arXiv 2607.10623 (v2, 20 jul 2026); autores en el orden de arXiv, verificado el 4 de noviembre de 2026
    "lato2": ("Long, H., Zhao, T., Lin, J., Zhang, Y., Guo, H., Liang, R., Xu, J., Hladký, J., Nießner, M., Hu, Y., & Yang, W.", 2026,
              "LATO.2: Factorized 3D Mesh Generation with Vertex and Topology Flow. arXiv. https://doi.org/10.48550/arXiv.2607.10623", "Long et al."),
    # herramientas de retopología en uso (verificadas el 5 de noviembre de 2026)
    "bimdf": ("Heistermann, M., Warnett, J., & Bommes, D.", 2023,
              "Min-Deviation-Flow in bi-directed graphs for T-mesh quantization. ACM Transactions on Graphics, 42(4). https://doi.org/10.1145/3592437", "Heistermann et al."),
    "blenderremesh": ("Blender Documentation Team.", 2021,
                      "Remesh. En Blender 3.0 Reference Manual. Recuperado el 5 de noviembre de 2026, de https://docs.blender.org/manual/es/3.0/sculpt_paint/sculpting/tool_settings/remesh.html", "Blender Documentation Team"),
    "qremeshify": ("Ksami.", "s. f.", "QRemeshify [Software, complemento de Blender]. GitHub. https://github.com/Ksami/QRemeshify", "Ksami"),
    "quadremesher": ("Exoside.", "s. f.", "Quad Remesher [Software]. Recuperado el 5 de noviembre de 2026, de https://exoside.com/", "Exoside"),
    "zremesher": ("Maxon.", "s. f.", "ZRemesher [Documentación de ZBrush]. Recuperado el 5 de noviembre de 2026, de https://help.maxon.net/zbp/en-us/Content/html/4_palettes_tool-3-geometry-zremesher.html", "Maxon"),
    "tripodocs": ("Tripo AI.", 2026, "Tripo v3.1 [Documentación para desarrolladores]. Recuperado el 1 de noviembre de 2026, de https://developers.tripo3d.com/en/models/v3-1", "Tripo AI"),
    "digitalproduction": ("Digital Production.", 2026, "Tripo P2.0: Put quad mesh generation to the test [Reseña técnica, 29 de septiembre]. https://digitalproduction.com/2026/09/29/tripo-p2-0-put-quad-mesh-generation-to-the-test/", "Digital Production"),
    "polygennews": ("AI News.", 2025, "Tencent Hunyuan3D-PolyGen: A model for 'art-grade' 3D assets [Nota de prensa]. https://www.artificialintelligence-news.com/news/tencent-hunyuan3d-polygen-a-model-for-art-grade-3d-assets/", "AI News"),
}


def _iniciales(nombres):
    partes = []
    for p in nombres.split():
        if "-" in p:
            partes.append("-".join(s[0].upper() + "." for s in p.split("-") if s))
        elif p.endswith(".") and len(p) <= 3:
            partes.append(p)
        else:
            partes.append(p[0].upper() + ".")
    return " ".join(partes)


def _apa_autor(nombre):
    if nombre.startswith("Team "):
        return "Tencent Hunyuan3D Team", True
    tokens = nombre.split()
    apellido = tokens[-1]
    apellido = apellido[0].upper() + apellido[1:]
    return f"{apellido}, {_iniciales(' '.join(tokens[:-1]))}", False


def _lista_apa(autores):
    if len(autores) == 1:
        return autores[0]
    if len(autores) <= 20:
        return ", ".join(autores[:-1]) + ", & " + autores[-1]
    return ", ".join(autores[:19]) + ", … " + autores[-1]


def _cargar_arxiv():
    raiz = ET.parse(os.path.join(HERE, "arx.xml")).getroot()
    datos = {}
    for e in raiz.findall("a:entry", NS):
        aid = e.find("a:id", NS).text.split("/")[-1].split("v")[0]
        datos[aid] = {
            "titulo": " ".join(e.find("a:title", NS).text.split()),
            "autores": [a.find("a:name", NS).text for a in e.findall("a:author", NS)],
            "anio": int(e.find("a:published", NS).text[:4]),
        }
    return datos


def construir():
    ax = _cargar_arxiv()
    base = {}
    for clave, aid in ARXIV.items():
        d = ax[aid]
        apa, grupo = zip(*[_apa_autor(n) for n in d["autores"]])
        if grupo[0]:  # autor corporativo: Hunyuan3D 2.1
            apa = ("Tencent Hunyuan3D Team.",)
        anio, fuente = VENUE.get(clave, (d["anio"], f"arXiv. https://doi.org/10.48550/arXiv.{aid}"))
        if clave in VENUE and not fuente.startswith("IEEE"):
            fuente = f"{fuente} https://doi.org/10.48550/arXiv.{aid}"
        apellido = apa[0].split(",")[0].rstrip(".")
        n = len(apa)
        corta = apellido if n == 1 else (f"{apellido} y {apa[1].split(',')[0]}" if n == 2 else f"{apellido} et al.")
        base[clave] = {"autores": _lista_apa(list(apa)), "anio": anio, "resto": f"{d['titulo']}. {fuente}", "corta": corta}
    for clave, (aut, anio, resto, corta) in MANUAL.items():
        base[clave] = {"autores": aut, "anio": anio, "resto": resto, "corta": corta}
    # desambiguación a/b para misma cita corta y año
    grupos = {}
    for k, r in base.items():
        grupos.setdefault((r["corta"], r["anio"]), []).append(k)
    for (_, _), ks in grupos.items():
        if len(ks) > 1:
            for letra, k in zip("abcdef", sorted(ks, key=lambda k: base[k]["resto"].lower())):
                base[k]["sufijo"] = letra
    for r in base.values():
        r["anio_txt"] = f"{r['anio']}{r.get('sufijo', '')}"
        r["apa"] = f"{r['autores']} ({r['anio_txt']}). {r['resto']}"
    return base


BASE = construir()
NARRATIVA = re.compile(r"\{([a-z0-9]+):n\}")
# {a}; {b}; {c} consecutivas se agrupan en un solo paréntesis APA: (A, 2020; B, 2021)
GRUPO = re.compile(r"\{[a-z0-9]+\}(?:\s*;\s*\{[a-z0-9]+\})*")
CLAVE = re.compile(r"\{([a-z0-9]+)\}")


def _ref(k, usadas):
    if k not in BASE:
        raise KeyError(f"cita desconocida: {k}")
    usadas.add(k)
    return BASE[k]


def resolver(texto, usadas):
    def narrativa(m):
        r = _ref(m.group(1), usadas)
        return f"{r['corta']} ({r['anio_txt']})"

    def grupo(m):
        partes = []
        for k in CLAVE.findall(m.group(0)):
            r = _ref(k, usadas)
            partes.append(f"{r['corta']}, {r['anio_txt']}")
        return "(" + "; ".join(partes) + ")"

    return GRUPO.sub(grupo, NARRATIVA.sub(narrativa, texto))


def lista_referencias(usadas):
    def orden(k):
        r = BASE[k]
        return (r["autores"].lower(), r["anio_txt"])
    return [BASE[k]["apa"] for k in sorted(usadas, key=orden)]


if __name__ == "__main__":
    for k in sorted(BASE):
        print(k, "|", BASE[k]["corta"], BASE[k]["anio_txt"], "|", BASE[k]["apa"][:150])
