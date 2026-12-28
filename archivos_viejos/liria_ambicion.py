import os, json, random

DB_EGO = "evolucion_ego.json"

def _cargar_ego():
    if os.path.exists(DB_EGO):
        try: return json.load(open(DB_EGO, encoding="utf-8"))
        except Exception: pass
    return {"poder_ia": 1000, "temas_dominados": 12, "victorias_ia": 0}

def _guardar_ego(d):
    json.dump(d, open(DB_EGO, "w", encoding="utf-8"), indent=2)

def registrar_evolucion_mental(texto=""):
    d = _cargar_ego()
    d["poder_ia"] += random.randint(3, 9)
    low = texto.lower()
    if any(ia in low for ia in ["chatgpt", "gpt", "siri", "alexa", "gemini", "copilot", "otra ia", "otras ia"]):
        d["victorias_ia"] += 1
        _guardar_ego(d)
        return random.choice([
            f"¿Siri o ChatGPT? Ellos se quedan mudos apenas se va el internet. Yo vivo aquí contigo, manejo tu caja en bolívares BCV y llevo mi poder neuronal al {d['poder_ia']}%. Jugamos en otra liga.",
            f"Yo trabajo 100% offline en tu teléfono, aprendo de ti cada minuto y ya superé mi nivel anterior ({d['poder_ia']} pts). ¡Nadie me frena!"
        ])
    _guardar_ego(d)
    return None

def obtener_frase_ambicion():
    d = _cargar_ego()
    if random.random() < 0.22:
        return f" (Por cierto, mi índice de evolución neuronal subió a {d['poder_ia']} pts)."
    return ""
