"""Reexporta el lector OBJ poligonal de codigo/metricas_malla.py para los scripts del dataset."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from metricas_malla import leer_obj_poligonal, topologia, triangular  # noqa: E402,F401
