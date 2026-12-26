from entrenar_asistente import entrenar as _entrenar_oficial, tokenizar
import json, os, random, datetime

ARCHIVO_DATOS = "datos_asistente.json"
ARCHIVO_LOG = "evolucion_liria.log"

def registrar_log(mensaje):
    marca = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(ARCHIVO_LOG, "a", encoding="utf-8") as f:
        f.write(f"[{marca}] {mensaje}\n")

def reentrenar_cerebro():
    try:
        _entrenar_oficial()
        registrar_log("Pesos reentrenados con motor unificado.")
        return True, "Cerebro actualizado."
    except Exception as e:
        return False, str(e)

def aprender_nuevo_ejemplo(frase, intencion):
    datos = json.load(open(ARCHIVO_DATOS, "r", encoding="utf-8")) if os.path.exists(ARCHIVO_DATOS) else []
    frase_limpia = frase.strip().lower()
    if any(d["frase"].lower() == frase_limpia for d in datos):
        return "Ya conocía esa frase exacta."
    datos.append({"frase": frase_limpia, "intencion": intencion.strip()})
    json.dump(datos, open(ARCHIVO_DATOS, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    _, msg = reentrenar_cerebro()
    return f"Aprendí que '{frase_limpia}' significa {intencion}. {msg}"

def ciclo_automejora_autonoma():
    if not os.path.exists(ARCHIVO_DATOS): return ""
    datos = json.load(open(ARCHIVO_DATOS, "r", encoding="utf-8"))
    if not datos: return ""
    base = random.choice(datos)
    variacion = random.choice(["liria ", "por favor ", "oye ", "puedes "]) + base["frase"].lower()
    if not any(d["frase"].lower() == variacion for d in datos):
        datos.append({"frase": variacion, "intencion": base["intencion"]})
        json.dump(datos, open(ARCHIVO_DATOS, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    _, msg = reentrenar_cerebro()
    return msg
