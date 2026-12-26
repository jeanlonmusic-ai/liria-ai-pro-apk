import os, re, json, unicodedata
from buscador_google import buscar_en_google
from autoreparacion import ejecutar_chequeo_salud

ARCHIVO_CONOCIMIENTO = "conocimiento_autonomo.json"

def _sin_tildes(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")

def es_pregunta_o_consulta(texto):
    t = _sin_tildes(re.sub(r"[¿?¡!.,;:]+", " ", texto).strip())
    if "?" in texto or "¿" in texto: return True
    inicios = ("que es ", "quien es ", "quien fue ", "como funciona ", "por que ", "cual es ", "donde queda ", "explicame ", "dime que es ", "cuentame sobre ", "hablame de ", "define ", "repara", "diagnostico", "chequeo")
    return t.startswith(inicios) or any(k in t for k in ["reparate", "autoreparacion", "revisa tu codigo"])

def responder_pregunta(texto):
    t_orig = re.sub(r"[¿?¡!.,;:]+", " ", texto.strip()).strip()
    t = _sin_tildes(re.sub(r"\s+", " ", t_orig))
    if any(p in t for p in ["reparate", "diagnostico", "chequeo de salud", "autoreparacion", "revisa tu codigo"]):
        return ejecutar_chequeo_salud()
    if any(p in t for p in ["quien eres", "como te llamas", "que eres"]):
        return "Soy Liria, una inteligencia artificial neuronal autónoma creada por Jean Loundry Terán Malavé."
    tema_orig = re.sub(r"^(?:dime|cuentame|explícame|explicame|sabes|liria|oye)?\s*(?:qué es|que es|quién es|quien es|cómo funciona|como funciona|sobre|acerca de|de|define)\s+", "", t_orig, flags=re.IGNORECASE).strip() or t_orig
    con = json.load(open(ARCHIVO_CONOCIMIENTO, encoding="utf-8")) if os.path.exists(ARCHIVO_CONOCIMIENTO) else {}
    for clave, info in con.items():
        if _sin_tildes(tema_orig) in _sin_tildes(clave) and info.get("resumen"):
            return f"Según lo que ya estudié sobre {clave}: {info['resumen'][:360]}"
    res_google = buscar_en_google(tema_orig, abrir_navegador=False)
    if res_google and "no pude obtener" not in res_google.lower():
        con[tema_orig.lower()] = {"resumen": res_google[:600]}
        json.dump(con, open(ARCHIVO_CONOCIMIENTO, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        return res_google
    return None
