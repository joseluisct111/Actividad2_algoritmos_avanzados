from comun.lector_instancias import cargar_instancia
from comun.grafo import construir_grafo
from comun.conocer_rutas import evaluar_ruta


# Cargamos nuestro escenario de 10 destinos
instancia = cargar_instancia(
    "instancias/escenario_10.json"
)

# Construimos el grafo dirigido
G = construir_grafo(instancia)


# Funcion para mostrar el resultado de una ruta
def mostrar_resultado(nombre, ruta):

    print("\n" + "=" * 70)
    print(nombre)
    print("=" * 70)

    print("Ruta:", " -> ".join(ruta))

    resultado = evaluar_ruta(G, ruta)

    print("Factible:", resultado["factible"])

    if resultado["factible"]:

        print(
            "Distancia total:",
            round(resultado["distancia_total"], 2)
        )

        print(
            "Riesgo acumulado:",
            round(resultado["riesgo_total"], 2)
        )

        print(
            "Consumo total:",
            round(resultado["consumo_total"], 2)
        )

        print(
            "Numero de recargas:",
            resultado["numero_recargas"]
        )

        print(
            "Bateria restante:",
            round(resultado["bateria_restante"], 2)
        )

        print("\nDetalle de los desplazamientos:")

        for trayecto in resultado["trayectos"]:

            origen = trayecto["origen"]
            destino = trayecto["destino"]
            consumo = trayecto["consumo"]
            bateria = trayecto["bateria_restante"]

            print(
                f"{origen:>3} -> {destino:<3} | "
                f"Consumo: {consumo:6.2f} | "
                f"Bateria: {bateria:6.2f} | "
                f"Recarga: {trayecto['recarga']}"
            )

    else:

        print("Motivo:", resultado["motivo"])


# PRUEBA 1: Ruta completa con recarga
ruta1 = [
    "A", "B", "C", "D", "E", "F",
    "K", "R1", "I", "G", "H", "J", "A"
]

mostrar_resultado(
    "PRUEBA 1 - Ruta completa con recarga",
    ruta1
)


# PRUEBA 2: Ruta con una arista prohibida
ruta2 = [
    "A", "E", "B", "C", "D", "F",
    "K", "R1", "I", "G", "H", "J", "A"
]

mostrar_resultado(
    "PRUEBA 2 - Arista prohibida",
    ruta2
)


# PRUEBA 3: Ruta incompleta
ruta3 = ["A", "B", "C", "A"]

mostrar_resultado(
    "PRUEBA 3 - Destinos sin visitar",
    ruta3
)


# PRUEBA 4: Ruta completa sin recargar
ruta4 = [
    "A", "B", "C", "D", "E", "F",
    "K", "I", "G", "H", "J", "A"
]

mostrar_resultado(
    "PRUEBA 4 - Bateria insuficiente",
    ruta4
)
