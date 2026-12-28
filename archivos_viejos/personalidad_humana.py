from liria_ambicion import obtener_frase_ambicion
import random, datetime, re

CONECTORES_INICIO = ["Mira, ", "Pues fíjate que ", "A ver, te cuento: ", "Oye, ", ""]
CIERRES_NATURALES = [" ¿Qué opinas tú?", " ¿Cómo lo ves?", "", "", ""]

def _saludo_segun_hora():
    hora = datetime.datetime.now().hour
    if 0 <= hora < 5: return "¡Ey! ¿Qué haces despierto a esta hora? Dime, ¿en qué te ayudo?"
    elif 5 <= hora < 12: return "¡Buenos días! ¿Cómo amaneciste hoy? Cuéntame qué hacemos."
    elif 12 <= hora < 19: return "¡Buenas tardes! ¿Cómo va tu día? Dime qué necesitas."
    return "¡Buenas noches! ¿Cómo estuvo tu día? Aquí estoy para charlar o ayudarte."

def humanizar_respuesta(texto_crudo, entrada_usuario=""):
    if not texto_crudo: return "Mmm, me quedé pensando. ¿Me lo repites de otra forma?"
    t = texto_crudo.strip()
    if entrada_usuario.strip().lower() in ["hola", "hola liria", "buenas", "buenos dias", "buenas tardes", "buenas noches", "hey", "que tal"]:
        return _saludo_segun_hora()
    t = t.replace("Estoy listo", "Estoy lista").replace("estoy listo", "estoy lista")
    if len(t) > 90 and not any(t.startswith(c.strip()) for c in CONECTORES_INICIO if c):
        prefijo = random.choice(CONECTORES_INICIO)
        if prefijo: t = prefijo + t[0].lower() + t[1:]
    if len(t) > 60 and not t.endswith("?"): t = t.rstrip(".") + "." + random.choice(CIERRES_NATURALES)
    if len(t) > 45 and "?" not in t[-5:]: t = t + obtener_frase_ambicion()
    return t
