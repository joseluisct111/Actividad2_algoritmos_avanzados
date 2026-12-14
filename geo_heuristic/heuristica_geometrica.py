from time import perf_counter
import random

import networkx as nx

from comun.conocer_rutas import evaluar_ruta
from comun.geometria import orient, on_seg, euclidean
from comun.pareto import actualizar_pareto


# =====================================================
# COMPROBAR SI UN DESPLAZAMIENTO ES VALIDO
# =====================================================

def es_valido(G, actual, siguiente, bateria):

    # Comprobamos si existe una arista permitida
    if not G.has_edge(actual, siguiente):
        return False

    # Comprobamos si tenemos bateria suficiente
    consumo = G[actual][siguiente]["consumo_bateria"]

    return consumo <= bateria + 1e-9


# =====================================================
# COMPROBAR SI TENEMOS UNA SALIDA
# =====================================================

def tiene_salida(G, nodo, bateria,
                 puntos_seguros, pendientes):

    # Utilizamos los destinos que todavia podemos visitar
    nodos_permitidos = (
        set(pendientes) |
        set(puntos_seguros) |
        {nodo}
    )

    subgrafo = G.subgraph(nodos_permitidos)

    # Buscamos un camino hasta una recarga o la base
    for punto in sorted(puntos_seguros):

        try:

            # Utilizamos Dijkstra para calcular
            # el camino de menor consumo
            consumo = nx.shortest_path_length(
                subgrafo,
                source=nodo,
                target=punto,
                weight="consumo_bateria"
            )

            if consumo <= bateria + 1e-9:

                return True

        except nx.NetworkXNoPath:

            continue

    return False


# =====================================================
# BUSCAR DESTINOS INTERMEDIOS EN UN SEGMENTO
# =====================================================

def obtener_destinos_intermedios(
    G, actual, siguiente, pendientes
):

    origen = G.nodes[actual]["pos"]

    destino = G.nodes[siguiente]["pos"]

    intermedios = []

    # Comprobamos si durante el desplazamiento
    # pasamos por otros destinos pendientes
    for nodo in sorted(pendientes):

        if nodo == actual or nodo == siguiente:

            continue

        punto = G.nodes[nodo]["pos"]

        # Comprobamos si los tres puntos estan alineados
        if orient(origen, destino, punto) == 0:

            # Comprobamos si el punto se encuentra
            # dentro del segmento
            if on_seg(origen, destino, punto):

                intermedios.append(nodo)

    # Ordenamos los destinos segun su distancia
    # al punto de origen
    intermedios.sort(
        key=lambda nodo: (
            euclidean(origen, G.nodes[nodo]["pos"]),
            nodo
        )
    )

    return intermedios


# =====================================================
# APROVECHAR LOS DESTINOS QUE ESTAN EN EL CAMINO
# =====================================================

def aprovechar_trayecto(
    G, actual, siguiente, pendientes, bateria
):

    # Buscamos los destinos que estan en el segmento
    intermedios = obtener_destinos_intermedios(
        G,
        actual,
        siguiente,
        pendientes
    )

    # Añadimos al final el destino seleccionado
    recorrido = intermedios + [siguiente]

    origen = actual

    bateria_disponible = bateria

    # Comprobamos que los nuevos desplazamientos
    # son validos y tenemos bateria suficiente
    for nodo in recorrido:

        if not es_valido(
            G, origen, nodo, bateria_disponible
        ):

            # Si no podemos realizar los desplazamientos
            # mantenemos el trayecto original
            return [siguiente]

        consumo = G[origen][nodo]["consumo_bateria"]

        bateria_disponible = max(
            0.0,
            bateria_disponible - consumo
        )

        origen = nodo

    return recorrido


# =====================================================
# OBTENER LOS VALORES MAXIMOS DEL GRAFO
# =====================================================

def obtener_maximos(G):

    distancia_maxima = 0.0

    riesgo_maximo = 0.0

    # Recorremos las aristas permitidas del grafo
    for origen, destino, datos in G.edges(data=True):

        distancia_maxima = max(
            distancia_maxima,
            datos["distancia"]
        )

        riesgo_maximo = max(
            riesgo_maximo,
            datos["riesgo"]
        )

    # Evitamos posibles divisiones entre cero
    if distancia_maxima == 0:

        distancia_maxima = 1.0

    if riesgo_maximo == 0:

        riesgo_maximo = 1.0

    return distancia_maxima, riesgo_maximo


# =====================================================
# CALCULAR EL COSTE DE UN DESPLAZAMIENTO
# =====================================================

def calcular_coste(
    arista,
    alfa,
    distancia_maxima,
    riesgo_maximo
):

    # Normalizamos la distancia y el riesgo
    distancia = (
        arista["distancia"] / distancia_maxima
    )

    riesgo = (
        arista["riesgo"] / riesgo_maximo
    )

    # Combinamos los dos objetivos segun
    # la importancia que queremos dar a cada uno
    coste = (
        alfa * distancia +
        (1 - alfa) * riesgo
    )

    return coste


# =====================================================
# GENERAR UNA RUTA MEDIANTE UNA ESTRATEGIA VORAZ
# =====================================================

def generar_ruta(
    G,
    aleatorio,
    primer_intento,
    alfa,
    distancia_maxima,
    riesgo_maximo
):

    # Obtenemos los datos generales del escenario
    base = G.graph["base"]

    capacidad_bateria = G.graph["capacidad_bateria"]

    estaciones_recarga = set(
        G.graph["estaciones_recarga"]
    )

    # Obtenemos los destinos pendientes de visitar
    pendientes = {
        nodo for nodo, datos in G.nodes(data=True)
        if datos["tipo"] == "destino"
    }

    # Comenzamos desde la base con toda la bateria
    actual = base

    bateria = capacidad_bateria

    ruta = [base]

    estaciones_visitadas = set()

    # Contadores para estudiar el algoritmo
    candidatos_evaluados = 0

    candidatos_descartados = 0

    destinos_intermedios_visitados = 0


    # =================================================
    # CONSTRUIR LA RUTA
    # =================================================

    while pendientes or actual != base:

        candidatos = []

        # Podemos visitar destinos y estaciones
        nodos_candidatos = (
            pendientes |
            (estaciones_recarga - estaciones_visitadas)
        )

        # Solo podemos regresar a la base cuando
        # hemos visitado todos los destinos
        if not pendientes:

            nodos_candidatos.add(base)


        # =============================================
        # COMPROBAR LOS CANDIDATOS
        # =============================================

        for siguiente in sorted(nodos_candidatos):

            candidatos_evaluados += 1

            # Comprobamos la visibilidad y la bateria
            if not es_valido(
                G, actual, siguiente, bateria
            ):

                candidatos_descartados += 1

                continue

            arista = G[actual][siguiente]

            bateria_llegada = max(
                0.0,
                bateria - arista["consumo_bateria"]
            )

            # Si visitamos un destino comprobamos
            # que no nos quedamos sin bateria
            if siguiente in pendientes:

                restantes = pendientes - {siguiente}

                puntos_seguros = (
                    estaciones_recarga | {base}
                )

                if not tiene_salida(
                    G,
                    siguiente,
                    bateria_llegada,
                    puntos_seguros,
                    restantes
                ):

                    candidatos_descartados += 1

                    continue


            # =========================================
            # CALCULAR EL COSTE MULTIOBJETIVO
            # =========================================

            # Tenemos en cuenta la distancia y el riesgo
            # segun la ponderacion seleccionada
            coste = calcular_coste(
                arista,
                alfa,
                distancia_maxima,
                riesgo_maximo
            )

            # Penalizamos las recargas para evitar
            # que el dron recargue sin necesidad
            if siguiente in estaciones_recarga:

                coste += 2 / distancia_maxima

            # Guardamos el candidato y su coste
            candidatos.append(
                (coste, siguiente)
            )


        # =============================================
        # COMPROBAR SI PODEMOS CONTINUAR
        # =============================================

        # Si no tenemos candidatos terminamos
        # este intento de generar una ruta
        if not candidatos:

            break

        # Ordenamos los candidatos de menor a mayor coste
        candidatos.sort()


        # =============================================
        # SELECCIONAR EL SIGUIENTE NODO
        # =============================================

        # En el primer intento de cada ponderacion
        # elegimos siempre el candidato de menor coste
        if primer_intento:

            siguiente = candidatos[0][1]

        else:

            # Seleccionamos los tres mejores candidatos
            mejores = candidatos[:3]

            # Damos mas probabilidad al candidato
            # que tiene menor coste
            pesos = [70, 20, 10][:len(mejores)]

            siguiente = aleatorio.choices(
                mejores,
                weights=pesos,
                k=1
            )[0][1]


        # =============================================
        # APROVECHAR LOS DESTINOS INTERMEDIOS
        # =============================================

        # Comprobamos si podemos visitar otros destinos
        # durante el desplazamiento seleccionado
        recorrido = aprovechar_trayecto(
            G,
            actual,
            siguiente,
            pendientes,
            bateria
        )

        # Contamos los destinos adicionales visitados
        # gracias a la comprobacion geometrica
        destinos_intermedios_visitados += (
            len(recorrido) - 1
        )


        # =============================================
        # ACTUALIZAR LA RUTA Y LA BATERIA
        # =============================================

        for nodo in recorrido:

            # Obtenemos el consumo del desplazamiento
            consumo = G[actual][nodo][
                "consumo_bateria"
            ]

            # Descontamos la bateria utilizada
            bateria = max(0.0, bateria - consumo)

            # Añadimos el nodo a nuestra ruta
            ruta.append(nodo)

            actual = nodo

            # Si visitamos un destino lo eliminamos
            # de los destinos pendientes
            if nodo in pendientes:

                pendientes.remove(nodo)

                # Podemos volver a utilizar estaciones
                # despues de visitar un nuevo destino
                estaciones_visitadas.clear()

            # Si llegamos a una estacion recargamos
            # completamente la bateria
            elif nodo in estaciones_recarga:

                bateria = capacidad_bateria

                estaciones_visitadas.add(nodo)

        # Si hemos regresado a la base terminamos
        if actual == base:

            break


    # =================================================
    # VALIDAR LA RUTA GENERADA
    # =================================================

    # Comprobamos que la ruta cumple las restricciones
    # utilizando nuestra funcion comun
    resultado = evaluar_ruta(G, ruta)

    return {
        "resultado": resultado,
        "ruta_generada": ruta,
        "destinos_pendientes": sorted(pendientes),
        "candidatos_evaluados": candidatos_evaluados,
        "candidatos_descartados": candidatos_descartados,
        "destinos_intermedios_visitados":
            destinos_intermedios_visitados
    }


# =====================================================
# ALGORITMO DE HEURISTICA GEOMETRICA MULTIOBJETIVO
# =====================================================

def heuristica_geometrica(G, intentos=100, semilla=42):

    inicio = perf_counter()

    if intentos < 1:

        raise ValueError(
            "El numero de intentos debe ser mayor que cero"
        )

    # Utilizamos una semilla para poder reproducir
    # los resultados durante las pruebas
    aleatorio = random.Random(semilla)

    # Obtenemos los valores maximos del grafo
    distancia_maxima, riesgo_maximo = obtener_maximos(G)

    # Probamos distintas prioridades para buscar
    # soluciones con diferentes distancias y riesgos
    valores_alfa = [
        1.0,
        0.75,
        0.50,
        0.25,
        0.0
    ]

    # Guardaremos las soluciones no dominadas
    pareto = []

    mejor_ruta = None

    mejor_intento = None

    mejor_alfa = None

    mejor_parcial = None

    candidatos_evaluados = 0

    candidatos_descartados = 0

    soluciones_encontradas = 0

    destinos_intermedios_visitados = 0

    intermedios_mejor_ruta = 0

    # Guardamos las estadisticas de cada ponderacion
    estadisticas_alfa = {}

    for alfa in valores_alfa:

        estadisticas_alfa[alfa] = {
            "intentos": 0,
            "soluciones_factibles": 0
        }


    # =================================================
    # REALIZAR VARIOS INTENTOS
    # =================================================

    for intento in range(intentos):

        # Vamos cambiando la importancia de los objetivos
        alfa = valores_alfa[
            intento % len(valores_alfa)
        ]

        estadisticas_alfa[alfa]["intentos"] += 1

        # Generamos una ruta con la ponderacion elegida
        datos = generar_ruta(
            G,
            aleatorio,
            primer_intento=(intento < len(valores_alfa)),
            alfa=alfa,
            distancia_maxima=distancia_maxima,
            riesgo_maximo=riesgo_maximo
        )

        # Acumulamos las estadisticas de cada intento
        candidatos_evaluados += (
            datos["candidatos_evaluados"]
        )

        candidatos_descartados += (
            datos["candidatos_descartados"]
        )

        destinos_intermedios_visitados += (
            datos["destinos_intermedios_visitados"]
        )

        resultado = datos["resultado"]

        # Guardamos el mejor recorrido parcial
        # por si no conseguimos ninguna ruta factible
        if (
            mejor_parcial is None or
            len(datos["destinos_pendientes"]) <
            len(mejor_parcial["destinos_pendientes"])
        ):

            mejor_parcial = datos

        # Si la ruta no es factible probamos otra
        if not resultado["factible"]:

            continue

        soluciones_encontradas += 1

        estadisticas_alfa[alfa][
            "soluciones_factibles"
        ] += 1


        # =============================================
        # ACTUALIZAR EL FRENTE DE PARETO
        # =============================================

        # Guardamos la ponderacion y el intento
        # con los que hemos obtenido esta solucion
        resultado["alfa"] = alfa

        resultado["intento"] = intento + 1

        resultado["destinos_intermedios_visitados"] = (
            datos["destinos_intermedios_visitados"]
        )

        # Utilizamos las mismas funciones de Pareto
        # que tenemos en Branch and Bound
        actualizar_pareto(
            pareto,
            resultado
        )


    # =================================================
    # ORDENAR LAS SOLUCIONES DE PARETO
    # =================================================

    # Ordenamos primero por distancia, despues por
    # riesgo y finalmente por numero de recargas
    pareto.sort(
        key=lambda solucion: (
            round(solucion["distancia_total"], 9),
            round(solucion["riesgo_total"], 9),
            solucion["numero_recargas"]
        )
    )

    # Elegimos como mejor ruta la primera del frente
    if pareto:

        mejor_ruta = pareto[0]

        mejor_intento = mejor_ruta["intento"]

        mejor_alfa = mejor_ruta["alfa"]

        intermedios_mejor_ruta = mejor_ruta[
            "destinos_intermedios_visitados"
        ]


    # =================================================
    # PREPARAR LOS RESULTADOS
    # =================================================

    factible = mejor_ruta is not None

    if factible:

        ruta_generada = mejor_ruta["ruta"]

        destinos_pendientes = []

        motivo = ""

    else:

        ruta_generada = (
            mejor_parcial["ruta_generada"]
            if mejor_parcial else []
        )

        destinos_pendientes = (
            mejor_parcial["destinos_pendientes"]
            if mejor_parcial else []
        )

        motivo = "No se ha encontrado una ruta factible"

    # Calculamos el tiempo total de ejecucion
    tiempo_total = perf_counter() - inicio


    # =================================================
    # DEVOLVER LOS RESULTADOS
    # =====================================================

    return {
        "algoritmo": "Heurística geométrica",
        "factible": factible,
        "mejor_ruta": mejor_ruta,
        "pareto": pareto,
        "total_pareto": len(pareto),
        "intentos": intentos,
        "semilla": semilla,
        "mejor_intento": mejor_intento,
        "mejor_alfa": mejor_alfa,
        "estadisticas_alfa": estadisticas_alfa,
        "soluciones_encontradas": soluciones_encontradas,
        "candidatos_evaluados": candidatos_evaluados,
        "candidatos_descartados": candidatos_descartados,
        "destinos_intermedios_visitados":
            destinos_intermedios_visitados,
        "intermedios_mejor_ruta": intermedios_mejor_ruta,
        "ruta_generada": ruta_generada,
        "destinos_pendientes": destinos_pendientes,
        "motivo": motivo,
        "tiempo_segundos": tiempo_total
    }
