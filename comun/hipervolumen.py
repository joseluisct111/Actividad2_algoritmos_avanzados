import math


# =====================================================
# OBTENER LOS PUNTOS DEL FRENTE EN DOS DIMENSIONES
# =====================================================

def obtener_puntos_2d(pareto):

    # Para el hipervolumen solo usamos distancia y riesgo.
    # Eliminamos los puntos repetidos en estos dos objetivos.
    puntos = set()

    for solucion in pareto:
        distancia = float(solucion['distancia_total'])
        riesgo = float(solucion['riesgo_total'])

        if not all(math.isfinite(v) and v >= 0
                   for v in (distancia, riesgo)):
            raise ValueError('Objetivos no validos')

        puntos.add((distancia, riesgo))

    return sorted(puntos)


# =====================================================
# OBTENER UNA REFERENCIA COMUN PARA EL ESCENARIO
# =====================================================

def obtener_referencia(frentes, margen=0.10):

    # Recibimos todos los frentes de todos los algoritmos
    # y replicas de un mismo escenario.
    if not math.isfinite(margen) or margen <= 0:
        raise ValueError('El margen debe ser positivo')

    puntos = [punto for frente in frentes
              for punto in obtener_puntos_2d(frente)]

    if not puntos:
        raise ValueError('No hay soluciones para obtener la referencia')

    distancia_maxima = max(p[0] for p in puntos)
    riesgo_maximo = max(p[1] for p in puntos)

    # Dejamos un margen del 10 % por defecto.
    return (distancia_maxima + margen * (distancia_maxima or 1.0),
            riesgo_maximo + margen * (riesgo_maximo or 1.0))


# =====================================================
# CALCULAR EL HIPERVOLUMEN BIDIMENSIONAL
# =====================================================

def calcular_hipervolumen(pareto, referencia):

    distancia_ref, riesgo_ref = map(float, referencia)

    if not all(math.isfinite(v) and v > 0
               for v in (distancia_ref, riesgo_ref)):
        raise ValueError('Referencia no valida')

    puntos = obtener_puntos_2d(pareto)

    # La referencia debe ser igual o peor en ambos objetivos.
    # No descartamos puntos fuera de ella silenciosamente.
    for distancia, riesgo in puntos:
        if distancia > distancia_ref or riesgo > riesgo_ref:
            raise ValueError('La referencia no cubre todos los puntos')

    hipervolumen = 0.0
    riesgo_anterior = riesgo_ref

    # Los puntos estan ordenados por distancia creciente.
    # Solo sumamos una nueva franja si mejora el riesgo.
    # Asi evitamos solapamientos y puntos dominados en 2D.
    for distancia, riesgo in puntos:
        if riesgo < riesgo_anterior:
            ancho = distancia_ref - distancia
            alto = riesgo_anterior - riesgo
            hipervolumen += ancho * alto
            riesgo_anterior = riesgo

    return hipervolumen
