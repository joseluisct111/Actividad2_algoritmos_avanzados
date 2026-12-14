from flask import (
    Flask,
    render_template,
    send_file,
    abort,
    request,
    jsonify
)
from comun.metricas import medir_algoritmo
from pathlib import Path
from io import BytesIO
from exact_bb.branch_and_bound import branch_and_bound
from geo_heuristic.heuristica_geometrica import heuristica_geometrica
from metaheuristic.simulated_annealing import simulated_annealing

# Importamos nuestros modulos comunes
from comun.lector_instancias import cargar_instancia

from comun.visualizar_escenario import (
    plot_scenario,
    plot_edges,
    plot_ruta
)

from comun.grafo import (
    clasificar_aristas,
    calcular_pesos_aristas,
    construir_grafo
)

from comun.conocer_rutas import evaluar_ruta


# Creamos la aplicacion Flask
app = Flask(__name__)


# Definimos las rutas del proyecto
ruta_proyecto = Path(__file__).resolve().parent.parent

ruta_instancias = ruta_proyecto / "instancias"


# Rutas de prueba que hemos comprobado previamente
rutas_prueba = {
    "escenario_10.json": [
        "A", "B", "C", "D", "E", "F",
        "K", "R1", "I", "G", "H", "J", "A"
    ]
}


# =====================================================
# OBTENER LAS INSTANCIAS DISPONIBLES
# =====================================================

def obtener_instancias():

    instancias = []

    for archivo in sorted(ruta_instancias.glob("*.json")):

        instancias.append(archivo.name)

    return instancias


# =====================================================
# PAGINA PRINCIPAL
# =====================================================

@app.route("/")
def inicio():

    instancias = obtener_instancias()

    return render_template(
        "index.html",
        instancias=instancias
    )


# =====================================================
# MOSTRAR EL ESCENARIO ORIGINAL
# =====================================================

@app.route("/escenario/<nombre>")
def mostrar_escenario(nombre):

    if nombre not in obtener_instancias():
        abort(404)

    # Cargamos el archivo JSON
    ruta_archivo = ruta_instancias / nombre
    instancia = cargar_instancia(ruta_archivo)

    # Obtenemos los datos del escenario
    nodos = instancia["nodos"]
    poligonos = instancia["poligonos_no_fly"]
    base = instancia["base"]

    estaciones_recarga = instancia.get(
        "estaciones_recarga", []
    )

    # Generamos la representacion grafica
    figura = plot_scenario(
        nodos,
        poligonos,
        base,
        estaciones_recarga
    )

    # Convertimos la figura en una imagen
    imagen = BytesIO()

    figura.savefig(
        imagen,
        format="png",
        dpi=120
    )

    imagen.seek(0)

    return send_file(
        imagen,
        mimetype="image/png"
    )


# =====================================================
# MOSTRAR LAS ARISTAS DEL ESCENARIO
# =====================================================

@app.route("/aristas/<nombre>")
def mostrar_aristas(nombre):

    if nombre not in obtener_instancias():
        abort(404)

    # Obtenemos el tipo de representacion
    representacion = request.args.get(
        "tipo", "todas"
    )

    if representacion not in ("todas", "permitidas"):
        abort(400)

    # Cargamos los datos de la instancia
    ruta_archivo = ruta_instancias / nombre
    instancia = cargar_instancia(ruta_archivo)

    nodos = instancia["nodos"]
    poligonos = instancia["poligonos_no_fly"]
    base = instancia["base"]

    estaciones_recarga = instancia.get(
        "estaciones_recarga", []
    )

    # Clasificamos las aristas
    permitidas, prohibidas = clasificar_aristas(
        nodos,
        poligonos
    )

    # Representamos solo las aristas permitidas
    if representacion == "permitidas":

        figura = plot_edges(
            nodos,
            poligonos,
            permitidas,
            [],
            base,
            estaciones_recarga
        )

        figura.axes[0].set_title(
            "Grafo navegable"
        )

    # Representamos todas las aristas
    else:

        figura = plot_edges(
            nodos,
            poligonos,
            permitidas,
            prohibidas,
            base,
            estaciones_recarga
        )

        figura.axes[0].set_title(
            "Aristas permitidas y prohibidas"
        )

    # Generamos la imagen
    imagen = BytesIO()

    figura.savefig(
        imagen,
        format="png",
        dpi=120
    )

    imagen.seek(0)

    return send_file(
        imagen,
        mimetype="image/png"
    )


# =====================================================
# OBTENER LOS DATOS DEL ESCENARIO
# =====================================================

@app.route("/datos/<nombre>")
def mostrar_datos(nombre):

    if nombre not in obtener_instancias():
        abort(404)

    ruta_archivo = ruta_instancias / nombre
    instancia = cargar_instancia(ruta_archivo)

    nodos = instancia["nodos"]
    base = instancia["base"]

    estaciones_recarga = instancia.get(
        "estaciones_recarga", []
    )

    # Calculamos los destinos de entrega
    destinos = [
        nodo for nodo in nodos
        if nodo != base
        and nodo not in estaciones_recarga
    ]

    # Incorporamos informacion adicional
    instancia["total_nodos"] = len(nodos)

    instancia["total_destinos"] = len(destinos)

    instancia["total_estaciones_recarga"] = len(
        estaciones_recarga
    )

    instancia["total_poligonos"] = len(
        instancia["poligonos_no_fly"]
    )

    # Compatibilidad con escenarios anteriores
    instancia.setdefault("estaciones_recarga", [])
    instancia.setdefault("capacidad_bateria", None)
    instancia.setdefault("consumo_por_distancia", 1)

    # Indicamos si existe una ruta de prueba
    instancia["tiene_ruta_prueba"] = nombre in rutas_prueba

    return jsonify(instancia)


# =====================================================
# OBTENER LOS DATOS Y PESOS DE LAS ARISTAS
# =====================================================

@app.route("/datos_aristas/<nombre>")
def mostrar_datos_aristas(nombre):

    if nombre not in obtener_instancias():
        abort(404)

    ruta_archivo = ruta_instancias / nombre
    instancia = cargar_instancia(ruta_archivo)

    nodos = instancia["nodos"]
    poligonos = instancia["poligonos_no_fly"]

    # Obtenemos los parametros de bateria
    capacidad_bateria = instancia.get(
        "capacidad_bateria"
    )

    consumo_por_distancia = instancia.get(
        "consumo_por_distancia", 1
    )

    # Clasificamos las aristas
    permitidas, prohibidas = clasificar_aristas(
        nodos,
        poligonos
    )

    # Calculamos los pesos
    edge_df = calcular_pesos_aristas(
        nodos,
        poligonos,
        permitidas,
        consumo_por_distancia
    )

    # Convertimos el DataFrame en una lista
    pesos = edge_df.to_dict(orient="records")

    return jsonify({

        "permitidas": permitidas,

        "prohibidas": prohibidas,

        "pesos": pesos,

        "total_permitidas": len(permitidas),

        "total_prohibidas": len(prohibidas),

        "total_aristas": (
            len(permitidas) + len(prohibidas)
        ),

        "total_aristas_dirigidas": (
            len(permitidas) * 2
        ),

        "capacidad_bateria": capacidad_bateria,

        "consumo_por_distancia": consumo_por_distancia

    })


# =====================================================
# OBTENER Y EVALUAR UNA RUTA DE PRUEBA
# =====================================================

def obtener_ruta_prueba(nombre):

    # Comprobamos que existe el escenario
    if nombre not in obtener_instancias():
        abort(404)

    # Comprobamos que tiene una ruta de prueba
    if nombre not in rutas_prueba:

        abort(
            404,
            description="El escenario no tiene ruta de prueba"
        )

    # Cargamos la instancia
    ruta_archivo = ruta_instancias / nombre
    instancia = cargar_instancia(ruta_archivo)

    # Construimos el grafo dirigido
    G = construir_grafo(instancia)

    # Obtenemos la ruta de prueba
    ruta = rutas_prueba[nombre]

    # Evaluamos la ruta utilizando nuestra funcion comun
    resultado = evaluar_ruta(G, ruta)

    return instancia, resultado


# =====================================================
# REPRESENTAR GRAFICAMENTE LA RUTA DE PRUEBA
# =====================================================

@app.route("/ruta_prueba/<nombre>")
def mostrar_ruta_prueba(nombre):

    # Obtenemos los resultados de la ruta
    instancia, resultado = obtener_ruta_prueba(nombre)

    # Comprobamos que la ruta es factible
    if not resultado["factible"]:

        abort(
            422,
            description=resultado["motivo"]
        )

    # Obtenemos los datos del escenario
    nodos = instancia["nodos"]
    poligonos = instancia["poligonos_no_fly"]
    base = instancia["base"]

    estaciones_recarga = instancia.get(
        "estaciones_recarga", []
    )

    # Dibujamos la ruta completa
    figura = plot_ruta(
        nodos,
        poligonos,
        resultado,
        base,
        estaciones_recarga,
        titulo="Ruta de prueba del dron"
    )

    # Convertimos la figura en una imagen
    imagen = BytesIO()

    figura.savefig(
        imagen,
        format="png",
        dpi=120
    )

    imagen.seek(0)

    return send_file(
        imagen,
        mimetype="image/png"
    )


# =====================================================
# OBTENER LAS METRICAS DE LA RUTA
# =====================================================

@app.route("/datos_ruta/<nombre>")
def mostrar_datos_ruta(nombre):

    # Obtenemos la evaluacion de la ruta
    instancia, resultado = obtener_ruta_prueba(nombre)

    # Incorporamos la capacidad inicial de bateria
    resultado["capacidad_bateria"] = instancia[
        "capacidad_bateria"
    ]

    resultado["nombre_escenario"] = instancia["nombre"]

    # Devolvemos los resultados a JavaScript
    return jsonify(resultado)
# =====================================================
# EJECUTAR EL ALGORITMO SELECCIONADO
# =====================================================

@app.route("/ejecutar", methods=["POST"])
def ejecutar():

    # Recibimos los datos enviados desde la aplicacion
    datos = request.get_json(silent=True) or {}

    nombre = datos.get("instancia")

    algoritmo = datos.get("algoritmo")

    # Comprobamos que el escenario existe
    if nombre not in obtener_instancias():

        return jsonify({
            "error": "El escenario seleccionado no existe"
        }), 400

    # Comprobamos que el algoritmo esta disponible
    if algoritmo not in (
        "exact_bb",
        "geo_heuristic",
        "metaheuristic"
    ):

        return jsonify({
            "error": "El algoritmo no esta disponible"
        }), 400

    # Cargamos los datos del escenario seleccionado
    instancia = cargar_instancia(
        ruta_instancias / nombre
    )

    # Comprobamos que el escenario tiene los datos
    # necesarios para controlar la autonomia del dron
    if (
        "capacidad_bateria" not in instancia or
        "consumo_por_distancia" not in instancia
    ):

        return jsonify({
            "error": "El escenario no tiene datos de autonomia"
        }), 400

    # Construimos el grafo con las aristas permitidas
    G = construir_grafo(instancia)


    # =================================================
    # EJECUTAR BRANCH AND BOUND
    # =================================================

    if algoritmo == "exact_bb":

        resultado = medir_algoritmo(
            branch_and_bound,
            G,
            tiempo_maximo=10
        )


    # =================================================
    # EJECUTAR LA HEURISTICA GEOMETRICA
    # =================================================

    elif algoritmo == "geo_heuristic":

        resultado = medir_algoritmo(
            heuristica_geometrica,
            G,
            intentos=500,
            semilla=42
        )


    # =================================================
    # EJECUTAR SIMULATED ANNEALING
    # =================================================

    elif algoritmo == "metaheuristic":

        # Utilizamos los parametros que hemos probado
        # previamente con el escenario de 10 destinos
        resultado = medir_algoritmo(
            simulated_annealing,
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
            peso_recargas=0.2
        )


    # =================================================
    # DEVOLVER LOS RESULTADOS
    # =================================================

    # Añadimos los datos del escenario para poder
    # mostrar los resultados en nuestra aplicacion
    resultado["nombre_escenario"] = instancia["nombre"]

    resultado["capacidad_bateria"] = (
        instancia["capacidad_bateria"]
    )

    resultado["instancia"] = nombre

    resultado["codigo_algoritmo"] = algoritmo

    # Devolvemos los resultados en formato JSON
    return jsonify(resultado)
# =====================================================
# VISUALIZAR UNA RUTA OBTENIDA POR LOS ALGORITMOS
# =====================================================

@app.route("/ruta_algoritmo", methods=["POST"])
def mostrar_ruta_algoritmo():

    # Recibimos el escenario y la ruta seleccionada
    datos = request.get_json(silent=True) or {}

    nombre = datos.get("instancia")
    ruta = datos.get("ruta")

    # Comprobamos que existe el escenario
    if nombre not in obtener_instancias():

        return jsonify({
            "error": "El escenario no existe"
        }), 404

    # Comprobamos que hemos recibido una ruta
    if (
        not isinstance(ruta, list) or
        len(ruta) < 2 or
        not all(isinstance(nodo, str) for nodo in ruta)
    ):

        return jsonify({
            "error": "La ruta seleccionada no es valida"
        }), 400

    # Cargamos los datos del escenario
    instancia = cargar_instancia(
        ruta_instancias / nombre
    )

    # Comprobamos que tenemos los datos de la bateria
    if (
        "capacidad_bateria" not in instancia or
        "consumo_por_distancia" not in instancia
    ):

        return jsonify({
            "error": "El escenario no tiene configurada la bateria"
        }), 400

    # Construimos el grafo del escenario
    G = construir_grafo(instancia)

    # Reutilizamos nuestra funcion para comprobar la ruta
    resultado = evaluar_ruta(G, ruta)

    # Solo representamos rutas factibles
    if not resultado["factible"]:

        return jsonify({
            "error": resultado["motivo"]
        }), 422

    # Dibujamos la ruta utilizando la funcion que
    # ya creamos para representar la ruta de prueba
    figura = plot_ruta(
        instancia["nodos"],
        instancia["poligonos_no_fly"],
        resultado,
        instancia["base"],
        instancia.get("estaciones_recarga", []),
        titulo="Ruta obtenida por el algoritmo"
    )

    # Guardamos la imagen en memoria
    imagen = BytesIO()

    figura.savefig(
        imagen,
        format="png",
        dpi=120
    )

    imagen.seek(0)

    # Devolvemos la imagen a la aplicacion
    return send_file(
        imagen,
        mimetype="image/png"
    )

# =====================================================
# ARRANQUE DE LA APLICACION
# =====================================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
