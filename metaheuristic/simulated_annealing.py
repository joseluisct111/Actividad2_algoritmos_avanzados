from time import perf_counter
import random
import math

from comun.conocer_rutas import evaluar_ruta
from comun.pareto import actualizar_pareto

from geo_heuristic.heuristica_geometrica import (
    heuristica_geometrica
)


# =====================================================
# OBTENER UNA SOLUCION INICIAL
# =====================================================

def obtener_solucion_inicial(
    G, intentos=500, semilla=42
):

    # Utilizamos nuestra heuristica geometrica
    # para obtener una primera ruta factible
    resultado = heuristica_geometrica(
        G,
        intentos=intentos,
        semilla=semilla
    )

    if not resultado["factible"]:

        return None

    return resultado["mejor_ruta"]


# =====================================================
# COMPROBAR LAS CONEXIONES DE UNA RUTA
# =====================================================

def comprobar_conexiones(G, ruta):

    # Comprobamos que todos los desplazamientos
    # estan permitidos en nuestro grafo
    for origen, destino in zip(ruta, ruta[1:]):

        if not G.has_edge(origen, destino):

            return False

    return True


# =====================================================
# GENERAR LAS POSIBLES MODIFICACIONES
# =====================================================

def generar_candidatos(
    G, ruta, maximo_recargas=None
):

    candidatos = []

    rutas_comprobadas = {tuple(ruta)}

    descartes_geometricos = 0

    estaciones_recarga = sorted(
        G.graph["estaciones_recarga"]
    )

    posiciones = range(1, len(ruta) - 1)

    numero_recargas = sum(
        nodo in estaciones_recarga
        for nodo in ruta
    )


    # =================================================
    # GUARDAR UN CANDIDATO
    # =================================================

    def guardar_candidato(nueva_ruta, operacion):

        nonlocal descartes_geometricos

        clave = tuple(nueva_ruta)

        # Evitamos comprobar varias veces
        # la misma ruta
        if clave in rutas_comprobadas:

            return

        rutas_comprobadas.add(clave)

        # Comprobamos que los desplazamientos
        # respetan las zonas no-fly
        if not comprobar_conexiones(G, nueva_ruta):

            descartes_geometricos += 1

            return

        candidatos.append({
            "ruta": nueva_ruta,
            "operacion": operacion
        })


    # =================================================
    # INVERTIR LA RUTA COMPLETA
    # =================================================

    nueva_ruta = ruta[::-1]

    guardar_candidato(
        nueva_ruta,
        "inversion_completa"
    )


    # =================================================
    # INTERCAMBIAR DOS NODOS
    # =================================================

    for i in posiciones:

        for j in posiciones:

            if i >= j:

                continue

            nueva_ruta = ruta.copy()

            nueva_ruta[i], nueva_ruta[j] = (
                nueva_ruta[j],
                nueva_ruta[i]
            )

            guardar_candidato(
                nueva_ruta,
                "intercambio"
            )


    # =================================================
    # INVERTIR UN SEGMENTO DE LA RUTA
    # =================================================

    for i in posiciones:

        for j in posiciones:

            if i >= j:

                continue

            nueva_ruta = ruta.copy()

            nueva_ruta[i:j + 1] = reversed(
                nueva_ruta[i:j + 1]
            )

            guardar_candidato(
                nueva_ruta,
                "inversion"
            )


    # =================================================
    # DESPLAZAR UN NODO A OTRA POSICION
    # =================================================

    for i in posiciones:

        for j in posiciones:

            if i == j:

                continue

            nueva_ruta = ruta.copy()

            nodo = nueva_ruta.pop(i)

            nueva_ruta.insert(j, nodo)

            guardar_candidato(
                nueva_ruta,
                "desplazamiento"
            )


    # =================================================
    # INSERTAR UNA ESTACION DE RECARGA
    # =================================================

    # Limitamos las recargas para evitar que
    # la ruta crezca de forma innecesaria
    if (
        maximo_recargas is None or
        numero_recargas < maximo_recargas
    ):

        for i in range(1, len(ruta)):

            anterior = ruta[i - 1]

            siguiente = ruta[i]

            for estacion in estaciones_recarga:

                # Evitamos repetir una estacion
                # en posiciones consecutivas
                if estacion in (anterior, siguiente):

                    continue

                nueva_ruta = ruta.copy()

                nueva_ruta.insert(i, estacion)

                guardar_candidato(
                    nueva_ruta,
                    "insertar_recarga"
                )


    # =================================================
    # ELIMINAR UNA ESTACION DE RECARGA
    # =================================================

    for i in posiciones:

        # Solo podemos eliminar estaciones,
        # nunca destinos de entrega
        if ruta[i] not in estaciones_recarga:

            continue

        nueva_ruta = ruta.copy()

        nueva_ruta.pop(i)

        guardar_candidato(
            nueva_ruta,
            "eliminar_recarga"
        )

    return candidatos, descartes_geometricos


# =====================================================
# GENERAR UNA SOLUCION VECINA
# =====================================================

def generar_vecino(G, ruta, aleatorio):

    candidatos, descartes = generar_candidatos(
        G,
        ruta
    )

    if not candidatos:

        return None

    candidato = aleatorio.choice(candidatos)

    return candidato["ruta"]


# =====================================================
# OBTENER UNA SOLUCION VECINA FACTIBLE
# =====================================================

def obtener_vecino_factible(
    G,
    ruta,
    aleatorio,
    intentos_maximos=50,
    maximo_recargas=None
):

    candidatos, descartes_geometricos = (
        generar_candidatos(
            G,
            ruta,
            maximo_recargas
        )
    )

    candidatos_disponibles = len(candidatos)

    vecinos_evaluados = 0

    vecinos_descartados = 0

    # Mezclamos los candidatos para probarlos
    # en un orden aleatorio
    aleatorio.shuffle(candidatos)

    candidatos = candidatos[:intentos_maximos]

    # Comprobamos la autonomia de cada candidato
    for candidato in candidatos:

        nueva_ruta = candidato["ruta"]

        vecinos_evaluados += 1

        resultado = evaluar_ruta(
            G,
            nueva_ruta
        )

        if resultado["factible"]:

            return {
                "vecino": resultado,
                "operacion": candidato["operacion"],
                "candidatos_disponibles":
                    candidatos_disponibles,
                "descartes_geometricos":
                    descartes_geometricos,
                "vecinos_evaluados":
                    vecinos_evaluados,
                "vecinos_descartados":
                    vecinos_descartados,
                "vecinos_sin_cambios": 0
            }

        vecinos_descartados += 1

    # Si no encontramos ningun vecino factible
    # devolvemos los resultados de la busqueda
    return {
        "vecino": None,
        "operacion": None,
        "candidatos_disponibles":
            candidatos_disponibles,
        "descartes_geometricos":
            descartes_geometricos,
        "vecinos_evaluados":
            vecinos_evaluados,
        "vecinos_descartados":
            vecinos_descartados,
        "vecinos_sin_cambios": 0
    }


# =====================================================
# OBTENER LOS VALORES DE REFERENCIA
# =====================================================

def obtener_referencias(solucion_inicial):

    distancia = solucion_inicial["distancia_total"]

    riesgo = solucion_inicial["riesgo_total"]

    recargas = solucion_inicial["numero_recargas"]

    # Evitamos posibles divisiones entre cero
    if distancia == 0:

        distancia = 1.0

    if riesgo == 0:

        riesgo = 1.0

    if recargas == 0:

        recargas = 1

    return {
        "distancia": distancia,
        "riesgo": riesgo,
        "recargas": recargas
    }


# =====================================================
# CALCULAR EL COSTE MULTIOBJETIVO
# =====================================================

def calcular_coste(
    solucion,
    referencias,
    peso_distancia=0.4,
    peso_riesgo=0.4,
    peso_recargas=0.2
):

    # Normalizamos los tres objetivos
    distancia = (
        solucion["distancia_total"] /
        referencias["distancia"]
    )

    riesgo = (
        solucion["riesgo_total"] /
        referencias["riesgo"]
    )

    recargas = (
        solucion["numero_recargas"] /
        referencias["recargas"]
    )

    # Combinamos los objetivos utilizando
    # sus respectivos pesos
    coste = (
        peso_distancia * distancia +
        peso_riesgo * riesgo +
        peso_recargas * recargas
    )

    return coste


# =====================================================
# CALCULAR LA PROBABILIDAD DE ACEPTACION
# =====================================================

def calcular_probabilidad(
    coste_actual,
    coste_vecino,
    temperatura
):

    diferencia = coste_vecino - coste_actual

    # Si el vecino es mejor o igual lo aceptamos
    if diferencia <= 0:

        return 1.0

    if temperatura <= 0:

        return 0.0

    # Calculamos la probabilidad de aceptar
    # una solucion peor
    probabilidad = math.exp(
        -diferencia / temperatura
    )

    return probabilidad


# =====================================================
# DECIDIR SI ACEPTAMOS UNA SOLUCION VECINA
# =====================================================

def aceptar_vecino(
    coste_actual,
    coste_vecino,
    temperatura,
    aleatorio
):

    probabilidad = calcular_probabilidad(
        coste_actual,
        coste_vecino,
        temperatura
    )

    if probabilidad >= 1.0:

        return True

    numero_aleatorio = aleatorio.random()

    return numero_aleatorio < probabilidad


# =====================================================
# ALGORITMO SIMULATED ANNEALING MULTIOBJETIVO
# =====================================================

def simulated_annealing(
    G,
    temperatura_inicial=1.0,
    temperatura_minima=0.001,
    factor_enfriamiento=0.95,
    iteraciones_por_temperatura=10,
    intentos_vecino=50,
    intentos_iniciales=500,
    semilla=42,
    peso_distancia=0.4,
    peso_riesgo=0.4,
    peso_recargas=0.2,
    maximo_recargas=None
):

    inicio = perf_counter()

    # Comprobamos los parametros del algoritmo
    if not 0 < factor_enfriamiento < 1:

        raise ValueError(
            "El factor de enfriamiento debe estar entre 0 y 1"
        )

    if not 0 < temperatura_minima < temperatura_inicial:

        raise ValueError(
            "Las temperaturas no son correctas"
        )

    if (
        iteraciones_por_temperatura < 1 or
        intentos_vecino < 1 or
        intentos_iniciales < 1
    ):

        raise ValueError(
            "El numero de iteraciones e intentos debe ser positivo"
        )

    pesos = [
        peso_distancia,
        peso_riesgo,
        peso_recargas
    ]

    if (
        any(peso < 0 for peso in pesos) or
        not math.isclose(sum(pesos), 1.0)
    ):

        raise ValueError(
            "Los pesos deben ser positivos o cero y sumar 1"
        )

    # Utilizamos una semilla para reproducir
    # los resultados de nuestras pruebas
    aleatorio = random.Random(semilla)


    # =================================================
    # OBTENER LA SOLUCION INICIAL
    # =================================================

    solucion_inicial = obtener_solucion_inicial(
        G,
        intentos=intentos_iniciales,
        semilla=semilla
    )

    tiempo_inicializacion = perf_counter() - inicio

    # Si no conseguimos una ruta inicial
    # no podemos comenzar el recocido simulado
    if solucion_inicial is None:

        return {
            "algoritmo": "Simulated Annealing",
            "factible": False,
            "mejor_ruta": None,
            "pareto": [],
            "total_pareto": 0,
            "soluciones_encontradas": 0,
            "motivo": "No se ha encontrado una solucion inicial",
            "tiempo_inicializacion": tiempo_inicializacion,
            "tiempo_segundos": perf_counter() - inicio,
            "semilla": semilla
        }


    # =================================================
    # INICIALIZAR LOS PARAMETROS DE LA BUSQUEDA
    # =================================================

    referencias = obtener_referencias(
        solucion_inicial
    )

    solucion_actual = solucion_inicial.copy()

    coste_actual = calcular_coste(
        solucion_actual,
        referencias,
        peso_distancia,
        peso_riesgo,
        peso_recargas
    )

    coste_inicial = coste_actual

    mejor_coste = coste_actual

    mejor_solucion_coste = solucion_actual

    temperatura = temperatura_inicial

    # Permitimos inicialmente dos recargas mas
    # que las que tiene nuestra solucion inicial
    if maximo_recargas is None:

        maximo_recargas = (
            solucion_inicial["numero_recargas"] + 2
        )

    if maximo_recargas < solucion_inicial["numero_recargas"]:

        raise ValueError(
            "El limite de recargas es inferior al de la ruta inicial"
        )

    # Guardamos la solucion inicial en Pareto
    pareto = []

    actualizar_pareto(
        pareto,
        solucion_inicial
    )


    # =================================================
    # CONTADORES PARA ESTUDIAR EL ALGORITMO
    # =================================================

    iteraciones = 0

    niveles_temperatura = 0

    candidatos_disponibles = 0

    descartes_geometricos = 0

    vecinos_evaluados = 0

    vecinos_descartados = 0

    vecinos_factibles = 0

    iteraciones_sin_vecino = 0

    soluciones_mejores_aceptadas = 0

    soluciones_iguales_aceptadas = 0

    soluciones_peores_aceptadas = 0

    soluciones_rechazadas = 0

    # Guardamos la evolucion de la temperatura
    # y del coste durante la busqueda
    historial = []

    inicio_busqueda = perf_counter()


    # =================================================
    # BUCLE PRINCIPAL DE SIMULATED ANNEALING
    # =================================================

    while temperatura > temperatura_minima:

        niveles_temperatura += 1

        # Realizamos varios intentos con
        # la misma temperatura
        for _ in range(iteraciones_por_temperatura):

            iteraciones += 1


            # =========================================
            # BUSCAR UNA SOLUCION VECINA FACTIBLE
            # =========================================

            datos = obtener_vecino_factible(
                G,
                solucion_actual["ruta"],
                aleatorio,
                intentos_maximos=intentos_vecino,
                maximo_recargas=maximo_recargas
            )

            candidatos_disponibles += (
                datos["candidatos_disponibles"]
            )

            descartes_geometricos += (
                datos["descartes_geometricos"]
            )

            vecinos_evaluados += (
                datos["vecinos_evaluados"]
            )

            vecinos_descartados += (
                datos["vecinos_descartados"]
            )

            vecino = datos["vecino"]

            # Si no encontramos un vecino valido
            # continuamos con la siguiente iteracion
            if vecino is None:

                iteraciones_sin_vecino += 1

                continue

            vecinos_factibles += 1


            # =========================================
            # CALCULAR EL COSTE DEL VECINO
            # =========================================

            coste_vecino = calcular_coste(
                vecino,
                referencias,
                peso_distancia,
                peso_riesgo,
                peso_recargas
            )

            vecino["coste"] = coste_vecino

            vecino["iteracion"] = iteraciones

            vecino["operacion"] = datos["operacion"]


            # =========================================
            # ACTUALIZAR EL FRENTE DE PARETO
            # =========================================

            # Guardamos las soluciones no dominadas
            # aunque no sean aceptadas por el algoritmo
            actualizar_pareto(
                pareto,
                vecino
            )

            # Guardamos tambien la solucion que tiene
            # el menor coste ponderado
            if coste_vecino < mejor_coste:

                mejor_coste = coste_vecino

                mejor_solucion_coste = vecino


            # =========================================
            # ACEPTAR O RECHAZAR EL VECINO
            # =========================================

            diferencia = coste_vecino - coste_actual

            # Evitamos diferencias muy pequeñas
            # producidas por los numeros decimales
            if abs(diferencia) < 1e-12:

                diferencia = 0.0

            aceptado = aceptar_vecino(
                coste_actual,
                coste_actual + diferencia,
                temperatura,
                aleatorio
            )

            if aceptado:

                if diferencia < 0:

                    soluciones_mejores_aceptadas += 1

                elif diferencia == 0:

                    soluciones_iguales_aceptadas += 1

                else:

                    soluciones_peores_aceptadas += 1

                # El vecino pasa a ser nuestra
                # nueva solucion actual
                solucion_actual = vecino

                coste_actual = coste_vecino

            else:

                soluciones_rechazadas += 1


        # =============================================
        # GUARDAR LA EVOLUCION DE LA BUSQUEDA
        # =============================================

        historial.append({
            "iteracion": iteraciones,
            "temperatura": temperatura,
            "coste_actual": coste_actual,
            "mejor_coste": mejor_coste,
            "total_pareto": len(pareto)
        })


        # =============================================
        # REDUCIR LA TEMPERATURA
        # =============================================

        temperatura *= factor_enfriamiento


    # =================================================
    # ORDENAR EL FRENTE DE PARETO
    # =====================================================

    # Seguimos el mismo criterio de presentacion
    # utilizado en nuestros otros algoritmos
    pareto.sort(
        key=lambda solucion: (
            round(solucion["distancia_total"], 9),
            round(solucion["riesgo_total"], 9),
            solucion["numero_recargas"]
        )
    )

    mejor_ruta = pareto[0]

    tiempo_busqueda = perf_counter() - inicio_busqueda

    tiempo_total = perf_counter() - inicio


    # =================================================
    # DEVOLVER LOS RESULTADOS
    # =====================================================

    return {
        "algoritmo": "Simulated Annealing",
        "factible": True,
        "mejor_ruta": mejor_ruta,
        "pareto": pareto,
        "total_pareto": len(pareto),

        "solucion_inicial": solucion_inicial,
        "solucion_final": solucion_actual,
        "mejor_solucion_coste": mejor_solucion_coste,

        "coste_inicial": coste_inicial,
        "coste_final": coste_actual,
        "mejor_coste": mejor_coste,

        "iteraciones": iteraciones,
        "niveles_temperatura": niveles_temperatura,

        "candidatos_disponibles":
            candidatos_disponibles,

        "descartes_geometricos":
            descartes_geometricos,

        "vecinos_evaluados": vecinos_evaluados,
        "vecinos_descartados": vecinos_descartados,
        "vecinos_factibles": vecinos_factibles,

        "iteraciones_sin_vecino":
            iteraciones_sin_vecino,

        "soluciones_encontradas":
            vecinos_factibles + 1,

        "soluciones_mejores_aceptadas":
            soluciones_mejores_aceptadas,

        "soluciones_iguales_aceptadas":
            soluciones_iguales_aceptadas,

        "soluciones_peores_aceptadas":
            soluciones_peores_aceptadas,

        "soluciones_rechazadas":
            soluciones_rechazadas,

        "temperatura_inicial": temperatura_inicial,
        "temperatura_final": temperatura,
        "temperatura_minima": temperatura_minima,
        "factor_enfriamiento": factor_enfriamiento,

        "iteraciones_por_temperatura":
            iteraciones_por_temperatura,

        "peso_distancia": peso_distancia,
        "peso_riesgo": peso_riesgo,
        "peso_recargas": peso_recargas,

        "maximo_recargas": maximo_recargas,
        "semilla": semilla,

        "historial": historial,

        "tiempo_inicializacion":
            tiempo_inicializacion,

        "tiempo_busqueda": tiempo_busqueda,
        "tiempo_segundos": tiempo_total
    }
