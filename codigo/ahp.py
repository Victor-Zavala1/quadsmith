"""Pesos AHP (Saaty, 1980) para seleccionar la configuración de producción del artefacto.

La matriz de comparaciones pareadas es el juicio preliminar del investigador; debe
reemplazarse por la agregación (media geométrica) de los juicios de los expertos
consultados antes de usarla en la tesis.
"""
import numpy as np

CRITERIOS = ["Calidad topológica", "Fidelidad geométrica", "Latencia de inferencia",
             "Costo computacional (VRAM)", "Controlabilidad del presupuesto de caras"]

# a[i, j] = importancia del criterio i respecto del j (escala 1-9 de Saaty)
A = np.array([
    [1,   2,   5,   5,   3],
    [1/2, 1,   4,   4,   2],
    [1/5, 1/4, 1,   1,   1/3],
    [1/5, 1/4, 1,   1,   1/3],
    [1/3, 1/2, 3,   3,   1],
])

IA = {3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24, 7: 1.32}  # índice aleatorio de Saaty


def pesos_ahp(a):
    valores, vectores = np.linalg.eig(a)
    k = np.argmax(valores.real)
    w = np.abs(vectores[:, k].real)
    w /= w.sum()
    n = a.shape[0]
    ic = (valores[k].real - n) / (n - 1)
    return w, valores[k].real, ic, ic / IA[n]


if __name__ == "__main__":
    w, lmax, ic, rc = pesos_ahp(A)
    for c, p in zip(CRITERIOS, w):
        print(f"{c:45s} {p:.3f}")
    print(f"lambda_max = {lmax:.3f}  IC = {ic:.3f}  RC = {rc:.3f}  ({'consistente' if rc < 0.10 else 'revisar juicios'})")
