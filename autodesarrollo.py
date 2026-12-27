import os
import json
import random
import datetime
from rutas_sistema import ruta_datos, registrar_error_silencioso

TEMAS_EVOLUCION = [
    "Red neuronal artificial",
    "Aprendizaje automático",
    "Robótica",
    "Ciudad Guayana",
    "Criptografía",
    "Inteligencia artificial",
]

def _registrar_tema_cola(tema):
    try:
        from motor_autonomo_apk import registrar_tema_pendiente
        registrar_tema_pendiente(tema)
        return
    except Exception:
        pass
    try:
        ruta_cola = ruta_datos("cola_autodesarrollo.json")
        cola = []
        if os.path.exists(ruta_cola):
            with open(ruta_cola, "r", encoding="utf-8") as f:
                cola = json.load(f)
        if tema not in cola:
            cola.append(tema)
            with open(ruta_cola, "w", encoding="utf-8") as f:
                json.dump(cola, f, ensure_ascii=False, indent=2)
    except Exception as e:
        registrar_error_silencioso("autodesarrollo_cola", e)

def _reentrenar_seguro():
    try:
        from automejora import reentrenar_cerebro
        reentrenar_cerebro()
        return
    except Exception:
        pass
    try:
        from asistente_ia import cargar_modelo
        cargar_modelo(forzar_reentrenar=True)
    except Exception as e:
        registrar_error_silencioso("autodesarrollo_reentrenar", e)

def _log_seguro(mensaje):
    try:
        from automejora import registrar_log
        registrar_log(mensaje)
    except Exception:
        pass

def ejecutar_autodesarrollo(tema_objetivo=None):
    ruta_conocimiento = ruta_datos("conocimiento_autonomo.json")
    conocimiento = {}
    if os.path.exists(ruta_conocimiento):
        try:
            with open(ruta_conocimiento, "r", encoding="utf-8") as f:
                conocimiento = json.load(f)
        except Exception as e:
            registrar_error_silencioso("leer_conocimiento_autonomo", e)
            conocimiento = {}

    if not tema_objetivo:
        pendientes = [t for t in TEMAS_EVOLUCION if t.lower() not in conocimiento]
        tema_objetivo = random.choice(pendientes if pendientes else TEMAS_EVOLUCION)

    tema_limpio = str(tema_objetivo).strip().lower()
    if not tema_limpio:
        tema_limpio = "inteligencia artificial"

    try:
        from buscador_google import buscar_en_google
        resumen = buscar_en_google(tema_limpio) or ""
    except Exception as e:
        registrar_error_silencioso("autodesarrollo_buscador", e)
        resumen = ""

    if not resumen or "no pude obtener" in resumen.lower() or "sin conexión" in resumen.lower():
        _registrar_tema_cola(tema_limpio)
        return f"Sin conexión estable ahora mismo. Anoté '{tema_limpio}' en mi cola autónoma para estudiarlo apenas vuelva el internet."

    conocimiento[tema_limpio] = {
        "fecha": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "resumen": resumen[:600],
    }

    try:
        with open(ruta_conocimiento, "w", encoding="utf-8") as f:
            json.dump(conocimiento, f, ensure_ascii=False, indent=2)
    except Exception as e:
        registrar_error_silencioso("guardar_conocimiento_autonomo", e)
        return f"Aprendí sobre '{tema_limpio}', pero hubo un aviso al guardar en memoria interna: {e}"

    _reentrenar_seguro()
    _log_seguro(f"Auto-desarrollo completado en '{tema_limpio}'.")
    return f"He completado un ciclo de auto-desarrollo sobre {tema_limpio}. {resumen[:180].strip()}..."
