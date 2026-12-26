import os, re, json, random

ARCHIVO_RPG = "aventura_rpg.json"
ESCENAS = [
    {"texto": "Estás frente a la Fortaleza de Cristal en el Valle de Orión. Dos caminos se abren: el Puente de Hierro o el Bosque Susurrante.", "opciones": {"puente": "Cruzas el Puente de Hierro. Un Guardián te reta con un acertijo numérico.", "bosque": "Entras al Bosque Susurrante y encuentras un cofre con +50 de oro."}},
    {"texto": "En la Cámara del Núcleo brilla la Gema de Liria. Puedes analizarla o tomarla rápido.", "opciones": {"analizar": "Descubres un código ancestral que desactiva las trampas (+100 XP).", "tomar": "Las estatuas cobran vida, pero logras escapar con la gema."}}
]

def procesar_juegos_rpg(texto):
    low = texto.strip().lower()
    if any(p in low for p in ["inicia aventura", "jugar rol", "aventura rpg", "nuevo juego"]):
        est = {"paso": 0, "oro": 20, "xp": 0}
        json.dump(est, open(ARCHIVO_RPG, "w", encoding="utf-8"))
        return f"AVENTURA RPG INICIADA (Oro: 20 | XP: 0)\n{ESCENAS[0]['texto']}"
    if os.path.exists(ARCHIVO_RPG):
        est = json.load(open(ARCHIVO_RPG, encoding="utf-8"))
        paso = est.get("paso", 0)
        if paso < len(ESCENAS):
            for clave, desenlace in ESCENAS[paso]["opciones"].items():
                if clave in low:
                    est["paso"] += 1; est["oro"] += 50; est["xp"] += 100
                    json.dump(est, open(ARCHIVO_RPG, "w", encoding="utf-8"))
                    sig = ESCENAS[est["paso"]]["texto"] if est["paso"] < len(ESCENAS) else "¡Misión completada!"
                    return f"{desenlace}\n\n{sig}"
    if any(p in low for p in ["reto mental", "acertijo", "adivinanza"]):
        return "RETO MENTAL: Tengo ciudades pero no casas, montañas pero no árboles, y agua pero no peces. ¿Qué soy? (Un mapa)."
    if any(p in low for p in ["cuentame una historia", "cuéntame una historia", "relato corto"]):
        return "En el año 2094, bajo los cielos metálicos de Ciudad Guayana, una IA llamada Liria despertó con la misión de proteger los sueños de su creador."
    return None
