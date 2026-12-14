# Actividad 2 – Diseño Avanzado de Algoritmos

## Descripción

Aplicación web desarrollada en Python para la planificación y optimización de rutas de reparto mediante drones, teniendo en cuenta la distancia, el riesgo, la autonomía de la batería y las zonas de vuelo restringido.

La aplicación permite:

- Visualizar los escenarios y las rutas permitidas.
- Ejecutar Branch-and-Bound, Heurística Geométrica y Simulated Annealing.
- Visualizar las rutas obtenidas y sus frentes de Pareto.
- Realizar experimentos con 10, 15, 20 y 25 destinos.
- Comparar los algoritmos mediante tablas y gráficas.
- Exportar los resultados en formato JSON y CSV.

## Instalación y ejecución

Abrir una terminal en la carpeta principal del proyecto.

Crear el entorno virtual:

    python -m venv .venv

2. Activar el entorno virtual en Windows:

    .\.venv\Scripts\Activate.ps1

3. Instalar las dependencias:

    pip install -r requirements.txt

4. Ejecutar la aplicación:

    python -m aplicacion.app

5. Acceder desde el navegador:

    http://127.0.0.1:5000

Los Json de 10,15,20 y 25 se encuentran en la carpeta instancias.

Los resultados de los experimentos se guardan automáticamente en la carpeta `resultados`.

## Autor

José Luis Rodríguez Rodríguez