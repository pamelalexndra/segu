from flask import request


def text_field(name, maximum, minimum=1):
    value = request.form.get(name, '').strip()
    if not minimum <= len(value) <= maximum:
        raise ValueError(f'{name}: longitud entre {minimum} y {maximum}.')
    return value



def integer(value, low=0, high=100000):
    result = int(value)
    if not low <= result <= high:
        raise ValueError('Cantidad fuera de rango.')
    return result

