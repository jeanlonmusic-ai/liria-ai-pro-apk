import os, json, random, datetime
from automejora import reentrenar_cerebro, registrar_log

ARCHIVO_CONOCIMIENTO = "conocimiento_autonomo.json"
ARCHIVO_DATOS = "datos_asistente.json"
TEMAS_EVOLUCION = ["Red neuronal artificial", "Aprendizaje automático", "Robótica", "Ciudad Guayana", "Criptografía", "Inteligencia artificial"]

def ejecutar_autodesarrollo(tema_objetivo=None):
    conocimiento = json.load(open(ARCHIVO_CONOCIMIENTO, encoding="utf-8")) if os.path.exists(ARCHIVO_CONOCIMIENTO) else {}
    if not tema_objetivo:
        pendientes = [t for t in TEMAS_EVOLUCION if t.lower() not in conocimiento]
        tema_objetivo = random.choice(pendientes if pendientes else TEMAS_EVOLUCION)
    tema_limpio = tema_objetivo.strip().lower()
    try:
        from buscador_google import buscar_en_google
        resumen = buscar_en_google(tema_limpio)
    except Exception:
        resumen = ""
    if not resumen or "no pude obtener" in resumen.lower():
        from motor_autonomo_apk import registrar_tema_pendiente
        registrar_tema_pendiente(tema_limpio)
        return f"Sin conexión estable ahora mismo. Anoté '{tema_limpio}' en mi cola autónoma."
    conocimiento[tema_limpio] = {"fecha": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "resumen": resumen[:600]}
    json.dump(conocimiento, open(ARCHIVO_CONOCIMIENTO, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    reentrenar_cerebro()
    registrar_log(f"Auto-desarrollo completado en '{tema_limpio}'.")
    return f"He completado un ciclo de auto-desarrollo sobre {tema_limpio}. {resumen[:180].strip()}..."
