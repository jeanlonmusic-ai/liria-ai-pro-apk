import os, json, datetime
import numpy as np
from entrenar_asistente import tokenizar

def registrar_tema_pendiente(tema):
    try:
        arq = "pendientes_estudio.json"
        lista = json.load(open(arq, "r", encoding="utf-8")) if os.path.exists(arq) else []
        if tema not in lista:
            lista.append(tema)
            json.dump(lista[-20:], open(arq, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    except Exception:
        pass

def procesar_cola_estudio_online():
    arq = "pendientes_estudio.json"
    if not os.path.exists(arq): return
    try:
        lista = json.load(open(arq, "r", encoding="utf-8"))
        if not lista: return
        tema = lista[0]
        from buscador_google import buscar_en_google
        res = buscar_en_google(tema, abrir_navegador=False)
        if res and "no pude obtener" not in res.lower():
            con_file = "conocimiento_autonomo.json"
            con = json.load(open(con_file, "r", encoding="utf-8")) if os.path.exists(con_file) else {}
            con[tema.lower()] = {"fecha": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "resumen": res[:600]}
            json.dump(con, open(con_file, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            lista.pop(0)
            json.dump(lista, open(arq, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    except Exception:
        pass

def latido_autonomo():
    procesar_cola_estudio_online()
    try:
        from automejora import ciclo_automejora_autonoma
        ciclo_automejora_autonoma()
    except Exception:
        pass
