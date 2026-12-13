from matplotlib.figure import Figure


# =====================================================
# DIBUJAR LOS DIFERENTES TIPOS DE NODOS
# =====================================================

def dibujar_nodos(ax, nodes, base, estaciones_recarga):

    etiquetas = set()

    for nid, (x, y) in nodes.items():

        # Identificamos la base
        if nid == base:

            color = "orange"
            marcador = "s"
            tipo = "Base"

        # Identificamos las estaciones de recarga
        elif nid in estaciones_recarga:

            color = "green"
            marcador = "D"
            tipo = "Estacion de recarga"

        # Identificamos los destinos
        else:

            color = "#2E74B5"
            marcador = "o"
            tipo = "Destino"

        # Evitamos repetir las etiquetas de la leyenda
        etiqueta = tipo if tipo not in etiquetas else None

        ax.scatter(
            x, y,
            color=color,
            marker=marcador,
            s=50,
            label=etiqueta,
            zorder=3
        )

        ax.text(x + 0.05, y + 0.05, nid)

        etiquetas.add(tipo)


# =====================================================
# REPRESENTAR EL ESCENARIO ORIGINAL
# =====================================================

def plot_scenario(
        nodes,
        nofly_polygons,
        base=None,
        estaciones_recarga=None):

    if estaciones_recarga is None:
        estaciones_recarga = []

    fig = Figure(figsize=(9, 4))
    ax = fig.subplots()

    ax.grid(True)

    # Dibujamos los poligonos no-fly
    for poly in nofly_polygons:

        xs = [p[0] for p in poly] + [poly[0][0]]
        ys = [p[1] for p in poly] + [poly[0][1]]

        ax.fill(
            xs, ys,
            color="red",
            alpha=0.15,
            label="No-fly"
            if poly is nofly_polygons[0] else None
        )

    # Dibujamos los nodos
    dibujar_nodos(
        ax, nodes, base, estaciones_recarga
    )

    ax.set_title(
        "Escenario base: nodos y zonas no-fly"
    )

    ax.set_xlabel("")
    ax.set_ylabel("")

    ax.set_aspect("equal", "box")

    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.10),
        ncol=4,
        frameon=False
    )

    fig.tight_layout()

    return fig


# =====================================================
# REPRESENTAR LAS ARISTAS DEL ESCENARIO
# =====================================================

def plot_edges(
        nodes,
        nofly_polygons,
        allowed_edges,
        blocked_edges,
        base=None,
        estaciones_recarga=None):

    if estaciones_recarga is None:
        estaciones_recarga = []

    fig = Figure(figsize=(9, 4))
    ax = fig.subplots()

    ax.grid(True)

    # Dibujamos las zonas no-fly
    for poly in nofly_polygons:

        xs = [p[0] for p in poly] + [poly[0][0]]
        ys = [p[1] for p in poly] + [poly[0][1]]

        ax.fill(
            xs, ys,
            color="red",
            alpha=0.15,
            label="No-fly"
            if poly is nofly_polygons[0] else None
        )

    # Dibujamos las aristas permitidas
    for i, (u, v) in enumerate(allowed_edges):

        x1, y1 = nodes[u]
        x2, y2 = nodes[v]

        ax.plot(
            [x1, x2],
            [y1, y2],
            color="green",
            linewidth=1,
            label="Permitidas" if i == 0 else None
        )

    # Dibujamos las aristas prohibidas
    for i, (u, v) in enumerate(blocked_edges):

        x1, y1 = nodes[u]
        x2, y2 = nodes[v]

        ax.plot(
            [x1, x2],
            [y1, y2],
            color="red",
            linestyle="--",
            linewidth=1.5,
            label="Prohibidas" if i == 0 else None
        )

    # Dibujamos los nodos
    dibujar_nodos(
        ax, nodes, base, estaciones_recarga
    )

    if blocked_edges:

        ax.set_title(
            "Aristas permitidas y prohibidas"
        )

    else:

        ax.set_title("Grafo navegable")

    ax.set_xlabel("")
    ax.set_ylabel("")

    ax.set_aspect("equal", "box")

    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.10),
        ncol=3,
        frameon=False
    )

    fig.tight_layout()

    return fig


# =====================================================
# REPRESENTAR UNA RUTA COMPLETA
# =====================================================

# Funcion propia para visualizar las rutas obtenidas
# por los diferentes algoritmos
def plot_ruta(
        nodes,
        nofly_polygons,
        resultado,
        base,
        estaciones_recarga,
        titulo="Ruta del dron"):

    # Solo representamos rutas factibles
    if not resultado["factible"]:

        raise ValueError(
            "No se puede representar una ruta no factible"
        )

    fig = Figure(figsize=(9, 5))
    ax = fig.subplots()

    ax.grid(True)

    # Dibujamos los poligonos no-fly
    for poly in nofly_polygons:

        xs = [p[0] for p in poly] + [poly[0][0]]
        ys = [p[1] for p in poly] + [poly[0][1]]

        ax.fill(
            xs, ys,
            color="red",
            alpha=0.15,
            label="No-fly"
            if poly is nofly_polygons[0] else None
        )

    # Definimos los colores de los tramos
    colores = [
        "#2E74B5",
        "green",
        "purple",
        "darkorange",
        "brown"
    ]

    tramo = 0

    etiquetas = set()

    # Recorremos los desplazamientos de la ruta
    for trayecto in resultado["trayectos"]:

        u = trayecto["origen"]
        v = trayecto["destino"]

        x1, y1 = nodes[u]
        x2, y2 = nodes[v]

        # Seleccionamos el color del tramo actual
        color = colores[tramo % len(colores)]

        if tramo == 0:

            tipo = "Salida de la base"

        else:

            tipo = f"Despues de recarga {tramo}"

        # Evitamos repetir las etiquetas
        etiqueta = tipo if tipo not in etiquetas else None

        # Dibujamos la linea del desplazamiento
        ax.plot(
            [x1, x2],
            [y1, y2],
            color=color,
            linewidth=2,
            label=etiqueta,
            zorder=2
        )

        etiquetas.add(tipo)

        # Calculamos una posicion intermedia
        # para dibujar la flecha de direccion
        inicio_x = x1 + (x2 - x1) * 0.40
        inicio_y = y1 + (y2 - y1) * 0.40

        final_x = x1 + (x2 - x1) * 0.60
        final_y = y1 + (y2 - y1) * 0.60

        # Dibujamos el sentido del desplazamiento
        ax.annotate(
            "",
            xy=(final_x, final_y),
            xytext=(inicio_x, inicio_y),
            arrowprops={
                "arrowstyle": "->",
                "color": color,
                "lw": 1.8
            },
            zorder=4
        )

        # Cambiamos el color despues de cada recarga
        if trayecto["recarga"]:

            tramo += 1

    # Dibujamos todos los nodos del escenario
    dibujar_nodos(
        ax,
        nodes,
        base,
        estaciones_recarga
    )

    # Obtenemos las metricas de la ruta
    distancia = resultado["distancia_total"]
    riesgo = resultado["riesgo_total"]
    recargas = resultado["numero_recargas"]
    bateria = resultado["bateria_restante"]

    # Mostramos las metricas en la cabecera
    ax.set_title(
        f"{titulo}\n"
        f"Distancia: {distancia:.2f} | "
        f"Riesgo: {riesgo:.2f} | "
        f"Recargas: {recargas} | "
        f"Bateria final: {bateria:.2f}",
        fontsize=10
    )

    ax.set_xlabel("")
    ax.set_ylabel("")

    ax.set_aspect("equal", "box")

    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.10),
        ncol=3,
        frameon=False,
        fontsize=8
    )

    fig.tight_layout()

    return fig
