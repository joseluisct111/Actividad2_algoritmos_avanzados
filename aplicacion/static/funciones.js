// =====================================================
// ELEMENTOS DE LA APLICACION
// =====================================================

const botonVisualizar = document.getElementById("visualizar");
const selectorInstancia = document.getElementById("instancia");
const graficaEscenario = document.getElementById("grafica-escenario");
const estado = document.getElementById("estado");

// Contenedores de las representaciones
const datosOriginales = document.getElementById("datos-originales");
const datosAristas = document.getElementById("datos-aristas");
const datosRuta = document.getElementById("datos-ruta");

// Tablas del escenario
const tablaNodos = document.getElementById("tabla-nodos");
const tablaNofly = document.getElementById("tabla-nofly");
const tablaAristas = document.getElementById("tabla-aristas");

const resumenAristas = document.getElementById("resumen-aristas");
const tituloAristas = document.getElementById("titulo-aristas");
const cabeceraAristas = document.getElementById("cabecera-aristas");

// Elementos de la ruta
const opcionRutaPrueba = document.getElementById("opcion-ruta-prueba");
const estadoRuta = document.getElementById("estado-ruta");
const secuenciaRuta = document.getElementById("secuencia-ruta");

const tablaMetricasRuta = document.getElementById("tabla-metricas-ruta");
const tablaTrayectos = document.getElementById("tabla-trayectos");
const graficaBateria = document.getElementById("grafica-bateria");

// Opciones de representacion
const opciones = document.querySelectorAll(
    'input[name="representacion"]'
);

// Identificador de la ultima solicitud
let solicitudActual = 0;


// =====================================================
// OBTENER DATOS DESDE FLASK
// =====================================================

async function obtenerDatos(ruta) {

    const respuesta = await fetch(ruta);

    if (!respuesta.ok) {

        throw new Error(
            "Error al obtener los datos: " + respuesta.status
        );

    }

    return await respuesta.json();

}


// =====================================================
// COMPROBAR SI EXISTE UNA RUTA DE PRUEBA
// =====================================================

async function comprobarRutaPrueba() {

    const instancia = selectorInstancia.value;

    opcionRutaPrueba.disabled = true;

    if (!instancia) {
        return;
    }

    try {

        const datos = await obtenerDatos(
            "/datos/" + encodeURIComponent(instancia)
        );

        // Comprobamos que no ha cambiado la instancia
        if (selectorInstancia.value !== instancia) {
            return;
        }

        // Habilitamos la opcion si existe una ruta
        opcionRutaPrueba.disabled = !datos.tiene_ruta_prueba;

        // Si no existe ruta, volvemos al escenario original
        if (
            opcionRutaPrueba.disabled &&
            opcionRutaPrueba.checked
        ) {

            document.querySelector(
                'input[name="representacion"][value="original"]'
            ).checked = true;

        }

    } catch (error) {

        console.error(error);

    }

}


// =====================================================
// CARGAR LOS DATOS DEL ESCENARIO ORIGINAL
// =====================================================

async function cargarDatos(instancia, solicitud) {

    const datos = await obtenerDatos(
        "/datos/" + encodeURIComponent(instancia)
    );

    if (solicitud !== solicitudActual) {
        return;
    }

    tablaNodos.replaceChildren();
    tablaNofly.replaceChildren();

    const estacionesRecarga = datos.estaciones_recarga || [];

    // Recorremos los nodos
    for (const [nodo, coordenadas] of Object.entries(datos.nodos)) {

        let tipo;
        let color;

        if (nodo === datos.base) {

            tipo = "Base";
            color = "#d97706";

        } else if (estacionesRecarga.includes(nodo)) {

            tipo = "Estación de recarga";
            color = "green";

        } else {

            tipo = "Destino";
            color = "#2E74B5";

        }

        const fila = tablaNodos.insertRow();

        fila.insertCell().textContent = nodo;
        fila.insertCell().textContent = coordenadas[0];
        fila.insertCell().textContent = coordenadas[1];

        const celdaTipo = fila.insertCell();

        celdaTipo.textContent = tipo;
        celdaTipo.style.color = color;

    }

    // Recorremos los poligonos no-fly
    datos.poligonos_no_fly.forEach(function (poligono, indice) {

        const nombre = "NF-" + (indice + 1);

        const vertices = poligono.map(function (punto) {

            return "(" + punto[0] + ", " + punto[1] + ")";

        }).join(", ");

        const fila = tablaNofly.insertRow();

        fila.insertCell().textContent = nombre;
        fila.insertCell().textContent = vertices;

    });

    mostrarConfiguracion(datos);

}


// =====================================================
// MOSTRAR LA CONFIGURACION DEL ESCENARIO
// =====================================================

function mostrarConfiguracion(datos) {

    const contenedor = document.getElementById(
        "configuracion-escenario"
    );

    contenedor.replaceChildren();

    const titulo = document.createElement("h3");

    titulo.textContent = "Configuración del escenario";

    contenedor.appendChild(titulo);

    const bloqueTabla = document.createElement("div");

    bloqueTabla.className = "tabla-medicion tabla-escenario";

    const tabla = document.createElement("table");

    const cuerpo = tabla.createTBody();

    const parametros = [

        ["Base", datos.base],

        ["Total de nodos", datos.total_nodos],

        ["Destinos", datos.total_destinos],

        ["Estaciones de recarga", datos.total_estaciones_recarga],

        ["Zonas no-fly", datos.total_poligonos],

        ["Capacidad de batería",
            datos.capacidad_bateria ?? "No definida"],

        ["Consumo por distancia", datos.consumo_por_distancia],

        ["Tipo de recarga",
            datos.total_estaciones_recarga > 0
                ? "Completa (100 %)"
                : "No disponible"]

    ];

    for (const [parametro, valor] of parametros) {

        const fila = cuerpo.insertRow();

        fila.insertCell().textContent = parametro;
        fila.insertCell().textContent = valor;

    }

    bloqueTabla.appendChild(tabla);

    contenedor.appendChild(bloqueTabla);

}


// =====================================================
// CARGAR LAS ARISTAS
// =====================================================

async function cargarAristas(instancia, representacion, solicitud) {

    const datos = await obtenerDatos(
        "/datos_aristas/" + encodeURIComponent(instancia)
    );

    if (solicitud !== solicitudActual) {
        return;
    }

    tablaAristas.replaceChildren();


    // MOSTRAR TODAS LAS ARISTAS
    if (representacion === "todas") {

        tituloAristas.textContent = "Aristas del escenario";

        resumenAristas.textContent =
            "Total: " + datos.total_aristas +
            " | Permitidas: " + datos.total_permitidas +
            " | Prohibidas: " + datos.total_prohibidas;

        cabeceraAristas.innerHTML = `
            <tr>
                <th>Origen</th>
                <th>Destino</th>
                <th>Estado</th>
            </tr>
        `;

        // Aristas permitidas
        for (const [origen, destino] of datos.permitidas) {

            const fila = tablaAristas.insertRow();

            fila.insertCell().textContent = origen;
            fila.insertCell().textContent = destino;

            const celdaEstado = fila.insertCell();

            celdaEstado.textContent = "Permitida";
            celdaEstado.style.color = "green";

        }

        // Aristas prohibidas
        for (const [origen, destino] of datos.prohibidas) {

            const fila = tablaAristas.insertRow();

            fila.insertCell().textContent = origen;
            fila.insertCell().textContent = destino;

            const celdaEstado = fila.insertCell();

            celdaEstado.textContent = "Prohibida";
            celdaEstado.style.color = "red";

        }

    }


    // MOSTRAR EL GRAFO NAVEGABLE
    else if (representacion === "permitidas") {

        tituloAristas.textContent =
            "Distancia, riesgo y consumo de batería";

        resumenAristas.textContent =
            "Conexiones: " + datos.total_permitidas +
            " | Aristas dirigidas: " + datos.total_aristas_dirigidas +
            " | Batería: " +
            (datos.capacidad_bateria ?? "No definida");

        cabeceraAristas.innerHTML = `
            <tr>
                <th>Origen</th>
                <th>Destino</th>
                <th>Distancia</th>
                <th>Riesgo</th>
                <th>Consumo</th>
            </tr>
        `;

        for (const arista of datos.pesos) {

            const fila = tablaAristas.insertRow();

            fila.insertCell().textContent = arista.u;
            fila.insertCell().textContent = arista.v;

            fila.insertCell().textContent =
                arista.distancia.toFixed(2);

            fila.insertCell().textContent =
                arista.riesgo.toFixed(2);

            const celdaConsumo = fila.insertCell();

            celdaConsumo.textContent =
                arista.consumo_bateria.toFixed(2);

            // Marcamos consumos superiores a la autonomia
            if (
                datos.capacidad_bateria != null &&
                arista.consumo_bateria >
                    datos.capacidad_bateria + 1e-9
            ) {

                celdaConsumo.style.color = "red";

            }

        }

    }

}


// =====================================================
// CARGAR LOS RESULTADOS DE LA RUTA DE PRUEBA
// =====================================================

async function cargarRutaPrueba(instancia, solicitud) {

    const datos = await obtenerDatos(
        "/datos_ruta/" + encodeURIComponent(instancia)
    );

    if (solicitud !== solicitudActual) {
        return;
    }

    mostrarDatosRuta(datos);

}


// Reutilizamos los datos de las rutas de prueba y de los algoritmos
function mostrarDatosRuta(datos) {

    const etiqueta = document.getElementById("algoritmo-ruta");
    etiqueta.hidden = !datos.identificador_ruta;
    etiqueta.textContent = datos.identificador_ruta || "";
    etiqueta.className = "nota " + (algoritmos[datos.codigo_algoritmo] ? "color-" + algoritmos[datos.codigo_algoritmo].clase : "");

    tablaMetricasRuta.replaceChildren();
    tablaTrayectos.replaceChildren();
    graficaBateria.replaceChildren();

    // Comprobamos que la ruta es factible
    if (!datos.factible) {

        estadoRuta.textContent = datos.motivo;
        estadoRuta.style.color = "red";

        secuenciaRuta.textContent = "";

        return;

    }

    estadoRuta.textContent = "Ruta factible";
    estadoRuta.style.color = "green";
    estadoRuta.style.fontWeight = "bold";

    // Mostramos la secuencia completa
    secuenciaRuta.textContent = datos.ruta.join(" → ");

    // Mostramos los resultados generales
    const metricas = [

        ["Distancia total", datos.distancia_total.toFixed(2)],

        ["Riesgo acumulado", datos.riesgo_total.toFixed(2)],

        ["Capacidad de batería", datos.capacidad_bateria.toFixed(2)],

        ["Consumo total", datos.consumo_total.toFixed(2)],

        ["Número de recargas", datos.numero_recargas],

        ["Batería restante", datos.bateria_restante.toFixed(2)]

    ];

    for (const [parametro, valor] of metricas) {

        const fila = tablaMetricasRuta.insertRow();

        fila.insertCell().textContent = parametro;
        fila.insertCell().textContent = valor;

    }

    // Mostramos el detalle de cada desplazamiento
    for (const trayecto of datos.trayectos) {

        const fila = tablaTrayectos.insertRow();

        fila.insertCell().textContent = trayecto.origen;

        fila.insertCell().textContent = trayecto.destino;

        fila.insertCell().textContent =
            trayecto.distancia.toFixed(2);

        fila.insertCell().textContent =
            trayecto.riesgo.toFixed(2);

        fila.insertCell().textContent =
            trayecto.consumo.toFixed(2);

        const celdaBateria = fila.insertCell();

        celdaBateria.textContent =
            trayecto.bateria_restante.toFixed(2);

        const celdaRecarga = fila.insertCell();

        celdaRecarga.textContent =
            trayecto.recarga ? "Sí" : "No";

        // Destacamos las estaciones de recarga
        if (trayecto.recarga) {

            fila.style.backgroundColor = "#e8f5e9";

            celdaRecarga.style.color = "green";
            celdaRecarga.style.fontWeight = "bold";

            celdaBateria.style.color = "green";
            celdaBateria.style.fontWeight = "bold";

        }

    }

    // Dibujamos la evolucion de la bateria
    dibujarGraficaBateria(datos);

}


// =====================================================
// DIBUJAR LA GRAFICA DE LA BATERIA
// =====================================================

function dibujarGraficaBateria(datos) {

    graficaBateria.replaceChildren();

    const capacidad = datos.capacidad_bateria;

    // Guardamos la bateria al inicio de la ruta
    const puntos = [

        {
            nodo: datos.ruta[0],
            bateria: capacidad,
            recarga: false
        }

    ];

    // Obtenemos la bateria de cada desplazamiento
    for (const trayecto of datos.trayectos) {

        puntos.push({

            nodo: trayecto.destino,
            bateria: trayecto.bateria_llegada,
            recarga: false

        });

        // Añadimos otro punto cuando se realiza una recarga
        if (trayecto.recarga) {

            puntos.push({

                nodo: trayecto.destino + "+",
                bateria: trayecto.bateria_restante,
                recarga: true

            });

        }

    }

    // Dimensiones de la grafica
    const ancho = 600;
    const alto = 240;

    const margenIzquierdo = 45;
    const margenDerecho = 20;
    const margenSuperior = 20;
    const margenInferior = 40;

    const anchoUtil =
        ancho - margenIzquierdo - margenDerecho;

    const altoUtil =
        alto - margenSuperior - margenInferior;

    const espacioSVG = "http://www.w3.org/2000/svg";

    const svg = document.createElementNS(
        espacioSVG, "svg"
    );

    svg.setAttribute(
        "viewBox",
        `0 0 ${ancho} ${alto}`
    );

    svg.style.width = "100%";
    svg.style.height = "auto";

    // Funcion auxiliar para crear elementos SVG
    function crearElemento(tipo, atributos, contenido = null) {

        const elemento = document.createElementNS(
            espacioSVG, tipo
        );

        for (const [nombre, valor] of Object.entries(atributos)) {

            elemento.setAttribute(nombre, valor);

        }

        if (contenido !== null) {

            elemento.textContent = contenido;

        }

        svg.appendChild(elemento);

        return elemento;

    }

    // Dibujamos las lineas horizontales
    for (let i = 0; i <= 6; i++) {

        const valor = capacidad * i / 6;

        const y = margenSuperior +
            altoUtil * (1 - valor / capacidad);

        crearElemento("line", {

            x1: margenIzquierdo,
            y1: y,
            x2: ancho - margenDerecho,
            y2: y,
            stroke: "#dce7ef",
            "stroke-width": 1

        });

        crearElemento("text", {

            x: margenIzquierdo - 8,
            y: y + 4,
            "text-anchor": "end",
            "font-size": 11,
            fill: "#435b63"

        }, valor.toFixed(1));

    }

    // Calculamos las coordenadas de cada punto
    const coordenadas = puntos.map(function (punto, indice) {

        return {

            x: margenIzquierdo +
                indice * anchoUtil / (puntos.length - 1),

            y: margenSuperior +
                altoUtil * (1 - punto.bateria / capacidad),

            nodo: punto.nodo,

            bateria: punto.bateria,

            recarga: punto.recarga

        };

    });

    // Dibujamos la linea de evolucion
    crearElemento("polyline", {

        points: coordenadas.map(function (punto) {

            return punto.x + "," + punto.y;

        }).join(" "),

        fill: "none",
        stroke: "#219653",
        "stroke-width": 2.5,
        "stroke-linejoin": "round"

    });

    // Dibujamos los puntos y sus etiquetas
    for (const punto of coordenadas) {

        const circulo = crearElemento("circle", {

            cx: punto.x,
            cy: punto.y,
            r: punto.recarga ? 5 : 3.5,
            fill: punto.recarga ? "green" : "#2E74B5"

        });

        // Mostramos el valor al pasar el raton
        const detalle = document.createElementNS(
            espacioSVG, "title"
        );

        detalle.textContent =
            punto.nodo + ": " +
            punto.bateria.toFixed(2) + " unidades";

        circulo.appendChild(detalle);

        crearElemento("text", {

            x: punto.x,
            y: alto - 15,
            "text-anchor": "middle",
            "font-size": 11,
            fill: "#152b35"

        }, punto.nodo);

        // Identificamos las recargas
        if (punto.recarga) {

            crearElemento("text", {

                x: punto.x,
                y: punto.y - 7,
                "text-anchor": "middle",
                "font-size": 10,
                fill: "green"

            }, "Recarga");

        }

    }

    graficaBateria.appendChild(svg);

}


// =====================================================
// VISUALIZAR EL ESCENARIO
// =====================================================

async function visualizarEscenario() {

    const instancia = selectorInstancia.value;

    if (!instancia) {

        estado.textContent = "Selecciona una instancia";

        return;

    }

    const representacion = document.querySelector(
        'input[name="representacion"]:checked'
    ).value;

    // Las rutas calculadas se solicitan mediante POST
    if (representacion === "ruta_algoritmo") {
        await visualizarRutaAlgoritmo();
        return;
    }

    const solicitud = ++solicitudActual;
    document.getElementById("algoritmo-ruta").hidden = true;

    estado.textContent = "Cargando escenario...";

    // Ocultamos los contenedores
    datosOriginales.hidden = true;
    datosAristas.hidden = true;
    datosRuta.hidden = true;

    // Limpiamos los resultados anteriores
    tablaNodos.replaceChildren();
    tablaNofly.replaceChildren();
    tablaAristas.replaceChildren();

    tablaMetricasRuta.replaceChildren();
    tablaTrayectos.replaceChildren();
    graficaBateria.replaceChildren();

    resumenAristas.textContent = "";
    estadoRuta.textContent = "";
    secuenciaRuta.textContent = "";

    document.getElementById(
        "configuracion-escenario"
    ).replaceChildren();

    let ruta;

    // Seleccionamos la representacion
    if (representacion === "original") {

        ruta = "/escenario/" +
            encodeURIComponent(instancia);

        datosOriginales.hidden = false;

    } else if (representacion === "ruta_prueba") {

        ruta = "/ruta_prueba/" +
            encodeURIComponent(instancia);

        datosRuta.hidden = false;

    } else {

        ruta = "/aristas/" +
            encodeURIComponent(instancia) +
            "?tipo=" + representacion;

        datosAristas.hidden = false;

    }

    // Creamos la imagen
    const imagen = document.createElement("img");

    imagen.alt = "Representación del escenario";

    graficaEscenario.replaceChildren(imagen);

    const cargaImagen = new Promise(function (resolve, reject) {

        imagen.onload = resolve;

        imagen.onerror = function () {

            reject(new Error("Error al cargar la imagen"));

        };

        imagen.src = ruta;

    });

    try {

        let cargaDatos;

        if (representacion === "original") {

            cargaDatos = cargarDatos(
                instancia, solicitud
            );

        } else if (representacion === "ruta_prueba") {

            cargaDatos = cargarRutaPrueba(
                instancia, solicitud
            );

        } else {

            cargaDatos = cargarAristas(
                instancia,
                representacion,
                solicitud
            );

        }

        await Promise.all([cargaImagen, cargaDatos]);

        if (solicitud === solicitudActual) {

            estado.textContent =
                "Escenario cargado correctamente";

        }

    } catch (error) {

        if (solicitud === solicitudActual) {

            estado.textContent =
                "Error al cargar el escenario";

        }

        console.error(error);

    }

}


// =====================================================
// EJECUTAR LOS ALGORITMOS
// =====================================================

const botonEjecutar = document.getElementById("ejecutar");
const tablaResultados = document.getElementById("tabla-resultados");
const panelPareto = document.getElementById("pareto");
const tablaPareto = document.getElementById("tabla-pareto");
const resumenPareto = document.getElementById("resumen-pareto");
const opcionRutaAlgoritmo = document.getElementById("opcion-ruta-algoritmo");

// Guardamos las soluciones para no volver a ejecutar el algoritmo
const algoritmos = {
    exact_bb: { nombre: "Branch-and-Bound", prefijo: "BB", clase: "bb", color: "#2E74B5" },
    geo_heuristic: { nombre: "Heurística geométrica", prefijo: "HG", clase: "hg", color: "#219653" },
    metaheuristic: { nombre: "Simulated Annealing", prefijo: "SA", clase: "sa", color: "#9333ea" }
};
let resultadosAlgoritmos = {};
let solucionSeleccionada = null;
let ejecutando = false;


// Limpiamos los resultados si cambiamos de escenario o repetimos la prueba
function limpiarResultados() {

    // Invalidamos las solicitudes anteriores
    solicitudActual++;

    resultadosAlgoritmos = {};
    solucionSeleccionada = null;

    for (const fila of tablaResultados.rows) {
        for (let i = 1; i < fila.cells.length; i++) {
            fila.cells[i].textContent = "-";
        }
    }

    panelPareto.hidden = true;
    document.getElementById("leyenda-pareto").hidden = true;
    document.getElementById("algoritmo-ruta").hidden = true;
    for (const id of ["bb", "hg", "sa"]) {
        document.getElementById("estadisticas-" + id).hidden = true;
        document.getElementById("tabla-estadisticas-" + id).replaceChildren();
        document.getElementById("estado-busqueda-" + id).textContent = "";
    }
    document.getElementById("tabla-ponderaciones-hg").replaceChildren();
    document.getElementById("evolucion-sa").hidden = true;
    document.getElementById("grafica-temperatura-sa").replaceChildren();
    document.getElementById("grafica-coste-sa").replaceChildren();
    tablaPareto.replaceChildren();
    resumenPareto.textContent = "";
    document.getElementById("grafica-pareto").replaceChildren();

    const estabaSeleccionada = opcionRutaAlgoritmo.checked;
    opcionRutaAlgoritmo.disabled = true;

    if (estabaSeleccionada) {
        document.querySelector(
            'input[name="representacion"][value="original"]'
        ).checked = true;
    }

    return estabaSeleccionada;

}


async function ejecutarAlgoritmos() {

    if (ejecutando || experimentoEnMarcha) return;

    const instancia = selectorInstancia.value;
    const seleccion = Array.from(document.querySelectorAll(
        'input[name="algoritmo"]:checked'
    )).filter(opcion => algoritmos[opcion.value]);

    if (!instancia || !seleccion.length) {
        estado.textContent = "Selecciona una instancia y al menos un algoritmo";
        return;
    }

    // Ejecutamos uno detras de otro para no mezclar las mediciones
    ejecutando = true;
    actualizarControlesExperimento();
    const controles = [botonEjecutar, botonVisualizar, selectorInstancia,
        ...document.querySelectorAll('input[name="algoritmo"]'), ...opciones];
    const estados = controles.map(control => control.disabled);
    const volverAlOriginal = limpiarResultados();
    controles.forEach(control => control.disabled = true);
    const errores = [];

    try {
        // Actualizamos la vista antes de comenzar la medicion
        if (volverAlOriginal || graficaEscenario.children.length) {
            await visualizarEscenario();
        }

        for (const opcion of seleccion) {
            const codigo = opcion.value;
            estado.textContent = "Ejecutando " + algoritmos[codigo].nombre + "...";
            try {
                const respuesta = await fetch("/ejecutar", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ instancia, algoritmo: codigo })
                });
                if (!respuesta.ok) {
                    const error = await respuesta.json().catch(() => ({}));
                    throw new Error(error.error || "Error HTTP " + respuesta.status);
                }
                const resultado = await respuesta.json();
                resultadosAlgoritmos[codigo] = resultado;
                mostrarResultados(resultado, codigo);
                if (codigo === "exact_bb") {
                    mostrarEstadisticasBB(resultado);
                } else if (codigo === "geo_heuristic") {
                    mostrarEstadisticasHG(resultado);
                } else if (codigo === "metaheuristic") {
                    mostrarEstadisticasSA(resultado);
                }
            } catch (error) {
                errores.push(algoritmos[codigo].nombre + ": " + error.message);
                console.error(error);
            }
        }

        mostrarPareto();
        dibujarGraficaPareto(obtenerSoluciones());
        estado.textContent = "Ejecución finalizada. " + resumenPareto.textContent;
        if (errores.length) estado.textContent += " | " + errores.join(" | ");
    } catch (error) {
        estado.textContent = error.message;
        console.error(error);
    } finally {
        ejecutando = false;
        controles.forEach((control, indice) => control.disabled = estados[indice]);
        opcionRutaAlgoritmo.disabled = true;
        actualizarControlesExperimento();
    }
}


// =====================================================
// MOSTRAR LOS RESULTADOS DEL ALGORITMO
// =====================================================

function mostrarResultados(resultado, codigo) {

    // Buscamos la fila correspondiente al algoritmo
    const fila = tablaResultados.querySelector(`tr[data-algoritmo="${codigo}"]`);
    const ruta = resultado.mejor_ruta;

    fila.cells[1].textContent = ruta ? ruta.distancia_total.toFixed(2) : "-";
    fila.cells[2].textContent = ruta ? ruta.riesgo_total.toFixed(4) : "-";
    fila.cells[3].textContent = ruta ? ruta.numero_recargas : "-";
    fila.cells[4].textContent = resultado.tiempo_ms.toFixed(2);
    fila.cells[5].textContent = resultado.memoria_pico_kib.toFixed(2);

}


// =====================================================
// MOSTRAR LAS SOLUCIONES DEL FRENTE DE PARETO
// =====================================================

// Juntamos los frentes sin eliminar soluciones de otros algoritmos
function obtenerSoluciones() {
    const soluciones = [];
    for (const [codigo, resultado] of Object.entries(resultadosAlgoritmos)) {
        resultado.pareto.forEach((solucion, indice) => {
            soluciones.push({ ...solucion, codigo, indice,
                etiqueta: algoritmos[codigo].prefijo + "-S" + (indice + 1) });
        });
    }
    return soluciones;
}

function mostrarPareto() {
    tablaPareto.replaceChildren();
    panelPareto.hidden = Object.keys(resultadosAlgoritmos).length === 0;
    resumenPareto.textContent = Object.entries(resultadosAlgoritmos).map(([codigo, r]) =>
        algoritmos[codigo].nombre + ": " + r.total_pareto + " soluciones" +
        (codigo === "exact_bb" && !r.busqueda_completa ? " (búsqueda parcial)" : "")
    ).join(" | ");

    const leyenda = document.getElementById("leyenda-pareto");
    leyenda.replaceChildren();
    for (const codigo of Object.keys(resultadosAlgoritmos)) {
        const info = algoritmos[codigo];
        const elemento = document.createElement("span");
        elemento.className = "elemento-leyenda color-" + info.clase;
        const punto = document.createElement("span");
        punto.className = "punto-leyenda punto-" + info.clase;
        elemento.append(punto, info.nombre);
        leyenda.appendChild(elemento);
    }
    leyenda.hidden = panelPareto.hidden;

    for (const solucion of obtenerSoluciones()) {
        const info = algoritmos[solucion.codigo];
        const fila = tablaPareto.insertRow();
        fila.insertCell().textContent = info.nombre;
        const celda = fila.insertCell();
        celda.textContent = solucion.etiqueta;
        celda.className = "solucion-" + info.clase;
        fila.insertCell().textContent = solucion.distancia_total.toFixed(2);
        fila.insertCell().textContent = solucion.riesgo_total.toFixed(5);
        fila.insertCell().textContent = solucion.numero_recargas;
        fila.insertCell().textContent = solucion.bateria_restante.toFixed(2);
        const boton = document.createElement("button");
        boton.type = "button";
        boton.textContent = "Visualizar";
        boton.className = "boton-solucion boton-" + info.clase;
        boton.addEventListener("click", () => visualizarSolucion(solucion.codigo, solucion.indice));
        fila.insertCell().appendChild(boton);
    }
}


// =====================================================
// DIBUJAR EL FRENTE DE PARETO
// =====================================================

function dibujarGraficaPareto(soluciones) {

    const contenedor = document.getElementById("grafica-pareto");
    contenedor.replaceChildren();

    if (soluciones.length === 0) {
        contenedor.textContent = "No se han encontrado soluciones factibles";
        return;
    }

    // Dimensiones y margenes de la grafica
    const ancho = 600;
    const alto = 300;
    const margenIzquierdo = 75;
    const margenDerecho = 35;
    const margenSuperior = 30;
    const margenInferior = 50;
    const anchoUtil = ancho - margenIzquierdo - margenDerecho;
    const altoUtil = alto - margenSuperior - margenInferior;

    const distancias = soluciones.map(solucion => solucion.distancia_total);
    const riesgos = soluciones.map(solucion => solucion.riesgo_total);

    let distanciaMin = Math.min(...distancias);
    let distanciaMax = Math.max(...distancias);
    let riesgoMin = Math.min(...riesgos);
    let riesgoMax = Math.max(...riesgos);

    // Dejamos un margen para que los puntos no toquen los bordes
    const margenDistancia = distanciaMax - distanciaMin < 1e-9 ? 1 : (distanciaMax - distanciaMin) * 0.15;
    const margenRiesgo = riesgoMax - riesgoMin < 1e-9 ? 0.1 : (riesgoMax - riesgoMin) * 0.15;

    distanciaMin = Math.max(0, distanciaMin - margenDistancia);
    distanciaMax += margenDistancia;
    riesgoMin = Math.max(0, riesgoMin - margenRiesgo);
    riesgoMax += margenRiesgo;

    const espacioSVG = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(espacioSVG, "svg");
    svg.setAttribute("viewBox", `0 0 ${ancho} ${alto}`);
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", "Frente de Pareto: distancia y riesgo");

    // Funcion auxiliar para crear los elementos SVG
    function crearElemento(tipo, atributos, contenido = null) {
        const elemento = document.createElementNS(espacioSVG, tipo);
        for (const [nombre, valor] of Object.entries(atributos)) {
            elemento.setAttribute(nombre, valor);
        }
        if (contenido !== null) {
            elemento.textContent = contenido;
        }
        svg.appendChild(elemento);
        return elemento;
    }

    // Pasamos los objetivos a coordenadas de la grafica
    function calcularX(distancia) {
        return margenIzquierdo + anchoUtil *
            (distancia - distanciaMin) / (distanciaMax - distanciaMin);
    }

    function calcularY(riesgo) {
        return margenSuperior + altoUtil *
            (1 - (riesgo - riesgoMin) / (riesgoMax - riesgoMin));
    }

    // Dibujamos las divisiones y valores de los ejes
    for (let i = 0; i <= 5; i++) {
        const distancia = distanciaMin + (distanciaMax - distanciaMin) * i / 5;
        const riesgo = riesgoMin + (riesgoMax - riesgoMin) * i / 5;
        const x = calcularX(distancia);
        const y = calcularY(riesgo);

        crearElemento("line", {
            x1: x, y1: margenSuperior,
            x2: x, y2: alto - margenInferior,
            stroke: "#dce7ef"
        });
        crearElemento("text", {
            x: x, y: alto - margenInferior + 20,
            "text-anchor": "middle", "font-size": 11
        }, distancia.toFixed(2));
        crearElemento("line", {
            x1: margenIzquierdo, y1: y,
            x2: ancho - margenDerecho, y2: y,
            stroke: "#dce7ef"
        });
        crearElemento("text", {
            x: margenIzquierdo - 10, y: y + 4,
            "text-anchor": "end", "font-size": 11
        }, riesgo.toFixed(4));
    }

    crearElemento("line", {
        x1: margenIzquierdo, y1: alto - margenInferior,
        x2: ancho - margenDerecho, y2: alto - margenInferior,
        stroke: "#435b63"
    });
    crearElemento("line", {
        x1: margenIzquierdo, y1: margenSuperior,
        x2: margenIzquierdo, y2: alto - margenInferior,
        stroke: "#435b63"
    });
    crearElemento("text", {
        x: margenIzquierdo + anchoUtil / 2, y: alto - 8,
        "text-anchor": "middle", "font-size": 13
    }, "Distancia total");
    crearElemento("text", {
        transform: `translate(15 ${margenSuperior + altoUtil / 2}) rotate(-90)`,
        "text-anchor": "middle", "font-size": 13
    }, "Riesgo acumulado");

    // Agrupamos puntos coincidentes para que no se oculten entre si
    const grupos = new Map();
    for (const solucion of soluciones) {
        const clave = solucion.distancia_total.toFixed(9) + ":" + solucion.riesgo_total.toFixed(9);
        if (!grupos.has(clave)) grupos.set(clave, []);
        grupos.get(clave).push(solucion);
    }
    for (const grupo of grupos.values()) {
        const x = calcularX(grupo[0].distancia_total);
        const y = calcularY(grupo[0].riesgo_total);
        const codigos = [...new Set(grupo.map(s => s.codigo))];
        // Dibujamos circulos concentricos para mostrar hasta tres algoritmos
        const circulo = crearElemento("g", {});
        for (let i = codigos.length - 1; i >= 0; i--) {
            const anillo = crearElemento("circle", {
                cx: x, cy: y, r: 6 + i * 4,
                fill: algoritmos[codigos[i]].color
            });
            circulo.appendChild(anillo);
        }
        const detalle = document.createElementNS(espacioSVG, "title");
        detalle.textContent = grupo.map(s => s.etiqueta +
            " | Distancia: " + s.distancia_total.toFixed(2) +
            " | Riesgo: " + s.riesgo_total.toFixed(5) +
            " | Recargas: " + s.numero_recargas).join("\n");
        circulo.appendChild(detalle);
        crearElemento("text", {
            x: x + (x > ancho / 2 ? -10 : 10), y: y - (10 + (codigos.length - 1) * 4),
            "text-anchor": x > ancho / 2 ? "end" : "start",
            "font-size": 11, fill: "#435b63"
        }, grupo.map(s => s.etiqueta).join(" / "));
    }

    contenedor.appendChild(svg);

}


// =====================================================
// VISUALIZAR UNA SOLUCION DEL ALGORITMO
// =====================================================

async function visualizarSolucion(codigo, indice) {
    const resultado = resultadosAlgoritmos[codigo];
    if (ejecutando || !resultado || resultado.instancia !== selectorInstancia.value || !resultado.pareto[indice]) return;
    const seleccion = { codigo, indice };
    solucionSeleccionada = seleccion;
    opcionRutaAlgoritmo.disabled = false;
    opcionRutaAlgoritmo.checked = true;
    await visualizarRutaAlgoritmo();
    if (opcionRutaAlgoritmo.checked && solucionSeleccionada === seleccion) {
        document.getElementById("escenario").scrollIntoView({ behavior: "smooth" });
    }
}

async function visualizarRutaAlgoritmo() {
    if (!solucionSeleccionada) return;
    const { codigo, indice } = solucionSeleccionada;
    const resultado = resultadosAlgoritmos[codigo];
    if (!resultado) return;
    const solucion = resultado.pareto[indice];
    const instancia = selectorInstancia.value;

    if (!solucion || resultado.instancia !== instancia) {
        return;
    }

    // Identificamos la solicitud para no mostrar imagenes antiguas
    const solicitud = ++solicitudActual;
    estado.textContent = "Cargando ruta del algoritmo...";
    document.getElementById("algoritmo-ruta").hidden = true;

    datosOriginales.hidden = true;
    datosAristas.hidden = true;
    datosRuta.hidden = false;

    graficaEscenario.replaceChildren();
    tablaMetricasRuta.replaceChildren();
    tablaTrayectos.replaceChildren();
    graficaBateria.replaceChildren();
    estadoRuta.textContent = "";
    secuenciaRuta.textContent = "";

    try {

        // Enviamos la ruta al servidor para dibujarla, sin repetir la busqueda
        const respuesta = await fetch("/ruta_algoritmo", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                instancia: instancia,
                ruta: solucion.ruta
            })
        });

        if (!respuesta.ok) {
            const error = await respuesta.json().catch(() => ({}));
            throw new Error(error.error || "Error al cargar la ruta: " + respuesta.status);
        }

        const archivo = await respuesta.blob();

        if (solicitud !== solicitudActual) {
            return;
        }

        const urlImagen = URL.createObjectURL(archivo);
        const imagen = document.createElement("img");
        imagen.alt = "Ruta obtenida por " + algoritmos[codigo].nombre;

        // Esperamos a que la imagen se cargue y liberamos su URL temporal
        try {
            await new Promise(function (resolve, reject) {
                imagen.onload = resolve;
                imagen.onerror = () => reject(new Error("Error al mostrar la imagen"));
                imagen.src = urlImagen;
            });
        } finally {
            URL.revokeObjectURL(urlImagen);
        }

        if (solicitud !== solicitudActual) {
            return;
        }

        graficaEscenario.replaceChildren(imagen);

        // Reutilizamos las tablas y la grafica de bateria existentes
        mostrarDatosRuta({
            ...solucion,
            capacidad_bateria: resultado.capacidad_bateria,
            codigo_algoritmo: codigo,
            identificador_ruta: algoritmos[codigo].nombre + " - " + algoritmos[codigo].prefijo + "-S" + (indice + 1)
        });

        estado.textContent = "Visualizando solución " + (indice + 1) +
            " de " + algoritmos[codigo].nombre;

    } catch (error) {
        if (solicitud === solicitudActual) {
            estado.textContent = error.message;
        }
        console.error(error);
    }

}


// =====================================================
// EVENTOS DE LA APLICACION
// =====================================================

// Evitamos que el formulario recargue la pagina
// al pulsar la tecla Enter
document.getElementById("configuracion").addEventListener("submit", function (evento) {
    evento.preventDefault();
});

botonVisualizar.addEventListener("click", visualizarEscenario);
botonEjecutar.addEventListener("click", ejecutarAlgoritmos);

// Actualizamos al cambiar la representacion
opciones.forEach(function (opcion) {
    opcion.addEventListener("change", visualizarEscenario);
});

// Limpiamos las soluciones antes de cargar otro escenario
selectorInstancia.addEventListener("change", async function () {
    limpiarResultados();
    await comprobarRutaPrueba();
    await visualizarEscenario();
});

// Habilitamos los tres algoritmos que ya tenemos implementados
document.querySelectorAll('input[name="algoritmo"]').forEach(function (opcion) {
    if (!algoritmos[opcion.value]) {
        opcion.checked = false;
        opcion.disabled = true;
    }
});

// Realizamos una sola ejecucion durante estas pruebas
const numeroReplicas = document.getElementById("replicas");
numeroReplicas.value = 1;
numeroReplicas.disabled = true;

botonEjecutar.disabled = false;
comprobarRutaPrueba();
// =====================================================
// MOSTRAR LAS ESTADISTICAS DE BRANCH AND BOUND
// =====================================================

function mostrarEstadisticasBB(resultado) {

    const contenedor = document.getElementById(
        "estadisticas-bb"
    );

    const tabla = document.getElementById(
        "tabla-estadisticas-bb"
    );

    const estadoBusqueda = document.getElementById(
        "estado-busqueda-bb"
    );

    // Limpiamos los resultados de la ejecucion anterior
    tabla.replaceChildren();

    // Obtenemos los datos de la busqueda
    const estadisticas = [

        ["Nodos explorados",
            resultado.nodos_explorados],

        ["Podas por cota inferior",
            resultado.podas_cota],

        ["Descartes por restricciones",
            resultado.podas_restricciones],

        ["Soluciones factibles encontradas",
            resultado.soluciones_encontradas],

        ["Soluciones no dominadas",
            resultado.total_pareto]

    ];

    // Mostramos los datos en la tabla
    for (const [indicador, valor] of estadisticas) {

        const fila = tabla.insertRow();

        fila.insertCell().textContent = indicador;

        fila.insertCell().textContent =
            valor.toLocaleString("es-ES");

    }

    // Comprobamos si ha terminado la busqueda
    if (resultado.busqueda_completa) {

        estadoBusqueda.textContent =
            "Búsqueda completa";

        estadoBusqueda.style.color = "green";

    } else {

        estadoBusqueda.textContent =
            "Tiempo agotado. Resultados parciales";

        estadoBusqueda.style.color = "#d97706";

    }

    // Mostramos el apartado de estadisticas
    contenedor.hidden = false;

}

// =====================================================
// MOSTRAR LAS ESTADISTICAS DE LA HEURISTICA GEOMETRICA
// =====================================================

function mostrarEstadisticasHG(resultado) {
    const tabla = document.getElementById("tabla-estadisticas-hg");
    tabla.replaceChildren();
    const estadisticas = [
        ["Intentos realizados", resultado.intentos],
        ["Semilla", resultado.semilla],
        ["Candidatos evaluados", resultado.candidatos_evaluados],
        ["Candidatos descartados", resultado.candidatos_descartados],
        ["Soluciones factibles", resultado.soluciones_encontradas],
        ["Soluciones no dominadas", resultado.total_pareto],
        ["Destinos intermedios (todos los intentos)", resultado.destinos_intermedios_visitados],
        ["Intermedios en la mejor ruta", resultado.intermedios_mejor_ruta],
        ["Mejor intento", resultado.mejor_intento],
        ["Mejor alfa", resultado.mejor_alfa]
    ];
    for (const [indicador, valor] of estadisticas) {
        const fila = tabla.insertRow();
        fila.insertCell().textContent = indicador;
        fila.insertCell().textContent = valor == null ? "-" : valor.toLocaleString("es-ES");
    }
    const ponderaciones = document.getElementById("tabla-ponderaciones-hg");
    ponderaciones.replaceChildren();
    for (const [alfa, datos] of Object.entries(resultado.estadisticas_alfa).sort((a,b) => Number(b[0]) - Number(a[0]))) {
        const fila = ponderaciones.insertRow();
        fila.insertCell().textContent = Number(alfa).toFixed(2);
        fila.insertCell().textContent = datos.intentos;
        fila.insertCell().textContent = datos.soluciones_factibles;
    }
    const mensaje = document.getElementById("estado-busqueda-hg");
    mensaje.textContent = resultado.factible ? "Intentos completados. Frente aproximado" : "Intentos completados sin rutas factibles";
    mensaje.style.color = resultado.factible ? "green" : "#d97706";
    document.getElementById("estadisticas-hg").hidden = false;
}


// =====================================================
// MOSTRAR LAS ESTADISTICAS DE SIMULATED ANNEALING
// =====================================================

function mostrarEstadisticasSA(resultado) {

    const tabla = document.getElementById("tabla-estadisticas-sa");
    const mensaje = document.getElementById("estado-busqueda-sa");
    tabla.replaceChildren();

    const estadisticas = [
        ["Semilla", resultado.semilla],
        ["Iteraciones", resultado.iteraciones],
        ["Niveles de temperatura", resultado.niveles_temperatura],
        ["Candidatos geometricos acumulados", resultado.candidatos_disponibles],
        ["Descartes geometricos", resultado.descartes_geometricos],
        ["Vecinos evaluados", resultado.vecinos_evaluados],
        ["Vecinos descartados", resultado.vecinos_descartados],
        ["Vecinos factibles", resultado.vecinos_factibles],
        ["Iteraciones sin vecino", resultado.iteraciones_sin_vecino],
        ["Mejores aceptadas", resultado.soluciones_mejores_aceptadas],
        ["Iguales aceptadas", resultado.soluciones_iguales_aceptadas],
        ["Peores aceptadas", resultado.soluciones_peores_aceptadas],
        ["Rechazadas por coste", resultado.soluciones_rechazadas],
        ["Soluciones factibles (incluye repetidas)", resultado.soluciones_encontradas],
        ["Soluciones no dominadas", resultado.total_pareto],
        ["Temperatura inicial", resultado.temperatura_inicial],
        ["Temperatura final", resultado.temperatura_final?.toFixed(7)],
        ["Factor de enfriamiento", resultado.factor_enfriamiento],
        ["Coste inicial", resultado.coste_inicial?.toFixed(5)],
        ["Coste final", resultado.coste_final?.toFixed(5)],
        ["Mejor coste", resultado.mejor_coste?.toFixed(5)],
        ["Limite de recargas", resultado.maximo_recargas],
        ["Inicializacion (ms)", resultado.tiempo_inicializacion == null ? null : (resultado.tiempo_inicializacion * 1000).toFixed(2)],
        ["Busqueda (ms)", resultado.tiempo_busqueda == null ? null : (resultado.tiempo_busqueda * 1000).toFixed(2)]
    ];

    for (const [indicador, valor] of estadisticas) {
        const fila = tabla.insertRow();
        fila.insertCell().textContent = indicador;
        fila.insertCell().textContent = valor == null ? "-" : valor.toLocaleString("es-ES");
    }

    mensaje.textContent = resultado.factible
        ? "Enfriamiento completado. Frente aproximado"
        : (resultado.motivo || "No se ha encontrado una ruta inicial factible");
    mensaje.style.color = resultado.factible ? "green" : "#d97706";
    document.getElementById("estadisticas-sa").hidden = false;

    // Si no hay solucion inicial tampoco existe historial
    const historial = resultado.historial || [];
    document.getElementById("evolucion-sa").hidden = historial.length === 0;
    if (!historial.length) return;

    dibujarEvolucionSA("grafica-temperatura-sa", historial, [
        { campo: "temperatura", nombre: "Temperatura", color: "#9333ea" }
    ], "Temperatura");

    dibujarEvolucionSA("grafica-coste-sa", historial, [
        { campo: "coste_actual", nombre: "Coste actual", color: "#9333ea" },
        { campo: "mejor_coste", nombre: "Mejor coste", color: "#219653" }
    ], "Coste ponderado");
}


// =====================================================
// DIBUJAR LA EVOLUCION DEL RECOCIDO SIMULADO
// =====================================================

function dibujarEvolucionSA(id, historial, series, etiquetaY) {

    const contenedor = document.getElementById(id);
    contenedor.replaceChildren();

    const ancho = 600;
    const alto = 300;
    const izquierda = 70;
    const derecha = 20;
    const superior = 25;
    const inferior = 55;
    const anchoUtil = ancho - izquierda - derecha;
    const altoUtil = alto - superior - inferior;
    const espacioSVG = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(espacioSVG, "svg");
    svg.setAttribute("viewBox", `0 0 ${ancho} ${alto}`);
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", etiquetaY + " por iteracion");
    svg.style.width = "100%";
    svg.style.height = "auto";

    // Calculamos los limites utilizando el historial real
    const valores = historial.flatMap(punto => series.map(serie => punto[serie.campo]));
    let minimo = Math.min(...valores);
    let maximo = Math.max(...valores);
    const margen = Math.max((maximo - minimo) * 0.05, 0.00001);
    minimo = Math.max(0, minimo - margen);
    maximo += margen;
    const ultimaIteracion = Math.max(1, historial[historial.length - 1].iteracion);

    function crearElemento(tipo, atributos, contenido = null) {
        const elemento = document.createElementNS(espacioSVG, tipo);
        for (const [nombre, valor] of Object.entries(atributos)) {
            elemento.setAttribute(nombre, valor);
        }
        if (contenido !== null) elemento.textContent = contenido;
        svg.appendChild(elemento);
        return elemento;
    }

    function x(iteracion) {
        return izquierda + iteracion / ultimaIteracion * anchoUtil;
    }

    function y(valor) {
        return superior + (1 - (valor - minimo) / (maximo - minimo)) * altoUtil;
    }

    // Dibujamos las divisiones de los dos ejes
    for (let i = 0; i <= 5; i++) {
        const valor = minimo + (maximo - minimo) * i / 5;
        const iteracion = Math.round(ultimaIteracion * i / 5);
        crearElemento("line", { x1: izquierda, y1: y(valor), x2: ancho - derecha, y2: y(valor), stroke: "#dce7ef" });
        crearElemento("text", { x: izquierda - 8, y: y(valor) + 4, "text-anchor": "end", "font-size": 11 }, valor.toFixed(4));
        crearElemento("line", { x1: x(iteracion), y1: superior, x2: x(iteracion), y2: alto - inferior, stroke: "#dce7ef" });
        crearElemento("text", { x: x(iteracion), y: alto - inferior + 20, "text-anchor": "middle", "font-size": 11 }, iteracion);
    }

    crearElemento("line", { x1: izquierda, y1: superior, x2: izquierda, y2: alto - inferior, stroke: "#435b63" });
    crearElemento("line", { x1: izquierda, y1: alto - inferior, x2: ancho - derecha, y2: alto - inferior, stroke: "#435b63" });
    crearElemento("text", { x: izquierda + anchoUtil / 2, y: alto - 8, "text-anchor": "middle", "font-size": 13 }, "Iteraciones");
    crearElemento("text", { transform: `translate(15 ${superior + altoUtil / 2}) rotate(-90)`, "text-anchor": "middle", "font-size": 13 }, etiquetaY);

    // Dibujamos una linea por cada serie de datos
    for (const serie of series) {
        crearElemento("polyline", {
            points: historial.map(p => `${x(p.iteracion)},${y(p[serie.campo])}`).join(" "),
            fill: "none", stroke: serie.color, "stroke-width": 2.5,
            "stroke-linejoin": "round"
        });
    }

    contenedor.appendChild(svg);

    const leyenda = document.createElement("div");
    leyenda.className = "leyenda-pareto";
    for (const serie of series) {
        const elemento = document.createElement("span");
        elemento.textContent = "● " + serie.nombre;
        elemento.style.color = serie.color;
        elemento.style.marginRight = "16px";
        leyenda.appendChild(elemento);
    }
    contenedor.appendChild(leyenda);
}


// =====================================================
// EXPERIMENTACION DESDE LA INTERFAZ
// =====================================================

const formularioExperimento = document.getElementById("configuracion-experimentos");
const iniciarExperimento = document.getElementById("iniciar-experimento");
const pausarExperimento = document.getElementById("pausar-experimento");
const continuarExperimento = document.getElementById("continuar-experimento");
const replicasExperimento = document.getElementById("replicas-experimento");
const estadoExperimento = document.getElementById("estado-experimento");
const tablaResumenExperimento = document.getElementById("tabla-resumen-experimento");
const tablaReplicasExperimento = document.getElementById("tabla-replicas-experimento");
const entradasExperimento = [...formularioExperimento.querySelectorAll("input")];
const entradasNoDisponibles = new Set(entradasExperimento.filter(e => e.disabled));

let experimentoActual = null;
let experimentoEnMarcha = false;
let pausaSolicitada = false;

// Leemos la configuracion elegida en el formulario.
function configuracionExperimento() {
    return {
        escenarios: [...formularioExperimento.querySelectorAll('input[name="escenario_experimento"]:checked:not(:disabled)')].map(e => Number(e.value)),
        algoritmos: [...formularioExperimento.querySelectorAll('input[name="algoritmo_experimento"]:checked:not(:disabled)')].map(e => e.value),
        replicas: Number(replicasExperimento.value)
    };
}

function configuracionValida(datos) {
    return datos.escenarios.length > 0 && datos.algoritmos.length > 0 &&
        Number.isInteger(datos.replicas) && datos.replicas >= 1 && datos.replicas <= 10;
}

function actualizarControlesExperimento() {
    const pendiente = experimentoActual && !experimentoActual.finalizado;
    const bloqueado = experimentoEnMarcha || Boolean(pendiente);
    entradasExperimento.forEach(e => e.disabled = bloqueado || entradasNoDisponibles.has(e));
    const datos = configuracionExperimento();
    document.getElementById("total-ejecuciones-experimento").textContent =
        bloqueado && experimentoActual ? experimentoActual.total :
        (configuracionValida(datos) ? datos.escenarios.length * datos.algoritmos.length * datos.replicas : 0);
    iniciarExperimento.disabled = bloqueado || ejecutando || !configuracionValida(datos);
    pausarExperimento.disabled = !experimentoEnMarcha || !pendiente || pausaSolicitada;
    continuarExperimento.disabled = experimentoEnMarcha || ejecutando || !pendiente;
    // No mezclamos una prueba individual con una replica experimental.
    if (!ejecutando) botonEjecutar.disabled = experimentoEnMarcha;
}

// Flask devuelve el estado y los resultados en JSON.
async function peticionExperimento(ruta, datos) {
    const opcionesPeticion = datos === undefined ? {} : {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify(datos)
    };
    const respuesta = await fetch(ruta, opcionesPeticion);
    const contenido = await respuesta.json().catch(() => ({}));
    if (!respuesta.ok) {
        const error = new Error(contenido.error || "Error HTTP " + respuesta.status);
        error.estado = contenido.estado;
        error.codigo = respuesta.status;
        throw error;
    }
    return contenido;
}

function mostrarEstadoExperimento(datos) {
    experimentoActual = datos;
    const url = new URL(window.location.href);
    url.searchParams.set("experimento", datos.identificador);
    window.history.replaceState(null, "", url);
    document.getElementById("progreso-experimento").hidden = false;
    document.getElementById("barra-progreso-experimento").value = datos.porcentaje;
    document.getElementById("texto-progreso-experimento").textContent =
        `${datos.realizadas} de ${datos.total} ejecuciones completadas (${datos.porcentaje.toFixed(1)} %)`;
    const tarea = datos.siguiente;
    document.getElementById("tarea-experimento").textContent = tarea ?
        `Siguiente: ${tarea.destinos} destinos - ${algoritmos[tarea.algoritmo].nombre} - Réplica ${tarea.replica}` :
        "Todas las réplicas completadas";
    document.getElementById("carpeta-experimento").textContent = "Resultados: resultados/" + datos.identificador;
    actualizarControlesExperimento();
}

function numeroExperimental(valor, decimales = 2) {
    return valor === null || valor === undefined ? "—" : Number(valor).toFixed(decimales);
}

function filaExperimental(tabla, valores) {
    const fila = tabla.insertRow();
    valores.forEach(valor => fila.insertCell().textContent = valor);
}

// =====================================================
// GRAFICAS DE LOS EXPERIMENTOS
// =====================================================

// Dibujamos las graficas con SVG sin instalar librerias externas.
function dibujarGraficaExperimental(id, resumen, campo, unidad, logaritmica = false) {
    const contenedor = document.getElementById(id);
    if (!contenedor) return;
    contenedor.replaceChildren();
    const escenarios = [...new Set(resumen.map(r => r.destinos))].sort((a,b) => a-b);
    const codigos = Object.keys(algoritmos).filter(c => resumen.some(r => r.algoritmo === c));
    const valido = v => typeof v === "number" && Number.isFinite(v) && (logaritmica ? v > 0 : v >= 0);
    const valores = resumen.map(r => r[campo]).filter(valido);
    if (!valores.length) {
        contenedor.textContent = "Sin datos disponibles para esta métrica.";
        return;
    }
    const transformar = v => logaritmica ? Math.log10(v) : v;
    const minimo = logaritmica ? Math.floor(Math.log10(Math.min(...valores))) : 0;
    const maximo = logaritmica ? Math.max(minimo + 1, Math.ceil(Math.log10(Math.max(...valores)))) :
        (campo === "diversidad_media" ? Math.max(Math.SQRT2, ...valores) : Math.max(...valores) * 1.1 || 1);
    const ancho = 760, alto = 300, izquierda = 82, derecha = 24, arriba = 25, abajo = 56;
    const w = ancho-izquierda-derecha, h = alto-arriba-abajo;
    const base = alto-abajo;
    const paso = w / escenarios.length;
    const x = n => izquierda + paso * (escenarios.indexOf(n) + .5);
    const y = v => base - (transformar(v)-minimo)/(maximo-minimo)*h;
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", `0 0 ${ancho} ${alto}`);
    svg.setAttribute("width", "100%");
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", unidad + (logaritmica ? " en escala logarítmica" : " por escenario"));
    function crear(tipo, atributos, texto, padre = svg) {
        const e = document.createElementNS(ns, tipo);
        Object.entries(atributos).forEach(([k,v]) => e.setAttribute(k,v));
        if (texto !== undefined) e.textContent = texto;
        padre.appendChild(e);
        return e;
    }
    const ticks = logaritmica ? Array.from({length:maximo-minimo+1}, (_,i) => 10**(minimo+i)) :
        Array.from({length:5}, (_,i) => maximo*i/4);
    for (const v of ticks) {
        crear("line", {x1:izquierda,x2:ancho-derecha,y1:y(v),y2:y(v),stroke:"#dce6ee"});
        crear("text", {x:izquierda-9,y:y(v)+4,"text-anchor":"end","font-size":11,fill:"#29465f"},
            v.toLocaleString("es-ES", {maximumSignificantDigits:4}));
    }
    crear("path", {d:`M${izquierda} ${arriba} V${base} H${ancho-derecha}`,stroke:"#70879a",fill:"none"});
    for (const n of escenarios) crear("text", {x:x(n),y:base+19,"text-anchor":"middle","font-size":12,fill:"#29465f"},n);
    crear("text", {x:izquierda+w/2,y:alto-8,"text-anchor":"middle","font-size":12,fill:"#29465f"},"Número de destinos");
    crear("text", {transform:`translate(15 ${arriba+h/2}) rotate(-90)`,"text-anchor":"middle","font-size":12,fill:"#29465f"},unidad);
    // Para el tiempo usamos logaritmo en el eje Y y conservamos los valores originales.
    // Si falta un escenario, no unimos los puntos a traves de ese hueco.
    for (const [j,codigo] of codigos.entries()) {
        const a = algoritmos[codigo];
        let anterior = null;
        for (const n of escenarios) {
            const r = resumen.find(f => f.destinos === n && f.algoritmo === codigo);
            const v = r?.[campo];
            if (!valido(v)) { anterior = null; continue; }
            const detalle = `${a.nombre} | ${n} destinos | ${numeroExperimental(v,6)} | ${r.replicas ?? "—"} réplicas`;
            if (logaritmica) {
                const p = [x(n),y(v)];
                if (anterior) crear("line", {x1:anterior[0],y1:anterior[1],x2:p[0],y2:p[1],stroke:a.color,"stroke-width":2});
                const marca = crear("circle", {cx:p[0],cy:p[1],r:5,fill:a.color,stroke:"white","stroke-width":1});
                crear("title", {}, detalle + (r.tiempos_agotados ? ` | ${r.tiempos_agotados} búsquedas agotaron el tiempo` : ""),marca);
                anterior = p;
            } else {
                const barra = Math.min(42,paso*.75/codigos.length);
                const bx = x(n) + (j-(codigos.length-1)/2)*barra;
                const marca = crear("rect", {x:bx-barra*.43,y:y(v),width:barra*.86,height:Math.max(0,base-y(v)),fill:a.color});
                crear("title", {}, detalle,marca);
                crear("text", {x:bx,y:y(v)-5,"text-anchor":"middle","font-size":10,fill:a.color},numeroExperimental(v,3));
            }
        }
    }
    contenedor.appendChild(svg);
}

function mostrarGraficasExperimento(datos) {
    const panel = document.getElementById("graficas-experimento");
    // Si falta el panel, no detenemos las replicas por un fallo visual.
    if (!panel) {
        console.warn("Actualiza index.html: faltan las graficas experimentales.");
        return;
    }
    panel.hidden = !datos.resumen.length;
    const configuracion = datos.configuracion || {};
    const escenarios = (configuracion.escenarios || []).join(", ");
    const provisional = datos.calidad_provisional ?? !datos.estado.finalizado;
    const etiquetaCalidad = document.getElementById("estado-calidad-experimento");
    if (etiquetaCalidad) etiquetaCalidad.textContent =
        `Experimento: ${escenarios || "—"} destinos; ${configuracion.numero_replicas ?? "—"} réplicas por algoritmo. ` +
        (provisional ? "Métricas provisionales: se recalculan con las nuevas réplicas." : "Métricas definitivas de este experimento.") +
        " Branch-and-Bound tiene un límite de tiempo; una búsqueda parcial no demuestra optimalidad.";
    dibujarGraficaExperimental("grafica-tiempo-experimento", datos.resumen, "tiempo_medio_ms", "Tiempo (ms)", true);
    dibujarGraficaExperimental("grafica-hipervolumen-experimento", datos.resumen, "hipervolumen_medio", "Hipervolumen");
    dibujarGraficaExperimental("grafica-diversidad-experimento", datos.resumen, "diversidad_media", "Diversidad normalizada");
    const leyenda = document.getElementById("leyenda-graficas-experimento");
    if (!leyenda) return;
    leyenda.replaceChildren();
    for (const [codigo,a] of Object.entries(algoritmos)) {
        if (!datos.resumen.some(r => r.algoritmo === codigo)) continue;
        const texto = document.createElement("span");
        texto.style.color = a.color;
        texto.style.marginRight = "1.5em";
        texto.textContent = "● " + a.nombre;
        leyenda.appendChild(texto);
    }
}

function mostrarResultadosExperimento(datos) {
    tablaResumenExperimento.replaceChildren();
    tablaReplicasExperimento.replaceChildren();
    for (const r of datos.resumen) {
        filaExperimental(tablaResumenExperimento, [r.destinos, algoritmos[r.algoritmo].nombre,
            r.replicas, numeroExperimental(r.porcentaje_factibles, 1), numeroExperimental(r.tiempo_medio_ms),
            numeroExperimental(r.tiempo_desviacion_ms), numeroExperimental(r.memoria_maxima_kib),
            numeroExperimental(r.distancia_minima_media, 4), numeroExperimental(r.riesgo_minimo_medio, 5),
            numeroExperimental(r.recargas_minimas_media), numeroExperimental(r.pareto_medio),
            numeroExperimental(r.hipervolumen_medio, 6), numeroExperimental(r.diversidad_media, 6)]);
    }
    for (const r of datos.replicas) {
        filaExperimental(tablaReplicasExperimento, [r.destinos, algoritmos[r.algoritmo].nombre,
            r.replica, r.semilla ?? "—", r.factible ? "Sí" : "No", numeroExperimental(r.tiempo_ms),
            numeroExperimental(r.memoria_pico_kib), numeroExperimental(r.distancia_minima, 4),
            numeroExperimental(r.riesgo_minimo, 5), r.recargas_minimas ?? "—", r.total_pareto,
            numeroExperimental(r.hipervolumen, 6), numeroExperimental(r.diversidad, 6)]);
    }
    document.getElementById("resultados-experimento").hidden = false;
    mostrarEstadoExperimento(datos.estado);
    // Un problema al dibujar no debe impedir guardar o ejecutar replicas.
    try {
        mostrarGraficasExperimento(datos);
    } catch (error) {
        console.error("Error al dibujar las graficas experimentales:", error);
    }
}

async function consultarResultadosExperimento() {
    const datos = await peticionExperimento("/experimentos/resultados?identificador=" +
        encodeURIComponent(experimentoActual.identificador));
    mostrarResultadosExperimento(datos);
}

// Cada peticion ejecuta una replica. Esperamos a que termine antes de lanzar otra.
async function recorrerExperimento() {
    while (!pausaSolicitada && !experimentoActual.finalizado) {
        const tarea = experimentoActual.siguiente;
        estadoExperimento.textContent = `Ejecutando ${algoritmos[tarea.algoritmo].nombre}, ${tarea.destinos} destinos, réplica ${tarea.replica}...`;
        const datos = await peticionExperimento("/experimentos/siguiente", {
            identificador: experimentoActual.identificador,
            realizadas: experimentoActual.realizadas
        });
        mostrarEstadoExperimento(datos.estado);
        await consultarResultadosExperimento();
    }
    estadoExperimento.textContent = experimentoActual.finalizado ?
        "Experimento finalizado. Resultados guardados en JSON y CSV." :
        "Experimento pausado. Pulsa Continuar para ejecutar la siguiente réplica.";
}

async function gestionarExperimento(nuevo) {
    if (experimentoEnMarcha || ejecutando) return;
    const configuracion = configuracionExperimento();
    if (nuevo && !configuracionValida(configuracion)) return;
    if (!nuevo && (!experimentoActual || experimentoActual.finalizado)) return;
    experimentoEnMarcha = true;
    pausaSolicitada = false;
    actualizarControlesExperimento();
    try {
        if (nuevo) {
            experimentoActual = null;
            tablaResumenExperimento.replaceChildren();
            tablaReplicasExperimento.replaceChildren();
            document.getElementById("resultados-experimento").hidden = true;
            estadoExperimento.textContent = "Preparando experimento...";
            mostrarEstadoExperimento(await peticionExperimento("/experimentos/iniciar", configuracion));
        } else {
            // Consultamos el servidor por si una replica termino tras un fallo de red.
            await consultarResultadosExperimento();
        }
        await recorrerExperimento();
    } catch (error) {
        if (error.estado) mostrarEstadoExperimento(error.estado);
        if (error.codigo === 404) experimentoActual = null;
        estadoExperimento.textContent = "Error: " + error.message +
            (experimentoActual && !experimentoActual.finalizado ? ". Puedes pulsar Continuar para consultar el progreso." : "");
        console.error(error);
    } finally {
        experimentoEnMarcha = false;
        actualizarControlesExperimento();
    }
}

formularioExperimento.addEventListener("submit", e => e.preventDefault());
formularioExperimento.addEventListener("input", actualizarControlesExperimento);
iniciarExperimento.addEventListener("click", () => gestionarExperimento(true));
continuarExperimento.addEventListener("click", () => gestionarExperimento(false));
pausarExperimento.addEventListener("click", () => {
    pausaSolicitada = true;
    estadoExperimento.textContent = "Pausa solicitada. Se guardará la réplica en curso antes de detenerse.";
    actualizarControlesExperimento();
});
estadoExperimento.textContent = "Selecciona la configuración e inicia el experimento.";
actualizarControlesExperimento();

// Recuperamos un experimento que sigue en memoria de Flask tras recargar la pagina.
// No ejecutamos ninguna replica hasta que el usuario pulse Continuar.
async function recuperarExperimento() {
    const identificador = new URLSearchParams(window.location.search).get("experimento");
    if (!identificador) return;
    experimentoEnMarcha = true;
    actualizarControlesExperimento();
    try {
        const datos = await peticionExperimento("/experimentos/resultados?identificador=" + encodeURIComponent(identificador));
        const config = datos.configuracion;
        for (const entrada of entradasExperimento) {
            if (entrada.name === "escenario_experimento") entrada.checked = config.escenarios.includes(Number(entrada.value));
            if (entrada.name === "algoritmo_experimento") entrada.checked = config.algoritmos.includes(entrada.value);
        }
        replicasExperimento.value = config.numero_replicas;
        mostrarResultadosExperimento(datos);
        estadoExperimento.textContent = datos.estado.finalizado ?
            "Experimento finalizado. Resultados recuperados." :
            "Experimento recuperado. Pulsa Continuar para ejecutar la siguiente réplica.";
    } catch (error) {
        experimentoActual = null;
        estadoExperimento.textContent = "No se pudo recuperar el experimento: " + error.message;
        console.error(error);
    } finally {
        experimentoEnMarcha = false;
        actualizarControlesExperimento();
    }
}
recuperarExperimento();
