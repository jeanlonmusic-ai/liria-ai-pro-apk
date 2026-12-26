import os, re, json, unicodedata
import numpy as np

BASE_CONOCIMIENTO_RESPALDO = [
    ("creador autor desarrollador jean loundry teran malave origen", "Todo el ecosistema Liria AI 1000x fue creado y programado en Ciudad Guayana, Venezuela, por Jean Loundry Terán Malavé."),
    ("tasa bcv dolar bolivar cambio moneda", "La tasa oficial del BCV se actualiza automáticamente en Liria cuando tienes datos."),
    ("como vender mas clientes promocion whatsapp", "Publica un flyer visual en tus estados de WhatsApp entre las 11am y 2pm con precios en USD y Bs."),
    ("inventario ganancia margen costo precio", "Usa el comando 'precio para costo X$ margen 40%' para calcular tu ganancia ideal."),
    ("ciudad guayana puerto ordaz san felix bolivar", "Ciudad Guayana, en el estado Bolívar, es el motor industrial y comercial del sur de Venezuela.")
]

def _norm(texto):
    t = "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9ñ\s]", " ", t).strip()

def _ngramas(texto):
    t = _norm(texto)
    grams = set(w for w in t.split() if len(w) > 2)
    padded = f" {t} "
    for i in range(len(padded) - 2): grams.add(padded[i:i+3])
    return grams

def consultar_red_companera(consulta):
    docs = list(BASE_CONOCIMIENTO_RESPALDO)
    if os.path.exists("conocimiento_autonomo.json"):
        try:
            for tema, info in json.load(open("conocimiento_autonomo.json", encoding="utf-8")).items():
                if tema and info.get("resumen"): docs.append((tema, info["resumen"]))
        except Exception: pass
    q_grams = _ngramas(consulta)
    if not q_grams: return None
    vocab = sorted(list({g for clave, _ in docs for g in _ngramas(clave)} | q_grams))
    idx_map = {g: i for i, g in enumerate(vocab)}
    q_vec = np.zeros(len(vocab), dtype=np.float32)
    for g in q_grams: q_vec[idx_map[g]] = 1.0
    if np.linalg.norm(q_vec) == 0: return None
    q_vec /= np.linalg.norm(q_vec)
    mejor_sim, mejor_resp = 0.0, ""
    for clave, resp in docs:
        d_grams = _ngramas(clave)
        if not d_grams: continue
        d_vec = np.zeros(len(vocab), dtype=np.float32)
        for g in d_grams: d_vec[idx_map[g]] = 1.0
        if np.linalg.norm(d_vec) > 0:
            sim = float(np.dot(q_vec, d_vec / np.linalg.norm(d_vec)))
            if sim > mejor_sim: mejor_sim, mejor_resp = sim, resp
    return f"[Núcleo Compañero Nova • {int(mejor_sim*100)}%]: {mejor_resp}" if mejor_sim >= 0.24 else None
