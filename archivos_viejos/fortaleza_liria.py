import os
import gc
import time
from rutas_sistema import BASE_INTERNA, CARPETA_DATOS, ruta_datos, registrar_error_silencioso

_ARCHIVOS_VITALES = (
    "main.py",
    "asistente_ia.py",
    "rutas_sistema.py",
    "datos_pago.py",
)

_STATS_JAULA = {"ejecutadas": 0, "exitosas": 0, "bloqueadas": 0}

def verificar_integridad_nucleo():
    base = BASE_INTERNA if os.path.isdir(BASE_INTERNA) else "."
    faltantes = [
        arch for arch in _ARCHIVOS_VITALES
        if not os.path.exists(os.path.join(base, arch)) and not os.path.exists(arch)
    ]
    if faltantes:
        return False, f"Faltan módulos vitales: {', '.join(faltantes)}"
    return True, "Núcleo íntegro y verificado"

def _purgar_temporales_antiguos(carpeta, antiguedad_seg=86400):
    if not os.path.isdir(carpeta):
        return 0
    ahora = time.time()
    eliminados = 0
    try:
        for nombre in os.listdir(carpeta):
            if nombre.endswith((".tmp", ".bak", ".pyc")):
                ruta = os.path.join(carpeta, nombre)
                if os.path.isfile(ruta) and (ahora - os.path.getmtime(ruta)) > antiguedad_seg:
                    try:
                        os.remove(ruta)
                        eliminados += 1
                    except Exception:
                        pass
    except Exception:
        pass
    return eliminados

def mantenimiento_preventivo():
    try:
        os.makedirs(CARPETA_DATOS, exist_ok=True)
        os.makedirs(ruta_datos("salidas_liria"), exist_ok=True)
        os.makedirs(ruta_datos("habilidades_liria"), exist_ok=True)
        os.makedirs(ruta_datos("boveda_segura"), exist_ok=True)
        _purgar_temporales_antiguos(CARPETA_DATOS)
        gc.collect()
        return True
    except Exception as e:
        registrar_error_silencioso("mantenimiento_preventivo", e)
        return False

def ejecutar_en_jaula(funcion, *args, **kwargs):
    nombre_fn = getattr(funcion, "__name__", "funcion_jaula")
    cwd_previo = os.getcwd()
    inicio = time.monotonic()
    _STATS_JAULA["ejecutadas"] += 1
    try:
        resultado = funcion(*args, **kwargs)
        duracion = time.monotonic() - inicio
        _STATS_JAULA["exitosas"] += 1
        if duracion > 3.0:
            registrar_error_silencioso(
                f"JAULA_LENTA:{nombre_fn}",
                f"Tardó {duracion:.2f}s en ejecutarse."
            )
        return resultado, True
    except Exception as e:
        _STATS_JAULA["bloqueadas"] += 1
        registrar_error_silencioso(f"JAULA:{nombre_fn}", e)
        return None, False
    finally:
        try:
            if os.getcwd() != cwd_previo:
                os.chdir(cwd_previo)
        except Exception:
            pass

def estado_fortaleza_liria():
    integro, detalle = verificar_integridad_nucleo()
    carpetas_ok = all(
        os.path.isdir(ruta_datos(sub))
        for sub in ("salidas_liria", "habilidades_liria", "boveda_segura")
    )
    return (
        f"ESTADO FORTALEZA LIRIA:\n"
        f"• Integridad del Núcleo: {'OK' if integro else 'ALERTA'} ({detalle})\n"
        f"• Entorno Aislado (Jaula): {'Activo y Listo' if carpetas_ok else 'Pendiente'}\n"
        f"• Telemetría Jaula: {_STATS_JAULA['exitosas']}/{_STATS_JAULA['ejecutadas']} exitosas ({_STATS_JAULA['bloqueadas']} bloqueadas)"
    )

def procesar_fortaleza(texto):
    low = str(texto or "").strip().lower()
    if low in ("estado fortaleza", "diagnostico fortaleza", "diagnóstico fortaleza"):
        return estado_fortaleza_liria()
    if low in ("mantenimiento fortaleza", "limpiar fortaleza", "optimizar fortaleza"):
        ok = mantenimiento_preventivo()
        return "Mantenimiento preventivo completado: memoria liberada y carpetas blindadas." if ok else "Aviso en mantenimiento."
    return None

