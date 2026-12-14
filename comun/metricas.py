import tracemalloc

from time import perf_counter


# =====================================================
# MEDIR EL RENDIMIENTO DE UN ALGORITMO
# =====================================================

# Utilizamos esta funcion para poder medir los tres
# algoritmos de la misma manera
def medir_algoritmo(algoritmo, G, **parametros):

    # Iniciamos el seguimiento de la memoria
    tracemalloc.start()

    # Guardamos el instante de inicio
    inicio = perf_counter()

    try:

        # Ejecutamos el algoritmo con el grafo
        # y sus parametros correspondientes
        resultado = algoritmo(G, **parametros)

        # Calculamos el tiempo de ejecucion
        tiempo_total = perf_counter() - inicio

        # Obtenemos la memoria actual y el pico de memoria
        memoria_actual, memoria_pico = (
            tracemalloc.get_traced_memory()
        )

    finally:

        # Detenemos el seguimiento de la memoria
        # aunque se produzca algun error
        tracemalloc.stop()

    # Añadimos las metricas al resultado del algoritmo
    resultado["tiempo_segundos"] = tiempo_total

    # Convertimos el tiempo a milisegundos
    resultado["tiempo_ms"] = tiempo_total * 1000

    # Convertimos los bytes a KiB
    resultado["memoria_actual_kib"] = (
        memoria_actual / 1024
    )

    resultado["memoria_pico_kib"] = (
        memoria_pico / 1024
    )

    return resultado
