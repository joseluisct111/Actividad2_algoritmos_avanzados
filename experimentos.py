import json
import csv
import os
import platform
import subprocess
import hashlib
from importlib.metadata import version, PackageNotFoundError

from pathlib import Path
from datetime import datetime
from statistics import mean, stdev
from threading import RLock

# Importamos nuestros modulos comunes
from comun.lector_instancias import cargar_instancia
from comun.grafo import construir_grafo
from comun.metricas import medir_algoritmo
from comun.hipervolumen import obtener_referencia, calcular_hipervolumen
from comun.diversidad import obtener_limites, calcular_diversidad

# Importamos los tres algoritmos
from exact_bb.branch_and_bound import branch_and_bound

from geo_heuristic.heuristica_geometrica import (
    heuristica_geometrica
)

from metaheuristic.simulated_annealing import (
    simulated_annealing
)


# =====================================================
# CONFIGURACION DE LOS EXPERIMENTOS
# =====================================================

RUTA_PROYECTO = Path(__file__).resolve().parent

RUTA_INSTANCIAS = RUTA_PROYECTO / "instancias"

RUTA_RESULTADOS = RUTA_PROYECTO / "resultados"

ESCENARIOS = [10, 15, 20, 25]

ALGORITMOS = [
    "exact_bb",
    "geo_heuristic",
    "metaheuristic"
]

NUMERO_REPLICAS = 5

SEMILLA_INICIAL = 42

TIEMPO_MAXIMO_BB = 10

INTENTOS_HG = 500

INTENTOS_INICIALES_SA = 500


# =====================================================
# REGISTRAR EL ENTORNO DE LAS PRUEBAS
# =====================================================

def obtener_entorno():

    # Registramos el equipo donde se ejecuta Flask, no el navegador.
    entorno = {
        "sistema_operativo": platform.system(),
        "version_sistema": platform.version(),
        "arquitectura": platform.machine(),
        "version_python": platform.python_version(),
        "implementacion_python": platform.python_implementation(),
        "procesador": platform.processor() or None,
        "procesadores_logicos": os.cpu_count(),
        "ram_instalada_gib": None,
        "versiones_librerias": {}
    }

    # En Windows consultamos el hardware mediante PowerShell.
    if platform.system() == "Windows":
        consulta = (
            "$cpu = Get-CimInstance Win32_Processor; "
            "$ram = Get-CimInstance Win32_PhysicalMemory; "
            "@{procesador=($cpu.Name -join '; '); "
            "ram_bytes=($ram | Measure-Object Capacity -Sum).Sum} "
            "| ConvertTo-Json -Compress"
        )
        try:
            salida = subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", consulta],
                capture_output=True, text=True, errors="replace", timeout=10, check=True
            )
            datos = json.loads(salida.stdout)
            entorno["procesador"] = datos.get("procesador") or entorno["procesador"]
            if datos.get("ram_bytes"):
                entorno["ram_instalada_gib"] = round(datos["ram_bytes"] / 1024**3, 2)
        except (OSError, ValueError, subprocess.SubprocessError):
            # Si no podemos consultar el hardware, dejamos el dato sin informar.
            pass

    for nombre in ["Flask", "networkx", "numpy", "pandas", "matplotlib"]:
        try:
            entorno["versiones_librerias"][nombre] = version(nombre)
        except PackageNotFoundError:
            entorno["versiones_librerias"][nombre] = None

    return entorno


# =====================================================
# EJECUTAR UN ALGORITMO
# =====================================================

def ejecutar_algoritmo(G, algoritmo, semilla):

    # Utilizamos los mismos parametros que
    # hemos probado en nuestra aplicacion Flask

    if algoritmo == "exact_bb":

        return medir_algoritmo(
            branch_and_bound,
            G,
            tiempo_maximo=TIEMPO_MAXIMO_BB
        )

    elif algoritmo == "geo_heuristic":

        return medir_algoritmo(
            heuristica_geometrica,
            G,
            intentos=INTENTOS_HG,
            semilla=semilla
        )

    elif algoritmo == "metaheuristic":

        return medir_algoritmo(
            simulated_annealing,
            G,
            temperatura_inicial=1.0,
            temperatura_minima=0.001,
            factor_enfriamiento=0.95,
            iteraciones_por_temperatura=10,
            intentos_vecino=50,
            intentos_iniciales=INTENTOS_INICIALES_SA,
            semilla=semilla,
            peso_distancia=0.4,
            peso_riesgo=0.4,
            peso_recargas=0.2
        )

    raise ValueError("Algoritmo no reconocido")


# =====================================================
# OBTENER LOS RESULTADOS DE UNA REPLICA
# =====================================================

def obtener_resultados(
    resultado,
    numero_destinos,
    algoritmo,
    replica,
    semilla
):

    pareto = resultado.get("pareto", [])

    # Obtenemos la ruta de menor distancia
    mejor_ruta = resultado.get("mejor_ruta")

    # Calculamos los mejores valores de cada objetivo
    # de manera independiente
    distancia_minima = None

    riesgo_minimo = None

    recargas_minimas = None

    if pareto:

        distancia_minima = min(
            solucion["distancia_total"]
            for solucion in pareto
        )

        riesgo_minimo = min(
            solucion["riesgo_total"]
            for solucion in pareto
        )

        recargas_minimas = min(
            solucion["numero_recargas"]
            for solucion in pareto
        )

    return {
        "destinos": numero_destinos,

        "algoritmo": algoritmo,

        "replica": replica,

        "semilla": (
            None if algoritmo == "exact_bb"
            else semilla
        ),

        "factible": resultado["factible"],

        "tiempo_ms": resultado["tiempo_ms"],

        "memoria_pico_kib":
            resultado["memoria_pico_kib"],

        # Conservamos las metricas de las dos ejecuciones por separado.
        "metodologia_medicion": resultado.get("metodologia_medicion"),
        "tiempo_con_tracemalloc_ms": resultado.get("tiempo_con_tracemalloc_ms"),
        "factor_sobrecarga_tracemalloc": resultado.get("factor_sobrecarga_tracemalloc"),
        "nodos_explorados": resultado.get("nodos_explorados"),
        "nodos_explorados_medicion_memoria": resultado.get("nodos_explorados_medicion_memoria"),
        "busqueda_completa_medicion_memoria": resultado.get("busqueda_completa_medicion_memoria"),
        "tiempo_agotado_medicion_memoria": resultado.get("tiempo_agotado_medicion_memoria"),
        "factible_medicion_memoria": resultado.get("factible_medicion_memoria"),
        "total_pareto_medicion_memoria": resultado.get("total_pareto_medicion_memoria"),

        "distancia_minima": distancia_minima,

        "riesgo_minimo": riesgo_minimo,

        "recargas_minimas": recargas_minimas,

        "riesgo_mejor_distancia": (
            mejor_ruta["riesgo_total"]
            if mejor_ruta else None
        ),

        "recargas_mejor_distancia": (
            mejor_ruta["numero_recargas"]
            if mejor_ruta else None
        ),

        "total_pareto": len(pareto),

        "soluciones_encontradas":
            resultado.get("soluciones_encontradas", 0),

        "busqueda_completa":
            resultado.get("busqueda_completa"),

        "tiempo_agotado":
            resultado.get("tiempo_agotado"),

        "tiempo_inicializacion_ms": (
            resultado["tiempo_inicializacion"] * 1000
            if "tiempo_inicializacion" in resultado
            else None
        ),

        "tiempo_busqueda_ms": (
            resultado["tiempo_busqueda"] * 1000
            if "tiempo_busqueda" in resultado
            else None
        )
    }


# =====================================================
# GUARDAR UN ARCHIVO JSON
# =====================================================

def guardar_json(ruta_archivo, datos):

    # Utilizamos un archivo temporal para evitar
    # dejar un JSON incompleto durante la escritura
    ruta_temporal = ruta_archivo.with_suffix(".tmp")

    with open(
        ruta_temporal,
        "w",
        encoding="utf-8"
    ) as archivo:

        json.dump(
            datos,
            archivo,
            indent=4,
            ensure_ascii=False
        )

    ruta_temporal.replace(ruta_archivo)


# =====================================================
# GUARDAR LOS RESULTADOS EN CSV
# =====================================================

def guardar_csv(ruta_archivo, resultados):

    if not resultados:

        return

    # Obtenemos los nombres de las columnas
    columnas = list(resultados[0].keys())

    ruta_temporal = ruta_archivo.with_suffix(".tmp")

    with open(
        ruta_temporal,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as archivo:

        escritor = csv.DictWriter(
            archivo,
            fieldnames=columnas,
            delimiter=";"
        )

        escritor.writeheader()

        escritor.writerows(resultados)

    ruta_temporal.replace(ruta_archivo)


# =====================================================
# CALCULAR LA MEDIA DE UN INDICADOR
# =====================================================

def calcular_media(resultados, indicador):

    # No incluimos los valores que no existen
    valores = [
        resultado[indicador]
        for resultado in resultados
        if resultado.get(indicador) is not None
    ]

    if not valores:

        return None

    return mean(valores)


# =====================================================
# CALCULAR LA DESVIACION TIPICA
# =====================================================

def calcular_desviacion(resultados, indicador):

    valores = [
        resultado[indicador]
        for resultado in resultados
        if resultado.get(indicador) is not None
    ]

    # Necesitamos al menos dos mediciones
    if len(valores) < 2:

        return None

    return stdev(valores)


# =====================================================
# CALCULAR EL RESUMEN DE LOS EXPERIMENTOS
# =====================================================

def calcular_resumen(resultados):

    resumen = []

    for numero_destinos in ESCENARIOS:

        for algoritmo in ALGORITMOS:

            # Agrupamos las replicas del mismo
            # escenario y algoritmo
            replicas = [
                resultado
                for resultado in resultados
                if (
                    resultado["destinos"] == numero_destinos
                    and resultado["algoritmo"] == algoritmo
                )
            ]

            if not replicas:

                continue

            replicas_factibles = [
                resultado
                for resultado in replicas
                if resultado["factible"]
            ]

            # Calculamos la memoria maxima registrada
            memoria_maxima = max(
                resultado["memoria_pico_kib"]
                for resultado in replicas
            )

            resumen.append({

                "destinos": numero_destinos,

                "algoritmo": algoritmo,

                "replicas": len(replicas),

                "replicas_factibles":
                    len(replicas_factibles),

                "porcentaje_factibles": (
                    len(replicas_factibles) /
                    len(replicas) * 100
                ),

                "tiempo_medio_ms": calcular_media(
                    replicas,
                    "tiempo_ms"
                ),

                "tiempo_desviacion_ms": calcular_desviacion(
                    replicas,
                    "tiempo_ms"
                ),

                "memoria_media_kib": calcular_media(
                    replicas,
                    "memoria_pico_kib"
                ),

                "memoria_maxima_kib": memoria_maxima,

                "tiempo_medio_con_tracemalloc_ms": calcular_media(
                    replicas, "tiempo_con_tracemalloc_ms"
                ),
                "factor_sobrecarga_medio": calcular_media(
                    replicas, "factor_sobrecarga_tracemalloc"
                ),
                "nodos_explorados_medios": calcular_media(
                    replicas, "nodos_explorados"
                ),
                "nodos_explorados_medios_medicion_memoria": calcular_media(
                    replicas, "nodos_explorados_medicion_memoria"
                ),

                "distancia_minima_media": calcular_media(
                    replicas_factibles,
                    "distancia_minima"
                ),

                "riesgo_minimo_medio": calcular_media(
                    replicas_factibles,
                    "riesgo_minimo"
                ),

                "recargas_minimas_media": calcular_media(
                    replicas_factibles,
                    "recargas_minimas"
                ),

                "hipervolumen_medio": calcular_media(replicas, "hipervolumen"),
                "diversidad_media": calcular_media(replicas_factibles, "diversidad"),
                "pareto_medio": calcular_media(
                    replicas,
                    "total_pareto"
                ),

                "busquedas_completas": (
                    sum(
                        resultado["busqueda_completa"] is True
                        for resultado in replicas
                    )
                    if algoritmo == "exact_bb"
                    else None
                ),

                "tiempos_agotados": (
                    sum(
                        resultado["tiempo_agotado"] is True
                        for resultado in replicas
                    )
                    if algoritmo == "exact_bb"
                    else None
                )
            })

    return resumen


# =====================================================
# CALCULAR LA CALIDAD DE LOS FRENTES POR ESCENARIO
# =====================================================

def calcular_calidad(carpeta, resultados):

    # Leemos los frentes ya guardados, sin ejecutar los algoritmos otra vez.
    filas = [dict(datos) for datos in resultados]
    referencias = {}
    for n in sorted({datos["destinos"] for datos in filas}):
        grupo = [datos for datos in filas if datos["destinos"] == n]
        frentes = []
        for datos in grupo:
            nombre = (f"n{n}_{datos['algoritmo']}_"
                      f"replica_{datos['replica']}.json")
            with open(carpeta / "detalle" / nombre, encoding="utf-8") as archivo:
                detalle = json.load(archivo)
            frentes.append(detalle["resultado"].get("pareto", []))

        puntos = [solucion for frente in frentes for solucion in frente]
        referencia = obtener_referencia(frentes) if puntos else None
        limites = obtener_limites(puntos)
        referencias[str(n)] = {"referencia_hipervolumen": referencia,
                               "limites_diversidad": limites}

        # Aplicamos la misma referencia y los mismos limites a todas las replicas.
        for datos, frente in zip(grupo, frentes):
            datos["hipervolumen"] = (
                calcular_hipervolumen(frente, referencia) if referencia else 0.0
            )
            datos["diversidad"] = calcular_diversidad(frente, limites)

    return filas, referencias


# =====================================================
# MOSTRAR LOS RESULTADOS DE UNA REPLICA
# =====================================================

def mostrar_resultado(resultado):

    print(
        "Factible:",
        "Si" if resultado["factible"] else "No"
    )

    print(
        "Tiempo:",
        round(resultado["tiempo_ms"], 2),
        "ms"
    )

    print(
        "Memoria pico:",
        round(resultado["memoria_pico_kib"], 2),
        "KiB"
    )

    print(
        "Distancia minima:",
        resultado["distancia_minima"]
    )

    print(
        "Riesgo minimo:",
        resultado["riesgo_minimo"]
    )

    print(
        "Recargas minimas:",
        resultado["recargas_minimas"]
    )

    print(
        "Soluciones Pareto:",
        resultado["total_pareto"]
    )

    if resultado["algoritmo"] == "exact_bb":

        print(
            "Busqueda completa:",
            resultado["busqueda_completa"]
        )


# =====================================================
# PREPARAR Y EJECUTAR LOS EXPERIMENTOS DESDE FLASK
# =====================================================

# Solo permitimos una medicion a la vez dentro del proceso.
# Flask debera utilizar este mismo bloqueo en /ejecutar.
bloqueo_medicion = RLock()


class Experimento:

    def __init__(self, escenarios, algoritmos, numero_replicas=5):

        # Comprobamos los parametros antes de crear archivos
        if not escenarios or any(type(n) is not int or n not in ESCENARIOS for n in escenarios):
            raise ValueError("Escenarios no validos")
        if not algoritmos or any(a not in ALGORITMOS for a in algoritmos):
            raise ValueError("Algoritmos no validos")
        if type(numero_replicas) is not int or not 1 <= numero_replicas <= 10:
            raise ValueError("El numero de replicas debe estar entre 1 y 10")

        escenarios = list(dict.fromkeys(escenarios))
        algoritmos = list(dict.fromkeys(algoritmos))

        # Cargamos los grafos antes de iniciar las mediciones
        self.grafos = {}
        for n in escenarios:
            instancia = cargar_instancia(RUTA_INSTANCIAS / f"escenario_{n}.json")
            self.grafos[n] = construir_grafo(instancia)

        fecha = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        self.carpeta = RUTA_RESULTADOS / ("experimento_" + fecha)
        self.carpeta.mkdir(parents=True, exist_ok=False)
        (self.carpeta / "detalle").mkdir()

        self.identificador = self.carpeta.name
        self.resultados = []
        self.bloqueo = RLock()
        self.error = None

        # Cada tarea representa una replica de un algoritmo
        self.tareas = [
            (n, algoritmo, replica)
            for n in escenarios
            for algoritmo in algoritmos
            for replica in range(1, numero_replicas + 1)
        ]

        self.configuracion = {
            "escenarios": escenarios,
            "algoritmos": algoritmos,
            "numero_replicas": numero_replicas,
            "semilla_inicial": SEMILLA_INICIAL,
            "tiempo_maximo_bb": TIEMPO_MAXIMO_BB,
            "intentos_hg": INTENTOS_HG,
            "intentos_iniciales_sa": INTENTOS_INICIALES_SA,
            "temperatura_inicial_sa": 1.0,
            "temperatura_minima_sa": 0.001,
            "factor_enfriamiento_sa": 0.95,
            "iteraciones_por_temperatura_sa": 10,
            "intentos_vecino_sa": 50,
            "pesos_sa": [0.4, 0.4, 0.2],
            "maximo_recargas_sa": "Recargas iniciales + 2",
            "medicion": "Tiempo y memoria en ejecuciones separadas",
            "ejecuciones_internas_por_replica": 2,
            "tiempo": "perf_counter sin tracemalloc; incluye inicializacion del algoritmo",
            "memoria": "Pico de asignaciones Python con tracemalloc en segunda ejecucion",
            "pareto": "Se conserva el frente de la primera ejecucion sin instrumentacion",
            "limite_bb": "10 segundos en cada ejecucion; pueden variar los nodos explorados",
            "construccion_grafo": "Excluida de ambas mediciones",
            "semillas": [SEMILLA_INICIAL + i for i in range(numero_replicas)],
            "entorno": obtener_entorno(),
            "sha256_instancias": {
                f"escenario_{n}.json": hashlib.sha256(
                    (RUTA_INSTANCIAS / f"escenario_{n}.json").read_bytes()
                ).hexdigest() for n in escenarios
            },
            "hipervolumen": "2D distancia y riesgo; referencia comun +10 %",
            "diversidad": "2D distancia media euclidea normalizada; limites comunes",
            "calidad": "Provisional hasta completar todas las replicas del escenario"
        }
        guardar_json(self.carpeta / "configuracion.json", self.configuracion)
        guardar_json(self.carpeta / "resultados_replicas.json", [])
        guardar_json(self.carpeta / "resumen_experimentos.json", [])

    def obtener_estado(self):

        # Devolvemos datos sencillos que Flask puede convertir en JSON
        with self.bloqueo:
            realizadas = len(self.resultados)
            total = len(self.tareas)
            siguiente = None
            if realizadas < total:
                n, algoritmo, replica = self.tareas[realizadas]
                siguiente = {"destinos": n, "algoritmo": algoritmo, "replica": replica}

            return {
                "identificador": self.identificador,
                "realizadas": realizadas,
                "total": total,
                "porcentaje": realizadas * 100 / total,
                "finalizado": realizadas == total,
                "siguiente": siguiente,
                "error": self.error
            }

    def ejecutar_siguiente(self):

        # Una llamada ejecuta una sola replica, nunca todo el experimento
        with self.bloqueo:
            indice = len(self.resultados)
            if indice >= len(self.tareas):
                return {"estado": self.obtener_estado(), "resultado": None}

            n, algoritmo, replica = self.tareas[indice]
            semilla = SEMILLA_INICIAL + replica - 1
            self.error = None

            try:
                # tracemalloc es compartido por todo el proceso
                with bloqueo_medicion:
                    resultado = ejecutar_algoritmo(self.grafos[n], algoritmo, semilla)

                datos = obtener_resultados(resultado, n, algoritmo, replica, semilla)
                nombre = f"n{n}_{algoritmo}_replica_{replica}.json"
                guardar_json(self.carpeta / "detalle" / nombre,
                             {"metricas": datos, "resultado": resultado})

                # Guardamos primero en disco y despues avanzamos el contador
                nuevos = self.resultados + [datos]
                nuevos, referencias = calcular_calidad(self.carpeta, nuevos)
                guardar_json(self.carpeta / "referencias_calidad.json", referencias)
                datos = nuevos[-1]
                resumen = calcular_resumen(nuevos)
                guardar_csv(self.carpeta / "resultados_replicas.csv", nuevos)
                guardar_json(self.carpeta / "resultados_replicas.json", nuevos)
                guardar_csv(self.carpeta / "resumen_experimentos.csv", resumen)
                guardar_json(self.carpeta / "resumen_experimentos.json", resumen)
                self.resultados = nuevos

            except Exception as error:
                self.error = str(error)
                raise

            return {"estado": self.obtener_estado(), "resultado": datos}

    def obtener_resultados(self):

        # No repetimos las busquedas para consultar los resultados
        with self.bloqueo:
            return {
                "estado": self.obtener_estado(),
                "configuracion": self.configuracion,
                "replicas": list(self.resultados),
                "resumen": calcular_resumen(self.resultados),
                "calidad_provisional": len(self.resultados) < len(self.tareas)
            }


# Podemos analizar un experimento anterior desde Flask sin repetir las busquedas.
def analizar_experimento_guardado(carpeta):
    carpeta = Path(carpeta)
    with open(carpeta / "resultados_replicas.json", encoding="utf-8") as archivo:
        filas = json.load(archivo)
    filas, referencias = calcular_calidad(carpeta, filas)
    resumen = calcular_resumen(filas)
    guardar_json(carpeta / "referencias_calidad.json", referencias)
    guardar_json(carpeta / "resultados_replicas.json", filas)
    guardar_csv(carpeta / "resultados_replicas.csv", filas)
    guardar_json(carpeta / "resumen_experimentos.json", resumen)
    guardar_csv(carpeta / "resumen_experimentos.csv", resumen)
    return {"replicas": filas, "resumen": resumen, "referencias": referencias}


# Este modulo no tiene un main propio.
# El unico punto de entrada sera aplicacion/app.py.
