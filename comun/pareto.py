# =====================================================
# COMPROBAR SI UNA SOLUCION DOMINA A OTRA
# =====================================================

def dominates(a, b):

    # Redondeamos para evitar pequeñas diferencias
    # producidas por los numeros decimales
    distancia_a = round(a["distancia_total"], 9)
    distancia_b = round(b["distancia_total"], 9)

    riesgo_a = round(a["riesgo_total"], 9)
    riesgo_b = round(b["riesgo_total"], 9)

    recargas_a = a["numero_recargas"]
    recargas_b = b["numero_recargas"]

    # La solucion A no debe ser peor que B
    # en ninguno de los tres objetivos
    no_peor = (
        distancia_a <= distancia_b and
        riesgo_a <= riesgo_b and
        recargas_a <= recargas_b
    )

    # Ademas debe ser mejor en algun objetivo
    mejor = (
        distancia_a < distancia_b or
        riesgo_a < riesgo_b or
        recargas_a < recargas_b
    )

    return no_peor and mejor


# =====================================================
# COMPROBAR SI DOS SOLUCIONES TIENEN LOS MISMOS VALORES
# =====================================================

def mismos_objetivos(a, b):

    return (
        round(a["distancia_total"], 9) ==
        round(b["distancia_total"], 9)

        and

        round(a["riesgo_total"], 9) ==
        round(b["riesgo_total"], 9)

        and

        a["numero_recargas"] ==
        b["numero_recargas"]
    )


# =====================================================
# ACTUALIZAR EL FRENTE DE PARETO
# =====================================================

def actualizar_pareto(pareto, resultado):

    # Comprobamos si la nueva solucion esta dominada
    # por alguna de las que tenemos guardadas
    for solucion in pareto:

        if dominates(solucion, resultado):

            return False

        # Evitamos guardar soluciones con los mismos
        # valores en los tres objetivos
        if mismos_objetivos(solucion, resultado):

            return False

    # Eliminamos las soluciones que estan dominadas
    # por la nueva solucion
    pareto[:] = [
        solucion for solucion in pareto
        if not dominates(resultado, solucion)
    ]

    # Añadimos la nueva solucion al frente de Pareto
    pareto.append(resultado)

    return True
