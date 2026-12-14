import tracemalloc
from time import perf_counter
from threading import Lock


# Evitamos que dos llamadas a esta funcion midan memoria a la vez
_bloqueo_medicion = Lock()


# =====================================================
# MEDIR EL RENDIMIENTO DE UN ALGORITMO
# =====================================================

def medir_algoritmo(algoritmo, G, **parametros):

    with _bloqueo_medicion:

        # No debemos detener un seguimiento iniciado por otro modulo
        if tracemalloc.is_tracing():
            raise RuntimeError("Ya existe una medicion de memoria activa")

        # PRIMERA EJECUCION: medimos el tiempo sin tracemalloc
        inicio = perf_counter()
        resultado = algoritmo(G, **parametros)
        tiempo_total = perf_counter() - inicio

        # SEGUNDA EJECUCION: medimos la memoria con los mismos parametros
        # Los algoritmos utilizan el grafo como entrada de solo lectura
        tracemalloc.start()
        try:
            inicio_memoria = perf_counter()
            resultado_memoria = algoritmo(G, **parametros)
            tiempo_memoria = perf_counter() - inicio_memoria
            memoria_actual, memoria_pico = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()

        # Conservamos los resultados y el Pareto de la primera ejecucion
        resultado["tiempo_segundos"] = tiempo_total
        resultado["tiempo_ms"] = tiempo_total * 1000
        resultado["memoria_actual_kib"] = memoria_actual / 1024
        resultado["memoria_pico_kib"] = memoria_pico / 1024

        # Guardamos las diferencias entre las dos ejecuciones
        resultado["tiempo_con_tracemalloc_ms"] = tiempo_memoria * 1000
        resultado["factor_sobrecarga_tracemalloc"] = (
            tiempo_memoria / tiempo_total if tiempo_total > 0 else None
        )
        resultado["nodos_explorados_medicion_memoria"] = (
            resultado_memoria.get("nodos_explorados")
        )
        resultado["busqueda_completa_medicion_memoria"] = (
            resultado_memoria.get("busqueda_completa")
        )
        resultado["tiempo_agotado_medicion_memoria"] = (
            resultado_memoria.get("tiempo_agotado")
        )
        resultado["factible_medicion_memoria"] = resultado_memoria.get("factible")
        resultado["total_pareto_medicion_memoria"] = len(
            resultado_memoria.get("pareto", [])
        )
        resultado["metodologia_medicion"] = "Tiempo y memoria en ejecuciones separadas"

        return resultado
