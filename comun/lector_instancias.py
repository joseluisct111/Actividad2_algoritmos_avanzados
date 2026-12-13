import json


# Funcion para leer los datos de un archivo JSON
def cargar_instancia(ruta_archivo):

    # Abrimos el archivo que contiene el escenario
    with open(ruta_archivo, "r", encoding="utf-8") as archivo:

        # Cargamos los datos del JSON
        instancia = json.load(archivo)

    # Devolvemos los datos para poder trabajar con ellos
    return instancia
