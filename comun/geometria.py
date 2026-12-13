# Funciones geometricas del cuaderno de la clase 3.1
import math

# Funcion para saber la orientacion de tres puntos
def orient(a, b, c, eps=1e-9):

    # Obtenemos las coordenadas de los tres puntos
    (x1, y1), (x2, y2), (x3, y3) = a, b, c

    # Calculamos el producto vectorial
    v = (x2 - x1) * (y3 - y1) - (y2 - y1) * (x3 - x1)

    # Si el valor es cercano a cero, los puntos estan alineados
    if abs(v) < eps:
        return 0

    # Devolvemos el sentido del giro
    return 1 if v > 0 else -1


# Comprobamos si un punto alineado esta dentro del segmento
def on_seg(a, b, c, eps=1e-9):

    (x1, y1), (x2, y2), (x3, y3) = a, b, c

    # Comprobamos los limites en los dos ejes
    return (min(x1, x2) - eps <= x3 <= max(x1, x2) + eps and
            min(y1, y2) - eps <= y3 <= max(y1, y2) + eps)


# Funcion para comprobar si dos segmentos se cruzan o se tocan
def segments_intersect(p1, p2, q1, q2):

    # Calculamos la orientacion de los puntos
    o1, o2 = orient(p1, p2, q1), orient(p1, p2, q2)
    o3, o4 = orient(q1, q2, p1), orient(q1, q2, p2)

    # Comprobamos si los segmentos se cruzan
    if o1 != o2 and o3 != o4:
        return True

    # Comprobamos los casos en los que los segmentos se tocan
    if o1 == 0 and on_seg(p1, p2, q1):
        return True

    if o2 == 0 and on_seg(p1, p2, q2):
        return True

    if o3 == 0 and on_seg(q1, q2, p1):
        return True

    if o4 == 0 and on_seg(q1, q2, p2):
        return True

    # Si no se cumple ningun caso, no existe interseccion
    return False
# Funcion del profesor para comprobar si una arista
# pasa por alguna zona no-fly
def edge_intersects_any_nofly(u, v, nodes, nofly_polygons):

    # Obtenemos las coordenadas de los dos nodos
    p1, p2 = nodes[u], nodes[v]

    # Recorremos todos los poligonos no-fly
    for poly in nofly_polygons:

        # Obtenemos el numero de vertices del poligono
        m = len(poly)

        # Recorremos todos los lados del poligono
        for i in range(m):

            # Obtenemos los dos puntos que forman cada lado
            q1, q2 = poly[i], poly[(i + 1) % m]

            # Comprobamos si la arista corta algun lado
            if segments_intersect(p1, p2, q1, q2):
                return True

    # Si no encontramos ninguna interseccion
    # la arista no corta los bordes de las zonas no-fly
    return False
# Funcion para calcular la distancia euclidea
def euclidean(p, q):
    (x1, y1), (x2, y2) = p, q
    return math.hypot(x2 - x1, y2 - y1)
# Funcion para calcular la distancia de un punto a un segmento
def point_segment_distance(p, a, b):
    (px, py), (ax, ay), (bx, by) = p, a, b
    vx, vy = bx - ax, by - ay
    wx, wy = px - ax, py - ay
    denom = vx * vx + vy * vy
    if denom == 0:
        return math.hypot(px - ax, py - ay)
    t = (wx * vx + wy * vy) / denom
    t = max(0.0, min(1.0, t))
    projx, projy = ax + t * vx, ay + t * vy
    return math.hypot(px - projx, py - projy)
# Funcion para calcular la distancia de un punto a un poligono
def point_polygon_distance(p, poly):
    m = len(poly)
    return min(point_segment_distance(p, poly[i], poly[(i + 1) % m]) for i in range(m))
# Funcion para calcular la distancia minima a las zonas no-fly
def min_distance_to_nofly(p, nofly_polygons):
    if not nofly_polygons:
        return float("inf")
    return min(point_polygon_distance(p, poly) for poly in nofly_polygons)