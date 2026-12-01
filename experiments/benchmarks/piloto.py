def limitar(valor, minimo, maximo):
    """Devuelve valor limitado al intervalo cerrado. Rechaza intervalos invertidos."""
    if minimo > maximo:
        raise ValueError("Intervalo invertido")
    return max(minimo, min(valor, maximo))


def signo(valor):
    """Devuelve -1, 0 o 1 según el signo del número."""
    if valor < 0:
        return -1
    return int(valor > 0)


def es_par(valor):
    """Indica si el entero es divisible por dos."""
    return valor % 2 == 0
