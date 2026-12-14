from time import perf_counter
from functools import lru_cache
from comun.pareto import actualizar_pareto, dominates
from comun.geometria import euclidean
from comun.conocer_rutas import evaluar_ruta


# =====================================================
# COMPROBAR SI UN DESPLAZAMIENTO ES VALIDO
# =====================================================

# Adaptacion de la funcion de validacion del laboratorio
# de las N-Reinas al problema de los drones
def es_valido(G, actual, siguiente, bateria):

    # Comprobamos si existe una arista permitida
    if not G.has_edge(actual, siguiente):
        return False

    consumo = G[actual][siguiente]["consumo_bateria"]

    # Comprobamos si tenemos bateria suficiente
    if consumo > bateria + 1e-9:
        return False

    return True


# =====================================================
# DOMINANCIA ENTRE SOLUCIONES
# =====================================================

# Adaptamos la funcion de dominancia del profesor
# añadiendo el numero de recargas como tercer objetivo
def dominates(a, b):

    # Redondeamos para evitar pequeñas diferencias
    # producidas por la precision decimal de Python
    distancia_a = round(a["distancia_total"], 9)
    distancia_b = round(b["distancia_total"], 9)

    riesgo_a = round(a["riesgo_total"], 9)
    riesgo_b = round(b["riesgo_total"], 9)

    recargas_a = a["numero_recargas"]
    recargas_b = b["numero_recargas"]

    # Una ruta domina a otra si es igual o mejor
    # en todos los objetivos y mejor en alguno
    return (
        distancia_a <= distancia_b and
        riesgo_a <= riesgo_b and
        recargas_a <= recargas_b and
        (
            distancia_a < distancia_b or
            riesgo_a < riesgo_b or
            recargas_a < recargas_b
        )
    )


# Comprobamos si dos rutas tienen los mismos objetivos
def mismos_objetivos(a, b):

    return (
        round(a["distancia_total"], 9) ==
        round(b["distancia_total"], 9) and

        round(a["riesgo_total"], 9) ==
        round(b["riesgo_total"], 9) and

        a["numero_recargas"] ==
        b["numero_recargas"]
    )


# =====================================================
# ACTUALIZAR EL FRENTE DE PARETO
# =====================================================

# Funcion propia para guardar las soluciones no dominadas
def actualizar_pareto(pareto, resultado):

    # Comprobamos si la nueva solucion esta dominada
    # por alguna de las que ya tenemos guardadas
    for solucion in pareto:

        if dominates(solucion, resultado):
            return False

        # Evitamos guardar soluciones con iguales objetivos
        if mismos_objetivos(solucion, resultado):
            return False

    # Eliminamos las soluciones anteriores que estan
    # dominadas por la nueva solucion
    pareto[:] = [
        solucion for solucion in pareto
        if not dominates(resultado, solucion)
    ]

    # Añadimos la nueva solucion al frente de Pareto
    pareto.append(resultado)

    return True


# =====================================================
# ALGORITMO BRANCH AND BOUND MULTIOBJETIVO
# =====================================================

def branch_and_bound(G, tiempo_maximo=10):

    # Guardamos el instante de inicio
    inicio = perf_counter()

    # Obtenemos los datos generales del grafo
    base = G.graph["base"]

    capacidad_bateria = G.graph["capacidad_bateria"]

    estaciones_recarga = set(
        G.graph["estaciones_recarga"]
    )

    # Obtenemos los destinos que debemos visitar
    destinos = {
        nodo for nodo, datos in G.nodes(data=True)
        if datos["tipo"] == "destino"
    }

    # Lista donde guardamos las soluciones no dominadas
    pareto = []

    # Contadores para estudiar el comportamiento
    # y rendimiento del algoritmo
    nodos_explorados = 0
    podas_cota = 0
    podas_restricciones = 0
    soluciones_encontradas = 0

    tiempo_agotado = False


    # =================================================
    # CALCULO DEL RIESGO MINIMO
    # =================================================

    # Obtenemos el menor riesgo de entrada a cada nodo
    # para estimar el riesgo que queda por acumular
    riesgo_minimo = {}

    for nodo in destinos | {base}:

        riesgos = [
            datos["riesgo"]
            for u, v, datos in G.in_edges(
                nodo, data=True
            )
        ]

        riesgo_minimo[nodo] = min(
            riesgos,
            default=float("inf")
        )


    # =================================================
    # CALCULO DE LA COTA INFERIOR DE DISTANCIA
    # =================================================

    # Funcion propia para estimar la distancia minima
    # necesaria para completar los destinos pendientes

    # Utilizamos una cache para no repetir calculos
    # cuando encontramos el mismo estado
    @lru_cache(maxsize=20000)
    def cota_inferior(actual, pendientes):

        # Si no quedan destinos, solo debemos regresar
        # a la base
        if not pendientes:

            return euclidean(
                G.nodes[actual]["pos"],
                G.nodes[base]["pos"]
            )

        estimaciones = []

        # Calculamos la distancia minima pasando por
        # cada uno de los destinos pendientes
        for destino in pendientes:

            distancia_ida = euclidean(
                G.nodes[actual]["pos"],
                G.nodes[destino]["pos"]
            )

            distancia_vuelta = euclidean(
                G.nodes[destino]["pos"],
                G.nodes[base]["pos"]
            )

            estimaciones.append(
                distancia_ida + distancia_vuelta
            )

        # Elegimos la mayor de las cotas inferiores
        return max(estimaciones)


    # =================================================
    # BUSQUEDA RECURSIVA
    # =================================================

    # Adaptamos la estructura de backtracking estudiada
    # en el laboratorio de las N-Reinas
    def backtrack(
            actual,
            ruta,
            pendientes,
            bateria,
            distancia,
            riesgo,
            recargas,
            estaciones_visitadas):

        nonlocal nodos_explorados
        nonlocal podas_cota
        nonlocal podas_restricciones
        nonlocal soluciones_encontradas
        nonlocal tiempo_agotado

        # Comprobamos si hemos superado el tiempo maximo
        if perf_counter() - inicio >= tiempo_maximo:

            tiempo_agotado = True
            return

        nodos_explorados += 1


        # =============================================
        # COMPROBAR SI LA RUTA ESTA COMPLETA
        # =============================================

        # Si hemos visitado todos los destinos y hemos
        # regresado a la base, tenemos una ruta completa
        if not pendientes and actual == base:

            # Validamos la ruta con nuestra funcion comun
            resultado = evaluar_ruta(G, ruta)

            if resultado["factible"]:

                soluciones_encontradas += 1

                # Comprobamos si debemos añadir la ruta
                # al frente de Pareto
                actualizar_pareto(
                    pareto,
                    resultado
                )

            return


        # =============================================
        # PODA MULTIOBJETIVO
        # =============================================

        # Estimamos la distancia minima total
        distancia_estimada = distancia + cota_inferior(
            actual,
            frozenset(pendientes)
        )

        # Estimamos el riesgo minimo de los destinos
        # que todavia no hemos visitado
        riesgo_pendiente = sum(
            riesgo_minimo[nodo]
            for nodo in pendientes
        )

        # Añadimos el riesgo minimo de regreso a la base
        riesgo_pendiente += riesgo_minimo[base]

        riesgo_estimado = riesgo + riesgo_pendiente

        # Construimos una estimacion optimista
        # de los tres objetivos

        # Restamos un pequeño margen para evitar
        # errores de redondeo en las cotas inferiores
        cota = {
            "distancia_total": max(
                0.0, distancia_estimada - 1e-9
            ),
            "riesgo_total": max(
                0.0, riesgo_estimado - 1e-9
            ),
            "numero_recargas": recargas
        }

        # Si una solucion conocida domina nuestra cota,
        # no merece la pena seguir explorando esta rama
        for solucion in pareto:

            if dominates(solucion, cota):

                podas_cota += 1
                return


        # =============================================
        # SELECCION DE CANDIDATOS
        # =============================================

        # Empezamos con los destinos pendientes
        candidatos = set(pendientes)

        # Añadimos las estaciones de recarga disponibles
        candidatos.update(
            estaciones_recarga - estaciones_visitadas
        )

        # Solo podemos regresar a la base cuando
        # hayamos visitado todos los destinos
        if not pendientes:

            candidatos.add(base)

        candidatos_validos = []

        # Comprobamos las restricciones de cada candidato
        for siguiente in candidatos:

            if es_valido(G, actual, siguiente, bateria):

                candidatos_validos.append(siguiente)

            else:

                podas_restricciones += 1

        # Ordenamos los candidatos por distancia y riesgo
        # para explorar primero los mas prometedores
        candidatos_validos.sort(
            key=lambda nodo: (
                G[actual][nodo]["distancia"],
                G[actual][nodo]["riesgo"],
                nodo
            )
        )


        # =============================================
        # EXPLORAR LAS POSIBLES RUTAS
        # =============================================

        for siguiente in candidatos_validos:

            if tiempo_agotado:
                return

            # Obtenemos los pesos de la arista
            arista = G[actual][siguiente]

            # Actualizamos la distancia acumulada
            nueva_distancia = (
                distancia + arista["distancia"]
            )

            # Actualizamos el riesgo acumulado
            nuevo_riesgo = (
                riesgo + arista["riesgo"]
            )

            # Descontamos el consumo de la bateria
            nueva_bateria = max(
                0.0,
                bateria - arista["consumo_bateria"]
            )

            nuevas_recargas = recargas

            # Copiamos los conjuntos para no modificar
            # los valores de la rama anterior
            nuevos_pendientes = pendientes.copy()

            nuevas_estaciones = estaciones_visitadas.copy()


            # =========================================
            # VISITA A UN DESTINO
            # =========================================

            if siguiente in nuevos_pendientes:

                # Eliminamos el destino visitado
                nuevos_pendientes.remove(siguiente)

                # Permitimos volver a utilizar estaciones
                # despues de visitar un nuevo destino
                nuevas_estaciones.clear()


            # =========================================
            # VISITA A UNA ESTACION DE RECARGA
            # =========================================

            elif siguiente in estaciones_recarga:

                # Recuperamos toda la capacidad de bateria
                nueva_bateria = capacidad_bateria

                # Aumentamos el numero de recargas
                nuevas_recargas += 1

                # Evitamos repetir estaciones sin
                # visitar nuevos destinos
                nuevas_estaciones.add(siguiente)


            # =========================================
            # CONTINUAR LA BUSQUEDA
            # =========================================

            # Añadimos el nodo a nuestra ruta parcial
            ruta.append(siguiente)

            # Llamamos de nuevo a la funcion recursiva
            backtrack(
                siguiente,
                ruta,
                nuevos_pendientes,
                nueva_bateria,
                nueva_distancia,
                nuevo_riesgo,
                nuevas_recargas,
                nuevas_estaciones
            )

            # Retrocedemos eliminando el ultimo nodo
            # para poder explorar otra alternativa
            ruta.pop()


    # =================================================
    # INICIO DE LA BUSQUEDA
    # =================================================

    # Comenzamos desde la base con la bateria completa
    backtrack(
        actual=base,
        ruta=[base],
        pendientes=destinos,
        bateria=capacidad_bateria,
        distancia=0.0,
        riesgo=0.0,
        recargas=0,
        estaciones_visitadas=set()
    )


    # =================================================
    # PREPARAR LOS RESULTADOS
    # =================================================

    # Ordenamos las soluciones del frente de Pareto
    # utilizando primero la distancia
    pareto.sort(
        key=lambda solucion: (
            solucion["distancia_total"],
            solucion["riesgo_total"],
            solucion["numero_recargas"]
        )
    )

    # Seleccionamos la ruta de menor distancia
    # para mantener la compatibilidad con la version anterior
    mejor_ruta = pareto[0] if pareto else None

    # Calculamos el tiempo total de ejecucion
    tiempo_total = perf_counter() - inicio


    # =================================================
    # DEVOLVER LOS RESULTADOS
    # =================================================

    return {
        "algoritmo": "Branch-and-Bound",
        "factible": len(pareto) > 0,
        "mejor_ruta": mejor_ruta,
        "pareto": pareto,
        "total_pareto": len(pareto),
        "nodos_explorados": nodos_explorados,
        "podas_cota": podas_cota,
        "podas_restricciones": podas_restricciones,
        "soluciones_encontradas": soluciones_encontradas,
        "tiempo_segundos": tiempo_total,
        "tiempo_agotado": tiempo_agotado,
        "busqueda_completa": not tiempo_agotado
    }
