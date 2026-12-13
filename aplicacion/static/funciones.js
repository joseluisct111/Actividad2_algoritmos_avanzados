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

    const solicitud = ++solicitudActual;

    const representacion = document.querySelector(
        'input[name="representacion"]:checked'
    ).value;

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
// EVENTOS DE LA APLICACION
// =====================================================

// Visualizamos al pulsar el boton
botonVisualizar.addEventListener(
    "click",
    visualizarEscenario
);

// Actualizamos al cambiar la representacion
opciones.forEach(function (opcion) {

    opcion.addEventListener(
        "change",
        visualizarEscenario
    );

});

// Comprobamos la ruta al cambiar de instancia
selectorInstancia.addEventListener(
    "change",
    async function () {

        await comprobarRutaPrueba();

        await visualizarEscenario();

    }
);

// Comprobamos la ruta al iniciar la aplicacion
comprobarRutaPrueba();
