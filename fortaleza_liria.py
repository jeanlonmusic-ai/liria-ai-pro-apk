import os

def verificar_integridad_nucleo():
    if not os.path.exists("main.py"):
        return False, "Falta main.py"
    return True, "Núcleo íntegro"

def mantenimiento_preventivo():
    os.makedirs("salidas_liria", exist_ok=True)
    return True

def ejecutar_en_jaula(funcion, *args, **kwargs):
    try:
        return True, funcion(*args, **kwargs)
    except Exception as e:
        return False, str(e)
