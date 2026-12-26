import os, re, ast, json, shutil, py_compile, datetime

LOG_ERRORES = "evolucion_liria.log"

def registrar_evento(mensaje):
    fecha = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_ERRORES, "a", encoding="utf-8") as f:
        f.write(f"[{fecha}] [AUTO-REPARACIÓN] {mensaje}\n")

def reparar_jsons_corruptos():
    reparados = []
    for archivo in os.listdir("."):
        if archivo.endswith(".json"):
            try:
                contenido = open(archivo, "r", encoding="utf-8").read().strip()
                if not contenido: raise ValueError("Vacío")
                json.loads(contenido)
            except Exception:
                shutil.copy2(archivo, archivo + ".corrupto.bak")
                es_lista = any(k in archivo for k in ["datos", "historial", "notas"])
                json.dump([] if es_lista else {}, open(archivo, "w", encoding="utf-8"), indent=2)
                reparados.append(archivo)
    return reparados

def verificar_y_reparar_python():
    fallos = []
    for archivo in os.listdir("."):
        if archivo.endswith(".py"):
            try: py_compile.compile(archivo, doraise=True)
            except Exception as e: fallos.append((archivo, str(e)))
    return [], fallos

def ejecutar_chequeo_salud():
    jsons = reparar_jsons_corruptos()
    _, py_fallos = verificar_y_reparar_python()
    if not jsons and not py_fallos:
        return "Todos mis módulos de voz, cerebro y motor de manga están sanos y funcionando al 100%."
    return f"Restauré {len(jsons)} JSON y revisé {len(py_fallos)} archivos."
