"""Rutas y parámetros compartidos del pipeline QuadSmith-Pairs (Lab 7)."""
import os

# QUADSMITH_DATOS permite apuntar al volumen de Modal (/vol/datos) sin cambiar los scripts
RAIZ = os.environ.get("QUADSMITH_DATOS") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "datos"))
META_DIR = os.path.join(RAIZ, "objaverse_meta")
GLB_DIR = os.path.join(RAIZ, "glbs")
ARTISTA_DIR = os.path.join(RAIZ, "artista_quad")   # mallas objetivo (OBJ quad-dominante)
DENSA_DIR = os.path.join(RAIZ, "entrada_s2")       # entradas densas sintéticas (OBJ)
CANDIDATOS = os.path.join(RAIZ, "candidatos.parquet")
REGISTRO = os.path.join(RAIZ, "registro_procesamiento.parquet")
PARES = os.path.join(RAIZ, "pares.parquet")

REPO = "allenai/objaverse"

# F0 licencia: solo las que permiten obras derivadas y uso comercial de la derivada
LICENCIAS_OK = {"cc0", "by", "by-sa"}
# F1 tamaño (triángulos del GLB; un quad son dos triángulos)
MIN_TRIS, MAX_TRIS = 400, 50_000
# Límite de descarga por objeto (el GLB incluye texturas que no se usan)
MAX_GLB_MB = 25
# F3 origen: términos que delatan escaneo o fotogrametría
TERMINOS_ESCANEO = ("scan", "photogrammetry", "photoscan", "lidar", "reality capture", "realitycapture",
                    "3d scan", "3dscan", "polycam", "metashape", "agisoft", "point cloud", "pointcloud", "kiri")
# F4 proporción mínima de quads recuperada
MIN_QUADS = 0.80
