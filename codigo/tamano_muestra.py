"""Tamaño de muestra del conjunto de prueba para comparaciones pareadas por objeto.

Se calcula con la prueba t pareada y se corrige por la eficiencia relativa
asintótica de Wilcoxon frente a t (3/pi, cota conservadora para distribuciones
no normales: 0.864). Se aplica corrección de Bonferroni para k comparaciones
del modelo propuesto contra k líneas base.
"""
import math

from statsmodels.stats.power import TTestPower

ARE_CONSERVADORA = 0.864


def n_wilcoxon(d, alfa, potencia=0.80):
    n_t = TTestPower().solve_power(effect_size=d, alpha=alfa, power=potencia, alternative="two-sided")
    return math.ceil(n_t / ARE_CONSERVADORA)


if __name__ == "__main__":
    k = 6
    print("d     alfa=0.05   alfa=0.05/6 (Bonferroni)")
    for d in (0.3, 0.5, 0.8):
        print(f"{d:<5} {n_wilcoxon(d, 0.05):<11} {n_wilcoxon(d, 0.05 / k)}")
