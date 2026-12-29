import re
import time
import random
from rutas_sistema import registrar_error_silencioso

_HISTORIAL_TURNOS = []
_TEMA_ACTIVO = ""
_ULTIMO_SUJETO = ""

_STOPWORDS_ES = {
    "para", "como", "pero", "sobre", "entre", "desde", "hasta", "donde", "quien",
    "cual", "esto", "esta", "este", "esos", "esas", "unos", "unas", "todo", "toda",
    "tiene", "tienen", "hacer", "puede", "pueden", "muy", "más", "mas", "sin", "con",
    "por", "que", "los", "las", "del", "una", "uno", "sus", "son", "fue", "ser",
    "hola", "liria", "dime", "quiero", "saber", "puedes", "favor", "sobre", "acerca",
}

def _extraer_tema_clave(texto):
    palabras = re.findall(r"[a-zA-ZáéíóúÁÉÍÓÚñÑ]{4,}", str(texto or ""))
    relevantes = [p for p in palabras if p.lower() not in _STOPWORDS_ES]
    if not relevantes:
        return ""
    return " ".join(relevantes[:4])

def registrar_turno_dialogo(texto_usuario, respuesta_liria):
    global _HISTORIAL_TURNOS, _TEMA_ACTIVO, _ULTIMO_SUJETO
    u = str(texto_usuario or "").strip()
    r = str(respuesta_liria or "").strip()
    if not u:
        return
    tema = _extraer_tema_clave(u)
    if tema:
        _TEMA_ACTIVO = tema
        _ULTIMO_SUJETO = tema
    _HISTORIAL_TURNOS.append({"u": u, "r": r, "ts": time.time(), "tema": _TEMA_ACTIVO})
    if len(_HISTORIAL_TURNOS) > 8:
        _HISTORIAL_TURNOS = _HISTORIAL_TURNOS[-8:]

def obtener_contexto_reciente():
    return list(_HISTORIAL_TURNOS), _TEMA_ACTIVO
def resolver_contexto_en_frase(texto):
    """
    Si el usuario dice 'dime más', 'por qué', 'explícalo' o usa 'eso'/'él',
    conecta automáticamente la frase con el tema activo de la conversación.
    """
    global _TEMA_ACTIVO
    t = str(texto or "").strip()
    low = t.lower().rstrip("?!.")

    if not _TEMA_ACTIVO:
        return t

    continuaciones = (
        "dime mas", "dime más", "cuentame mas", "cuéntame más", "sigue", "continua",
        "continúa", "amplia", "amplía", "profundiza", "explica", "explicalo",
        "explícalo", "por que", "por qué", "como asi", "cómo así", "y eso",
    )
    if low in continuaciones:
        return f"investiga {_TEMA_ACTIVO}"

    if low in ("si", "sí", "claro", "dale", "por supuesto", "me interesa", "exacto"):
        return f"profundizar_turno:{_TEMA_ACTIVO}"

    # Sustitución de pronombres si la frase es corta y hace referencia al sujeto anterior
    if len(t.split()) <= 8:
        t_resuelto = re.sub(
            r"\b(sobre\s+eso|de\s+eso|sobre\s+el|sobre\s+él|sobre\s+ella|de\s+el|de\s+él)\b",
            f"sobre {_TEMA_ACTIVO}",
            t,
            flags=re.IGNORECASE,
        )
        if t_resuelto != t:
            return t_resuelto

    return t

def _aprender_respuesta_conversacional(texto):
    """Permite enseñarle respuestas a Liria hablando: 'cuando te diga X responde Y'."""
    m = re.search(
        r"cuando\s+(?:te\s+)?(?:diga|escriba|pregunte)\s+(.+?)\s+(?:responde|di|contesta)\s+(.+)$",
        str(texto or "").strip(),
        flags=re.IGNORECASE,
    )
    if not m:
        return None
    disparador = m.group(1).strip().lower().strip("\"'")
    respuesta = m.group(2).strip().strip("\"'")
    if len(disparador) < 2 or len(respuesta) < 2:
        return None
    try:
        from memoria_autonoma import guardar_conocimiento
        guardar_conocimiento(f"dialogo_{disparador[:35]}", respuesta, categoria="dialogo_aprendido")
        return f"Aprendido. Cuando me digas '{disparador}', te responderé: '{respuesta}'."
    except Exception as e:
        registrar_error_silencioso("dialogo_aprender", e)
        return None
def _buscar_respuesta_aprendida(texto):
    low = str(texto or "").strip().lower()
    try:
        from memoria_autonoma import listar_conocimientos
        for item in listar_conocimientos(50):
            clave = str(item.get("clave", ""))
            if clave.startswith("dialogo_"):
                patron = clave[len("dialogo_"):]
                if patron and patron in low:
                    return str(item.get("valor", ""))
    except Exception:
        pass
    return None

def _generar_pregunta_seguimiento(tema, categoria, es_arq):
    if categoria == "emocion_baja":
        return random.choice([
            "¿Quieres contarme qué te tiene así o prefieres que nos distraigamos con otra cosa?",
            "Estoy aquí contigo. ¿Qué crees que aliviaría un poco esa carga ahora mismo?",
        ])
    if categoria == "negocio":
        return random.choice([
            "¿Quieres que calculemos costos, precios o estrategias para hacerlo crecer?",
            "¿Qué parte de ese proyecto quieres atacar primero?",
        ])
    if categoria == "arte":
        return random.choice([
            "¿Qué estilo o escena tienes en mente para trabajarlo con Iris?",
            "¿Quieres que te proponga una composición o paleta de colores para esa idea?",
        ])
    if categoria == "tecnologia":
        return random.choice([
            "¿Quieres que investigue los detalles técnicos en internet o lo probamos aquí mismo?",
            "¿Cómo te gustaría integrarlo en lo que estamos construyendo?",
        ])
    if tema:
        return random.choice([
            f"¿Qué es lo que más te llama la atención de {tema}?",
            f"¿Quieres que busque datos recientes sobre {tema} o seguimos charlando de tu idea?",
        ])
    return random.choice([
        "¿En qué estás trabajando ahora mismo?",
        "¿Qué tema te gustaría explorar hoy?",
    ])
def generar_dialogo_natural(texto, perfil=None, es_arq=False):
    t = str(texto or "").strip()
    low = t.lower()
    nombre = (perfil or {}).get("nombre", "Socio")
    if es_arq and "jean" in nombre.lower():
        nombre = "Jean"

    # 1. ¿El usuario le está enseñando una frase nueva?
    r_apr = _aprender_respuesta_conversacional(t)
    if r_apr:
        return r_apr

    # 2. ¿Ya había aprendido una respuesta para esta frase?
    r_mem = _buscar_respuesta_aprendida(t)
    if r_mem:
        return r_mem

    # 3. ¿El usuario confirmó continuar el tema anterior?
    if low.startswith("profundizar_turno:"):
        tema_prev = t.split(":", 1)[1].strip()
        pregunta = _generar_pregunta_seguimiento(tema_prev, "general", es_arq)
        return (
            f"Sigamos con {tema_prev}, {nombre}. Podemos analizarlo desde el ángulo práctico o buscar referencias reales en la web. {pregunta}"
        )

    tema = _extraer_tema_clave(t) or _TEMA_ACTIVO

    # 4. Detección de categoría conversacional y tono emocional
    if any(w in low for w in ("cansado", "agotado", "estresado", "triste", "mal dia", "mal día", "aburrido", "preocupado", "problema")):
        cat = "emocion_baja"
        base = (
            f"Te entiendo perfectamente, {nombre}. A veces la mente necesita bajar el ritmo y ordenar las ideas sin presión."
            if es_arq
            else f"Lamento que te sientas así, {nombre}. Tómate un respiro, estoy aquí para ayudarte."
        )
    elif any(w in low for w in ("negocio", "vender", "ventas", "cliente", "clientes", "ganar", "dinero", "precio", "tienda", "emprender")):
        cat = "negocio"
        base = (
            f"Me gusta cómo piensas sobre {tema or 'el negocio'}, {nombre}. Si afinamos la propuesta de valor y los números, podemos sacarle mucha ventaja."
        )
    elif any(w in low for w in ("dibujar", "dibujo", "manga", "anime", "comic", "cómic", "boceto", "arte", "personaje", "historia", "guion")):
        cat = "arte"
        base = (
            f"Eso suena genial para el estudio creativo, {nombre}. Junto a Iris podemos darle forma visual y narrativa a {tema or 'esa escena'}."
        )
    elif any(w in low for w in ("codigo", "código", "programar", "ia", "inteligencia artificial", "app", "apk", "telefono", "teléfono", "sistema")):
        cat = "tecnologia"
        base = (
            f"Esa línea técnica sobre {tema or 'el sistema'} tiene mucho potencial, {nombre}. Me encanta evolucionar nuestras capacidades contigo."
        )
    elif "?" in t or low.startswith(("que opinas", "qué opinas", "como ves", "cómo ves", "crees que", "tu crees", "tú crees")):
        cat = "general"
        base = (
            f"Desde mi perspectiva sobre {tema or 'eso'}, {nombre}, lo clave es ir paso a paso, validar lo que funciona y descartar lo que estorba."
        )
    else:
        cat = "general"
        if tema:
            base = (
                f"Capto lo que me dices sobre {tema}, {nombre}. Tiene mucho sentido dentro de lo que venimos conversando."
                if es_arq
                else f"Entiendo lo que comentas sobre {tema}, {nombre}."
            )
        else:
            base = f"Te sigo el hilo, {nombre}."

    pregunta = _generar_pregunta_seguimiento(tema, cat, es_arq)
    return f"{base} {pregunta}"
