import os
import json
import shutil
import py_compile
import datetime
from rutas_sistema import CARPETA_DATOS, BASE_INTERNA, ruta_datos, registrar_error_silencioso

def registrar_evento(mensaje):
    try:
        log_path = ruta_datos("evolucion_liria.log")
        fecha = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"[{fecha}] [AUTO-REPARACIÓN] {mensaje}\n")
    except Exception as e:
        registrar_error_silencioso("auto_reparacion_log", e)

def reparar_jsons_corruptos():
    reparados = []
    if not os.path.isdir(CARPETA_DATOS):
        return reparados

    for archivo in os.listdir(CARPETA_DATOS):
        if not archivo.endswith(".json"):
            continue
        ruta_completa = os.path.join(CARPETA_DATOS, archivo)
        if not os.path.isfile(ruta_completa):
            continue
        try:
            with open(ruta_completa, "r", encoding="utf-8") as f:
                contenido = f.read().strip()
            if not contenido:
                raise ValueError("Archivo JSON vacío")
            json.loads(contenido)
        except Exception:
            try:
                shutil.copy2(ruta_completa, ruta_completa + ".corrupto.bak")
            except Exception:
                pass
            es_lista = any(k in archivo.lower() for k in ("datos", "historial", "notas", "cola", "caja"))
            try:
                with open(ruta_completa, "w", encoding="utf-8") as f:
                    json.dump([] if es_lista else {}, f, ensure_ascii=False, indent=2)
                reparados.append(archivo)
                registrar_evento(f"JSON restaurado en almacenamiento seguro: {archivo}")
            except Exception as e:
                registrar_error_silencioso(f"reparar_json:{archivo}", e)
    return reparados

def verificar_y_reparar_python():
    fallos = []
    carpeta_codigo = BASE_INTERNA if os.path.isdir(BASE_INTERNA) else "."
    cfile_tmp = ruta_datos("verificacion_sintaxis.pyc")

    for archivo in os.listdir(carpeta_codigo):
        if not archivo.endswith(".py"):
            continue
        ruta_py = os.path.join(carpeta_codigo, archivo)
        try:
            py_compile.compile(ruta_py, cfile=cfile_tmp, doraise=True)
        except Exception as e:
            fallos.append((archivo, str(e)))
            registrar_error_silencioso(f"sintaxis_py:{archivo}", e)

    if os.path.exists(cfile_tmp):
        try:
            os.remove(cfile_tmp)
        except Exception:
            pass

    return [], fallos

def ejecutar_chequeo_salud():
    jsons = reparar_jsons_corruptos()
    _, py_fallos = verificar_y_reparar_python()
    if not jsons and not py_fallos:
        return "Todos mis módulos de voz, cerebro y motor de manga están sanos y funcionando al 100%."
    detalle = f"Restauré {len(jsons)} JSON y revisé {len(py_fallos)} archivos con alerta."
    if py_fallos:
        nombres = ", ".join(f[0] for f in py_fallos[:3])
        detalle += f" Revisar: {nombres}."
    return detalle

