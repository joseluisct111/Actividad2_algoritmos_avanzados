"""Calculo de la diversidad del frente de Pareto en dos objetivos."""

from itertools import combinations
from math import hypot, isfinite


def obtener_puntos(soluciones):
    # Extraemos los objetivos y eliminamos los puntos repetidos
    puntos = set()
    for solucion in soluciones:
        d = float(solucion['distancia_total'])
        r = float(solucion['riesgo_total'])
        if not isfinite(d) or not isfinite(r) or d < 0 or r < 0:
            raise ValueError('Objetivos no validos')
        puntos.add((round(d, 9), round(r, 9)))
    return sorted(puntos)


def obtener_limites(soluciones):
    # Usamos todas las soluciones del mismo escenario
    puntos = obtener_puntos(soluciones)
    if not puntos:
        return None
    distancias, riesgos = zip(*puntos)
    return (min(distancias), max(distancias), min(riesgos), max(riesgos))


def calcular_diversidad(soluciones, limites):
    # Medimos la separacion media entre parejas de puntos
    puntos = obtener_puntos(soluciones)
    if not puntos:
        return None
    if limites is None:
        raise ValueError('Se necesitan limites comunes del escenario')
    dmin, dmax, rmin, rmax = map(float, limites)
    if not all(map(isfinite, (dmin, dmax, rmin, rmax))) or dmin > dmax or rmin > rmax:
        raise ValueError('Limites no validos')
    normalizados = []
    for d, r in puntos:
        if not (dmin - 1e-9 <= d <= dmax + 1e-9 and rmin - 1e-9 <= r <= rmax + 1e-9):
            raise ValueError('Punto fuera de los limites comunes')
        # Si un objetivo es constante, no aporta separacion
        dn = (d - dmin) / (dmax - dmin) if dmax > dmin else 0.0
        rn = (r - rmin) / (rmax - rmin) if rmax > rmin else 0.0
        normalizados.append((dn, rn))
    if len(normalizados) == 1:
        return 0.0
    suma = 0.0
    parejas = 0
    for a, b in combinations(normalizados, 2):
        suma += hypot(a[0] - b[0], a[1] - b[1])
        parejas += 1
    return suma / parejas
