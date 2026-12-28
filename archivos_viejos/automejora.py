import json
import os
import random
import datetime
from rutas_sistema import ruta_datos, BASE_INTERNA, registrar_error_silencioso

def _ruta_datos_editable():
    ruta_escribible = ruta_datos("datos_asistente.json")
    if not os.path.exists(ruta_escribible):
        ruta_paquete = os.path.join(BASE_INTERNA, "datos_asistente.json")
        if os.path.exists(ruta_paquete):
            try:
                with open(ruta_paquete, "r", encoding="utf-8") as f_in:
                    contenido = f_in.read()
                with open(ruta_escribible, "w", encoding="utf-8") as f_out:
                    f_out.write(contenido)
            except Exception as e:
                registrar_error_silencioso("copiar_datos_asistente", e)
    return ruta_escribible

def _cargar_dataset():
    ruta = _ruta_datos_editable()
    if not os.path.exists(ruta):
        return []
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            datos = json.load(f)
        return datos if isinstance(datos, list) else []
    except Exception as e:
        registrar_error_silencioso("cargar_dataset_automejora", e)
        return []

def _guardar_dataset(datos):
    ruta = _ruta_datos_editable()
    try:
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        registrar_error_silencioso("guardar_dataset_automejora", e)
        return False

def registrar_log(mensaje):
    try:
        ruta_log = ruta_datos("evolucion_liria.log")
        marca = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(ruta_log, "a", encoding="utf-8") as f:
            f.write(f"[{marca}] {mensaje}\n")
    except Exception as e:
        registrar_error_silencioso("registrar_log_automejora", e)

def reentrenar_cerebro():
    try:
        from entrenar_asistente import entrenar as _entrenar_oficial
        _entrenar_oficial()
        try:
            from asistente_ia import cargar_modelo
            cargar_modelo(forzar_reentrenar=True)
        except Exception:
            pass
        registrar_log("Pesos reentrenados con motor unificado.")
        return True, "Cerebro actualizado."
    except Exception as e:
        registrar_error_silencioso("reentrenar_cerebro", e)
        return False, str(e)

def aprender_nuevo_ejemplo(frase, intencion):
    datos = _cargar_dataset()
    frase_limpia = str(frase or "").strip().lower()
    intencion_limpia = str(intencion or "").strip()
    if not frase_limpia or not intencion_limpia:
        return "Necesito una frase y una intención válidas para aprender."

    if any(isinstance(d, dict) and str(d.get("frase", "")).lower() == frase_limpia for d in datos):
        return "Ya conocía esa frase exacta."

    datos.append({"frase": frase_limpia, "intencion": intencion_limpia})
    if not _guardar_dataset(datos):
        return "No pude guardar el nuevo aprendizaje en el almacenamiento interno."

    ok, msg = reentrenar_cerebro()
    return f"Aprendí que '{frase_limpia}' significa {intencion_limpia}. {msg}" if ok else f"Guardado, pero falló el reentrenamiento: {msg}"

def ciclo_automejora_autonoma():
    datos = [d for d in _cargar_dataset() if isinstance(d, dict) and d.get("frase") and d.get("intencion")]
    if not datos:
        return ""
    base = random.choice(datos)
    prefijo = random.choice(["liria ", "por favor ", "oye ", "puedes "])
    variacion = (prefijo + str(base["frase"]).lower()).strip()
    if not any(str(d.get("frase", "")).lower() == variacion for d in datos):
        datos.append({"frase": variacion, "intencion": base["intencion"]})
        _guardar_dataset(datos)
    _, msg = reentrenar_cerebro()
    return msg

