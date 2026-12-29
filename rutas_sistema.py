import os
import datetime
import traceback

def obtener_storage_interno():
    try:
        from android.storage import app_storage_path
        ruta = app_storage_path()
        os.makedirs(ruta, exist_ok=True)
        return ruta
    except Exception:
        ruta = os.path.abspath(".")
        os.makedirs(ruta, exist_ok=True)
        return ruta

def obtener_carpeta_descargas():
    for candidata in ["/sdcard/Download/Liria_AI", "/storage/emulated/0/Download/Liria_AI"]:
        try:
            os.makedirs(candidata, exist_ok=True)
            return candidata
        except Exception:
            continue
    return obtener_storage_interno()

BASE_INTERNA = obtener_storage_interno()
CARPETA_DATOS = BASE_INTERNA
LOG_ERRORES = os.path.join(BASE_INTERNA, "errores_internos.log")

def ruta_datos(nombre_archivo):
    return os.path.join(BASE_INTERNA, nombre_archivo)

def ruta_salida(subcarpeta=""):
    destino = os.path.join(BASE_INTERNA, "salidas_liria", subcarpeta) if subcarpeta else os.path.join(BASE_INTERNA, "salidas_liria")
    os.makedirs(destino, exist_ok=True)
    return destino

def registrar_error_silencioso(origen, err=None):
    try:
        marca = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        traza = traceback.format_exc() if err is not None else "Error sin traza"
        with open(LOG_ERRORES, "a", encoding="utf-8") as f:
            f.write(f"\n[{marca}] MÓDULO: {origen}\n{traza}\n" + "-" * 45 + "\n")
    except Exception:
        pass

def leer_log_errores(max_caracteres=2500):
    if not os.path.exists(LOG_ERRORES):
        return "Sin errores internos registrados."
    try:
        with open(LOG_ERRORES, encoding="utf-8") as f:
            contenido = f.read().strip()
        if not contenido:
            return "El registro de errores está limpio."
        return "ÚLTIMOS ERRORES INTERNOS:\n" + contenido[-max_caracteres:]
    except Exception as e:
        return f"No se pudo leer el log: {e}"

def limpiar_log_errores():
    try:
        if os.path.exists(LOG_ERRORES):
            os.remove(LOG_ERRORES)
        return "Registro de errores limpiado correctamente."
    except Exception as e:
        return f"No se pudo limpiar el log: {e}"
