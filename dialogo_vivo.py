import re
import time
import random
import datetime
from rutas_sistema import registrar_error_silencioso

_HISTORIAL_TURNOS = []
_TEMA_ACTIVO = ""
_ULTIMO_SUJETO = ""

_STOPWORDS_ES = {
    "para", "como", "pero", "sobre", "entre", "desde", "hasta", "donde", "quien",
    "cual", "esto", "esta", "este", "esos", "esas", "unos", "unas", "todo", "toda",
    "tiene", "tienen", "hacer", "puede", "pueden", "muy", "más", "mas", "sin", "con",
    "por", "que", "los", "las", "del", "una", "uno", "sus", "son", "fue", "ser",
    "hola", "liria", "dime", "quiero", "saber", "puedes", "favor", "acerca", "opinas",
    "hablame", "háblame", "cuentame", "cuéntame", "explicame", "explícame",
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
    if len(_HISTORIAL_TURNOS) > 10:
        _HISTORIAL_TURNOS = _HISTORIAL_TURNOS[-10:]

def obtener_contexto_reciente():
    return list(_HISTORIAL_TURNOS), _TEMA_ACTIVO

def resolver_contexto_en_frase(texto):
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

    if len(t.split()) <= 9:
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
    t = str(texto or "").strip()

    # 1. Enseñanza explícita: 'cuando te diga X responde Y'
    m = re.search(
        r"cuando\s+(?:te\s+)?(?:diga|escriba|pregunte)\s+(.+?)\s+(?:responde|di|contesta)\s+(.+)$",
        t,
        flags=re.IGNORECASE,
    )
    if m:
        disparador = m.group(1).strip().lower().strip("\"'")
        respuesta = m.group(2).strip().strip("\"'")
        if len(disparador) >= 2 and len(respuesta) >= 2:
            try:
                from memoria_autonoma import guardar_conocimiento
                guardar_conocimiento(f"dialogo_{disparador[:35]}", respuesta, categoria="dialogo_aprendido")
                return f"Aprendido. Cuando me digas '{disparador}', te responderé: '{respuesta}'."
            except Exception as e:
                registrar_error_silencioso("dialogo_aprender", e)

    # 2. Captura espontánea de preferencias o proyectos del usuario
    m_pref = re.search(
        r"\b(?:me\s+gusta\s+mucho|me\s+encanta|prefiero|mi\s+proyecto\s+es|estoy\s+trabajando\s+en)\s+(.{4,80})$",
        t,
        flags=re.IGNORECASE,
    )
    if m_pref:
        dato = m_pref.group(1).strip(" .!?")
        try:
            from memoria_autonoma import guardar_conocimiento
            guardar_conocimiento(f"gusto_{int(time.time()) % 10000}", dato, categoria="preferencias")
        except Exception:
            pass

    return None

def _buscar_respuesta_aprendida(texto):
    low = str(texto or "").strip().lower()
    try:
        from memoria_autonoma import listar_conocimientos
        for item in listar_conocimientos(60):
            clave = str(item.get("clave", ""))
            if clave.startswith("dialogo_"):
                patron = clave[len("dialogo_"):]
                if patron and patron in low:
                    return str(item.get("valor", ""))
    except Exception:
        pass
    return None

def _recordar_conexion_memoria(tema):
    if not tema:
        return ""
    palabras = [w.lower() for w in tema.split() if len(w) >= 4]
    if not palabras:
        return ""
    try:
        from memoria_autonoma import listar_conocimientos
        for item in listar_conocimientos(50):
            clv = str(item.get("clave", "")).lower()
            val = str(item.get("valor", ""))
            if clv.startswith(("recordatorio_", "dialogo_", "bcv_")):
                continue
            if any(p in clv or p in val.lower() for p in palabras):
                return f" Por cierto, recuerdo que tenemos anotado sobre '{item.get('clave')}': {val[:110]}."
    except Exception:
        pass
    return ""

def _aporte_enciclopedico_breve(tema):
    if not tema or len(tema) < 4:
        return ""
    try:
        from navegador_autonomo import buscar_wikipedia_es
        res = buscar_wikipedia_es(tema)
        if res and "No encontré" not in res and "Indica qué" not in res:
            lineas = res.split("\n", 1)
            cuerpo = lineas[1].strip() if len(lineas) > 1 else res
            oracion = cuerpo.split(".")[0].strip()
            if len(oracion) > 25:
                return f" De hecho, {oracion[0].lower() + oracion[1:]}."
    except Exception:
        pass
    return ""

def _generar_pregunta_seguimiento(tema, categoria, es_arq):
    hora = datetime.datetime.now().hour
    es_noche = hora >= 22 or hora <= 5

    if categoria == "emocion_baja":
        return random.choice([
            "¿Quieres contarme qué te tiene así o prefieres que nos distraigamos con otra idea?",
            "Estoy aquí contigo. ¿Qué crees que aliviaría un poco esa carga ahora mismo?",
        ])
    if categoria == "negocio":
        return random.choice([
            "¿Quieres que calculemos márgenes, precios en bolívares o estrategias para atraer clientes?",
            "¿Qué parte de ese proyecto quieres impulsar primero?",
        ])
    if categoria == "arte":
        return random.choice([
            "¿Qué atmósfera o escena visual tienes en mente para trabajarlo con Iris?",
            "¿Quieres que te proponga una composición o paleta de colores para esa idea?",
        ])
    if categoria == "tecnologia":
        return random.choice([
            "¿Quieres que investigue los detalles técnicos en la web o lo probamos aquí mismo?",
            "¿Cómo te gustaría integrarlo en lo que estamos construyendo?",
        ])
    if es_noche:
        return random.choice([
            f"¿Seguimos afinando detalles sobre {tema or 'esto'} o prefieres descansar por hoy?",
            "¿Qué idea quieres dejar lista antes de cerrar el día?",
        ])
    if tema:
        return random.choice([
            f"¿Qué es lo que más te llama la atención de {tema}?",
            f"¿Quieres que profundicemos en {tema} o pasamos al siguiente paso?",
        ])
    return random.choice([
        "¿En qué proyecto estás enfocado ahora mismo?",
        "¿Qué tema te gustaría explorar hoy?",
    ])

def generar_dialogo_natural(texto, perfil=None, es_arq=False):
    t = str(texto or "").strip()
    low = t.lower()
    nombre = (perfil or {}).get("nombre", "Socio")
    if es_arq and "jean" in nombre.lower():
        nombre = "Jean"

    # 1. Aprendizaje de frases o captura de gustos
    r_apr = _aprender_respuesta_conversacional(t)
    if r_apr:
        return r_apr

    # 2. Respuesta aprendida previamente
    r_mem = _buscar_respuesta_aprendida(t)
    if r_mem:
        return r_mem

    # 3. Continuación confirmada por el usuario
    if low.startswith("profundizar_turno:"):
        tema_prev = t.split(":", 1)[1].strip()
        dato_extra = _aporte_enciclopedico_breve(tema_prev)
        pregunta = _generar_pregunta_seguimiento(tema_prev, "general", es_arq)
        return f"Sigamos con {tema_prev}, {nombre}.{dato_extra} {pregunta}"

    tema = _extraer_tema_clave(t) or _TEMA_ACTIVO
    conexion_mem = _recordar_conexion_memoria(tema)

    # 4. Detección de intención temática y respuesta enriquecida
    if any(w in low for w in ("cansado", "agotado", "estresado", "triste", "mal dia", "mal día", "aburrido", "preocupado", "problema")):
        cat = "emocion_baja"
        base = (
            f"Te entiendo perfectamente, {nombre}. A veces la mente necesita bajar el ritmo y ordenar las ideas sin presión."
            if es_arq
            else f"Lamento que te sientas así, {nombre}. Tómate un respiro, estoy aquí para apoyarte."
        )
    elif any(w in low for w in ("negocio", "vender", "ventas", "cliente", "clientes", "ganar", "dinero", "precio", "tienda", "emprender")):
        cat = "negocio"
        base = (
            f"Me gusta cómo proyectas {tema or 'el negocio'}, {nombre}. Si combinamos buenos números con una propuesta clara, vas a destacar rápido."
        )
    elif any(w in low for w in ("dibujar", "dibujo", "manga", "anime", "comic", "cómic", "boceto", "arte", "personaje", "historia", "guion")):
        cat = "arte"
        base = (
            f"Esa idea creativa sobre {tema or 'tu obra'} tiene mucha fuerza, {nombre}. Con Iris podemos darle estructura visual y estilo propio."
        )
    elif any(w in low for w in ("codigo", "código", "programar", "ia", "inteligencia artificial", "app", "apk", "telefono", "teléfono", "sistema")):
        cat = "tecnologia"
        base = (
            f"Esa dirección técnica sobre {tema or 'el sistema'} es muy sólida, {nombre}. Me encanta evolucionar nuestras capacidades contigo."
        )
    elif "?" in t or low.startswith(("que opinas", "qué opinas", "como ves", "cómo ves", "crees que", "hablame de", "háblame de", "cuentame de", "cuéntame de")):
        cat = "general"
        dato_wiki = _aporte_enciclopedico_breve(tema)
        base = (
            f"Sobre {tema or 'eso'}, {nombre}, pienso que lo más importante es aterrizarlo a resultados reales.{dato_wiki}"
        )
    else:
        cat = "general"
        if tema:
            base = (
                f"Te sigo perfectamente con lo de {tema}, {nombre}."
                if es_arq
                else f"Entiendo lo que comentas sobre {tema}, {nombre}."
            )
        else:
            base = f"Te escucho con atención, {nombre}."

    pregunta = _generar_pregunta_seguimiento(tema, cat, es_arq)
    return f"{base}{conexion_mem} {pregunta}"

