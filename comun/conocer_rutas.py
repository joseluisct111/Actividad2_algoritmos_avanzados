from collections import Counter


# Funcion propia para conocer y evaluar una ruta
def evaluar_ruta(G, ruta):

    # Obtenemos los parametros generales del grafo
    base = G.graph["base"]
    capacidad_bateria = G.graph["capacidad_bateria"]
    estaciones_recarga = G.graph["estaciones_recarga"]

    # Obtenemos los destinos de entrega
    destinos = {
        nodo for nodo, datos in G.nodes(data=True)
        if datos["tipo"] == "destino"
    }

    # Inicializamos los valores de la ruta
    distancia_total = 0.0
    riesgo_total = 0.0
    consumo_total = 0.0
    bateria_restante = capacidad_bateria
    numero_recargas = 0

    # Guardamos la informacion de cada desplazamiento
    trayectos = []

    # Comprobamos que la ruta comienza y termina en la base
    if len(ruta) < 2 or ruta[0] != base or ruta[-1] != base:

        return {
            "factible": False,
            "motivo": "La ruta debe comenzar y terminar en la base"
        }

    # No permitimos regresar a la base antes de finalizar
    if base in ruta[1:-1]:

        return {
            "factible": False,
            "motivo": "La base aparece en mitad de la ruta"
        }

    # Comprobamos que todos los nodos existen
    for nodo in ruta:

        if nodo not in G:

            return {
                "factible": False,
                "motivo": f"El nodo {nodo} no existe"
            }

    # Contamos las visitas a los destinos
    visitas = Counter(
        nodo for nodo in ruta if nodo in destinos
    )

    # Comprobamos que cada destino se visita una sola vez
    for destino in sorted(destinos):

        if visitas[destino] != 1:

            return {
                "factible": False,
                "motivo": f"El destino {destino} no se visita exactamente una vez"
            }

    # Recorremos cada desplazamiento de la ruta
    for u, v in zip(ruta, ruta[1:]):

        # Comprobamos que existe una arista permitida
        if not G.has_edge(u, v):

            return {
                "factible": False,
                "motivo": f"Arista no permitida: {u} -> {v}"
            }

        # Obtenemos los pesos de la arista
        distancia = G[u][v]["distancia"]
        riesgo = G[u][v]["riesgo"]
        consumo = G[u][v]["consumo_bateria"]

        # Comprobamos que tenemos suficiente bateria
        if consumo > bateria_restante + 1e-9:

            return {
                "factible": False,
                "motivo": f"Bateria insuficiente: {u} -> {v}"
            }

        # Acumulamos los valores
        distancia_total += distancia
        riesgo_total += riesgo
        consumo_total += consumo

        # Descontamos la bateria consumida
        bateria_restante = max(
            0.0, bateria_restante - consumo
        )

        bateria_llegada = bateria_restante

        # Comprobamos si llegamos a una estacion de recarga
        recarga = v in estaciones_recarga

        if recarga:

            bateria_restante = capacidad_bateria
            numero_recargas += 1

        # Guardamos la informacion del trayecto
        trayectos.append({
            "origen": u,
            "destino": v,
            "distancia": distancia,
            "riesgo": riesgo,
            "consumo": consumo,
            "bateria_llegada": bateria_llegada,
            "bateria_restante": bateria_restante,
            "recarga": recarga
        })

    # Devolvemos los resultados de la ruta completa
    return {
        "factible": True,
        "ruta": list(ruta),
        "distancia_total": distancia_total,
        "riesgo_total": riesgo_total,
        "consumo_total": consumo_total,
        "bateria_restante": bateria_restante,
        "numero_recargas": numero_recargas,
        "trayectos": trayectos
    }
