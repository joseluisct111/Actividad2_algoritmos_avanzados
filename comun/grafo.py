import networkx as nx
from itertools import combinations
import pandas as pd

from comun.geometria import (
    edge_intersects_any_nofly,
    euclidean,
    min_distance_to_nofly
)


# Utilizamos el codigo del profesor para separar
# las aristas permitidas de las prohibidas
def clasificar_aristas(nodes, nofly_polygons):

    # Obtenemos todas las posibles conexiones entre nodos
    all_edges = list(combinations(nodes.keys(), 2))

    # Creamos dos listas para guardar las aristas
    blocked_edges = []
    allowed_edges = []

    # Recorremos todas las conexiones
    for u, v in all_edges:

        # Comprobamos si la arista corta alguna zona no-fly
        if edge_intersects_any_nofly(u, v, nodes, nofly_polygons):

            blocked_edges.append((u, v))

        else:

            allowed_edges.append((u, v))

    return allowed_edges, blocked_edges


# Calculamos la distancia, el riesgo y el consumo de bateria
# de las aristas permitidas
def calcular_pesos_aristas(
        nodes,
        nofly_polygons,
        allowed_edges,
        consumo_por_distancia=1):

    # Creamos una lista para guardar los resultados
    edge_rows = []

    # Recorremos las aristas permitidas
    for u, v in allowed_edges:

        # Obtenemos las coordenadas de los nodos
        p, q = nodes[u], nodes[v]

        # Calculamos la distancia euclidea
        d = euclidean(p, q)

        # Calculamos el riesgo segun el codigo de Bernardo
        dmin_u = min_distance_to_nofly(p, nofly_polygons)
        dmin_v = min_distance_to_nofly(q, nofly_polygons)

        dmin = min(dmin_u, dmin_v)

        r = 1.0 / (1.0 + dmin)

        # Calculamos el consumo de bateria
        consumo = d * consumo_por_distancia

        # Guardamos los resultados
        edge_rows.append({
            "u": u,
            "v": v,
            "distancia": d,
            "riesgo": r,
            "consumo_bateria": consumo
        })

    # Creamos la tabla utilizando Pandas
    edge_df = pd.DataFrame(
        edge_rows,
        columns=[
            "u",
            "v",
            "distancia",
            "riesgo",
            "consumo_bateria"
        ]
    ).sort_values(["u", "v"]).reset_index(drop=True)

    return edge_df
# Funcion para construir el grafo dirigido y ponderado
def construir_grafo(instancia):

    # Obtenemos los datos del escenario
    nodes = instancia["nodos"]
    nofly_polygons = instancia["poligonos_no_fly"]
    base = instancia["base"]

    estaciones_recarga = instancia.get(
        "estaciones_recarga", []
    )

    capacidad_bateria = instancia["capacidad_bateria"]
    consumo_por_distancia = instancia["consumo_por_distancia"]

    # Clasificamos las aristas
    allowed_edges, blocked_edges = clasificar_aristas(
        nodes, nofly_polygons
    )

    # Calculamos los pesos de las aristas permitidas
    edge_df = calcular_pesos_aristas(
        nodes,
        nofly_polygons,
        allowed_edges,
        consumo_por_distancia
    )

    # Creamos un grafo dirigido
    G = nx.DiGraph()

    # Guardamos los parametros generales del escenario
    G.graph["base"] = base
    G.graph["capacidad_bateria"] = capacidad_bateria
    G.graph["estaciones_recarga"] = estaciones_recarga

    # Incorporamos los nodos al grafo
    for nid, pos in nodes.items():

        if nid == base:
            tipo = "base"

        elif nid in estaciones_recarga:
            tipo = "recarga"

        else:
            tipo = "destino"

        G.add_node(nid, pos=pos, tipo=tipo)

    # Incorporamos las aristas y sus pesos
    for _, row in edge_df.iterrows():

        u = row["u"]
        v = row["v"]

        pesos = {
            "distancia": float(row["distancia"]),
            "riesgo": float(row["riesgo"]),
            "consumo_bateria": float(row["consumo_bateria"])
        }

        # Añadimos la conexion en ambos sentidos
        G.add_edge(u, v, **pesos)
        G.add_edge(v, u, **pesos)

    return G
