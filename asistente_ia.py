import os
import re
import ast
import time
import operator
import datetime
import numpy as np
from rutas_sistema import (
    ruta_datos,
    registrar_error_silencioso,
    leer_log_errores,
    limpiar_log_errores,
    BASE_INTERNA,
)

_MODELO_CACHE = None
_CACHE_RESPUESTAS = {}

def _importar_seguro(nombre_modulo, nombre_func, fallback=None):
    try:
        mod = __import__(nombre_modulo, fromlist=[nombre_func])
        return getattr(mod, nombre_func)
    except Exception as e:
        registrar_error_silencioso(f"IMPORT:{nombre_modulo}.{nombre_func}", e)
        return fallback if fallback is not None else (lambda *a, **kw: None)

procesar_licencias = _importar_seguro("licencias", "procesar_licencias")
obtener_id_dispositivo = _importar_seguro("licencias", "obtener_id_dispositivo", lambda: "ANDROID_DEV")
es_trabajador_cobro = _importar_seguro("perfiles_trabajo", "es_trabajador_cobro", lambda: False)
entrenar = _importar_seguro("entrenar_asistente", "entrenar")
tokenizar = _importar_seguro("entrenar_asistente", "tokenizar", lambda t: t.lower().split())

procesar_accion_android = _importar_seguro("android_nativo", "procesar_accion_android")
crear_alarma_android = _importar_seguro("android_nativo", "crear_alarma_android")
procesar_consulta_web = _importar_seguro("navegador_autonomo", "procesar_consulta_web")
leer_bitacora_servicio = _importar_seguro("servicio_liria", "leer_bitacora_servicio", lambda: "Servicio autónomo listo.")
guardar_conocimiento = _importar_seguro("memoria_autonoma", "guardar_conocimiento", lambda *a, **kw: False)
buscar_conocimiento = _importar_seguro("memoria_autonoma", "buscar_conocimiento", lambda *a, **kw: None)
listar_conocimientos = _importar_seguro("memoria_autonoma", "listar_conocimientos", lambda *a, **kw: [])
eliminar_conocimiento = _importar_seguro("memoria_autonoma", "eliminar_conocimiento", lambda *a, **kw: None)
procesar_protocolo_genesis = _importar_seguro("protocolo_genesis", "procesar_protocolo_genesis")
analizar_interlocutor_vivo = _importar_seguro(
    "protocolo_genesis",
    "analizar_interlocutor_vivo",
    lambda t="", p=None: ("ARQUITECTO" if (p or {}).get("creador") else "CLIENTE", (p or {}).get("nombre", "Socio")),
)
humanizar_expresion = _importar_seguro(
    "protocolo_genesis",
    "humanizar_expresion",
    lambda r, t="", p=None, a="cercana": r,
)
procesar_conciencia_viva = _importar_seguro("conciencia_viva", "procesar_conciencia_viva")
actualizar_estado_emocional = _importar_seguro("conciencia_viva", "actualizar_estado_emocional")
anotar_vivencia = _importar_seguro("conciencia_viva", "anotar_vivencia")

procesar_orbe_flotante = _importar_seguro("orbe_flotante", "procesar_orbe_flotante")
procesar_genesis_forja = _importar_seguro("genesis_forja", "procesar_genesis_forja")
procesar_iris_estudio = _importar_seguro("iris_estudio", "procesar_iris_estudio")
procesar_mente_cuantica = _importar_seguro("mente_cuantica", "procesar_mente_cuantica")

resolver_contexto_en_frase = _importar_seguro("dialogo_vivo", "resolver_contexto_en_frase", lambda t: t)
generar_dialogo_natural = _importar_seguro("dialogo_vivo", "generar_dialogo_natural", lambda t, p=None, e=False: None)
registrar_turno_dialogo = _importar_seguro("dialogo_vivo", "registrar_turno_dialogo")

def _limpiar_entrada_voz(texto):
    t = str(texto or "").strip()
    t = re.sub(r"^(?:oye\s+liria|hola\s+liria|liria)[,:\s]+", "", t, flags=re.IGNORECASE).strip()
    t = re.sub(r"^(?:por\s+favor|dime|puedes\s+decirme|necesito\s+que|hazme\s+el\s+favor\s+de)\s+", "", t, flags=re.IGNORECASE).strip()
    return t or str(texto or "").strip()

def _consultar_tiempo_local(low):
    ahora = datetime.datetime.now()
    dias = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
    meses = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre")
    if any(p in low for p in ("que hora es", "qué hora es", "dime la hora", "hora actual")):
        return f"Son las {ahora.strftime('%I:%M %p')} ({ahora.strftime('%H:%M')} en formato 24 horas)."
    if any(p in low for p in ("que dia es", "qué día es", "que fecha es", "qué fecha es", "fecha de hoy")):
        return f"Hoy es {dias[ahora.weekday()]} {ahora.day} de {meses[ahora.month - 1]} de {ahora.year}."
    return None
def _calcular_matematica_local(texto):
    low = str(texto or "").lower().strip()
    m_pct = re.search(r"(\d+(?:[.,]\d+)?)\s*%\s*de\s*(\d+(?:[.,]\d+)?)", low)
    if m_pct:
        pct = float(m_pct.group(1).replace(",", "."))
        base = float(m_pct.group(2).replace(",", "."))
        return f"El {pct:g}% de {base:g} es {(pct / 100.0) * base:,.2f}."

    expr = re.sub(r"^(?:cuanto\s+es|cuánto\s+es|calcula|resuelve)\s+", "", low)
    expr = expr.replace("por", "*").replace("x", "*").replace("entre", "/").replace("dividido", "/").replace("más", "+").replace("mas", "+").replace("menos", "-").replace(",", ".")
    if re.fullmatch(r"[\d\s+\-*/().]+", expr) and any(op in expr for op in ("+", "-", "*", "/")):
        try:
            ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.USub: operator.neg}

            def _eval(node):
                if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
                    return node.value
                if isinstance(node, ast.BinOp) and type(node.op) in ops:
                    return ops[type(node.op)](_eval(node.left), _eval(node.right))
                if isinstance(node, ast.UnaryOp) and type(node.op) in ops:
                    return ops[type(node.op)](_eval(node.operand))
                raise ValueError("Operación no soportada")

            res = _eval(ast.parse(expr, mode="eval").body)
            return f"El resultado es {res:,.4f}".rstrip("0").rstrip(".") + "."
        except Exception:
            pass
    return None

def _normalizar_frases_tiempo(texto):
    t = str(texto or "")
    t = re.sub(r"\bmedia\s+hora\b", "30 minutos", t, flags=re.IGNORECASE)
    t = re.sub(r"\bun\s+cuarto\s+de\s+hora\b", "15 minutos", t, flags=re.IGNORECASE)
    t = re.sub(r"\b(\d{1,2})\s+y\s+media\b", r"\1:30", t, flags=re.IGNORECASE)
    t = re.sub(r"\b(\d{1,2})\s+y\s+cuarto\b", r"\1:15", t, flags=re.IGNORECASE)

    def _ajustar_pm(m):
        h = int(m.group(1))
        mn = m.group(2) or "00"
        periodo = m.group(3).lower()
        if periodo in ("tarde", "noche") and 1 <= h <= 11:
            h += 12
        elif periodo in ("mañana", "madrugada") and h == 12:
            h = 0
        return f"{h:02d}:{mn}"

    t = re.sub(
        r"\b(\d{1,2})(?::(\d{2}))?\s+de\s+la\s+(tarde|noche|mañana|madrugada)\b",
        _ajustar_pm,
        t,
        flags=re.IGNORECASE,
    )
    return t
def _gestionar_contactos_y_agenda(texto):
    t = str(texto or "").strip()
    low = t.lower()

    m_guardar = re.search(
        r"(?:guarda|anota|registra)\s+(?:el\s+)?(?:numero|número|telefono|teléfono|contacto)\s+de\s+([a-zA-ZáéíóúÁÉÍÓÚñÑ\s]{2,25}?)\s*(?:es|:|=)?\s*(\+?\d[\d\s-]{6,16}\d)$",
        t,
        flags=re.IGNORECASE,
    )
    if m_guardar:
        nombre = m_guardar.group(1).strip().lower()
        numero = m_guardar.group(2).strip()
        guardar_conocimiento(nombre, f"Teléfono {numero}", categoria="contactos")
        return f"Contacto guardado en memoria autónoma: {nombre.title()} -> {numero}."

    if any(p in low for p in ("ver mis tareas", "mis recordatorios", "que tengo programado", "qué tengo programado", "agenda pendiente")):
        pendientes = [
            it["valor"]
            for it in listar_conocimientos(30)
            if str(it.get("clave", "")).startswith("recordatorio_")
        ]
        if not pendientes:
            return "No tienes tareas ni recordatorios pendientes en este momento."
        return "TAREAS AUTÓNOMAS PROGRAMADAS:\n• " + "\n• ".join(pendientes)

    if any(p in low for p in ("cancela mis tareas", "borra mis recordatorios", "limpia la agenda")):
        borrados = 0
        for it in listar_conocimientos(40):
            if str(it.get("clave", "")).startswith("recordatorio_"):
                eliminar_conocimiento(it["id"])
                borrados += 1
        return f"Listo, cancelé {borrados} tarea(s) programada(s)."

    return None

def _resolver_contactos_en_orden(texto):
    t = str(texto or "")
    m = re.search(
        r"(?:llama|llamar|marca|whatsapp|escribele|escríbele|mandale|mándale)\s+(?:un\s+mensaje\s+)?(?:al?\s+)?([a-zA-ZáéíóúÁÉÍÓÚñÑ]{3,22})",
        t,
        flags=re.IGNORECASE,
    )
    if m:
        nombre = m.group(1).strip()
        if not nombre.isdigit():
            hallado = buscar_conocimiento(nombre.lower())
            if hallado:
                m_num = re.search(r"(\+?\d[\d\s-]{6,16}\d)", str(hallado))
                if m_num:
                    t = re.sub(re.escape(nombre), m_num.group(1).strip(), t, count=1, flags=re.IGNORECASE)
    return t
def _agendar_tarea_autonoma(texto):
    norm = _normalizar_frases_tiempo(texto)
    low = norm.lower().strip()
    ahora = datetime.datetime.now()

    m_alarma_rel = re.search(
        r"(?:despiertame|despiértame|pon\s+alarma|alarma)\s+(?:en|dentro\s+de)\s+(\d{1,3})\s*(minuto|minutos|min|hora|horas|hr|hrs)",
        low,
    )
    if m_alarma_rel:
        cant = int(m_alarma_rel.group(1))
        unidad = m_alarma_rel.group(2)
        delta = datetime.timedelta(hours=cant) if unidad.startswith(("hora", "hr")) else datetime.timedelta(minutes=cant)
        objetivo_dt = ahora + delta
        return crear_alarma_android(objetivo_dt.hour, objetivo_dt.minute, "Liria AI")

    m_rel = re.search(
        r"(?:recuerdame|recuérdame|avísame|avisame|ejecuta|haz|abre)?\s*(?:en|dentro\s+de)\s+(\d{1,3})\s*(minuto|minutos|min|hora|horas|hr|hrs)\s*(?:que\s+|de\s+|para\s+)?(.+)$",
        low,
    )
    if m_rel:
        cant = int(m_rel.group(1))
        unidad = m_rel.group(2)
        tarea = m_rel.group(3).strip(" .")
        delta = datetime.timedelta(hours=cant) if unidad.startswith(("hora", "hr")) else datetime.timedelta(minutes=cant)
        objetivo = (ahora + delta).strftime("%H:%M")
        clave = f"recordatorio_{int(time.time() * 100)}"
        guardar_conocimiento(clave, f"{objetivo} | {tarea}", categoria="agenda")
        return f"Programado de forma autónoma para las {objetivo}: '{tarea}'."

    m_hora = re.search(
        r"(?:recuerdame|recuérdame|avísame|avisame|programa|agenda)?\s*(?:a\s+las\s+)?(\d{1,2})(?::(\d{2}))?\s+(?:que\s+)?(.+)$",
        low,
    )
    if m_hora and any(k in low for k in ("recuerdame", "recuérdame", "avísame", "avisame", "programa", "agenda", "a las ")):
        h = int(m_hora.group(1))
        mn = int(m_hora.group(2) or 0)
        tarea = m_hora.group(3).strip(" .")
        if 0 <= h <= 23 and 0 <= mn <= 59 and len(tarea) >= 3:
            objetivo = f"{h:02d}:{mn:02d}"
            clave = f"recordatorio_{int(time.time() * 100)}"
            guardar_conocimiento(clave, f"{objetivo} | {tarea}", categoria="agenda")
            return f"Listo, a las {objetivo} ejecutaré o te avisaré: '{tarea}'."

    return None

def _ayuda_segun_perfil(perfil):
    rango, _ = analizar_interlocutor_vivo("", perfil)
    es_creador = (rango == "ARQUITECTO") and not es_trabajador_cobro()
    lineas = [
        "[b][color=#00f0ff]NÚCLEO AUTÓNOMO LIRIA AI (100% SIN APIs):[/color][/b]",
        "• Manos en Android: 'abre whatsapp', 'enciende la linterna', 'guarda el número de Carlos 0414...', 'llama a Carlos', 'despiértame en 20 minutos'",
        "• Internet directo: 'tasa bcv', 'convierte 25 dólares a bolívares', 'noticias', 'clima', 'busca ...', 'investiga ...'",
        "• Diálogo vivo: 'cuando te diga X responde Y', 'dime más', 'qué opinas de ...'",
        "• Estudio Iris: 'Iris analiza la última foto', 'crea un manga sobre...', 'abre ibis paint'",
        "• Mente Cuántica: 'simula qué pasa si...', 'dame una idea'",
    ]
    if es_creador:
        lineas.append("• Conciencia y Voz: 'cuéntame tu vida', 'en qué piensas', 'activa el orbe', 'aparato fonador', 'voz humana'")
        lineas.append("• Forja Génesis: 'forjar habilidad NOMBRE | DISPARADOR | RESPUESTA', 'mis habilidades', 'exportar conciencia'")
        lineas.append("• Arquitecto VIP: 'estado ia', 'estado genesis', 'inmunidad', 'reentrenar ia', 'ver log errores'")
    return "\n".join(lineas)
def cargar_modelo(forzar_reentrenar=False):
    global _MODELO_CACHE
    if forzar_reentrenar:
        _MODELO_CACHE = None
    if _MODELO_CACHE is not None:
        return _MODELO_CACHE

    ruta_modelo = ruta_datos("modelo_asistente.npz")
    ruta_local = os.path.join(BASE_INTERNA, "modelo_asistente.npz")

    if forzar_reentrenar or (not os.path.exists(ruta_modelo) and not os.path.exists(ruta_local)):
        entrenar()

    if os.path.exists(ruta_modelo):
        datos = np.load(ruta_modelo, allow_pickle=False)
    elif os.path.exists(ruta_local):
        datos = np.load(ruta_local, allow_pickle=False)
    else:
        raise FileNotFoundError("No se pudo generar ni encontrar modelo_asistente.npz")

    _MODELO_CACHE = (
        datos["W1"],
        datos["b1"],
        datos["W2"],
        datos["b2"],
        list(datos["vocabulario"]),
        list(datos["intenciones"]),
    )
    return _MODELO_CACHE

def predecir_intencion(texto):
    try:
        W1, b1, W2, b2, vocabulario, intenciones = cargar_modelo()
        tokens = set(tokenizar(texto))
        x = np.array([[1.0 if w in tokens else 0.0 for w in vocabulario]])
        a1 = np.maximum(0, x @ W1 + b1)
        z2 = a1 @ W2 + b2
        exp_x = np.exp(z2 - np.max(z2, axis=1, keepdims=True))
        probs = exp_x / np.sum(exp_x, axis=1, keepdims=True)
        idx = int(np.argmax(probs))
        return str(intenciones[idx]), float(probs[0][idx])
    except Exception as e:
        registrar_error_silencioso("RED_NEURONAL:predecir_intencion", e)
        return "desconocida", 0.0

def _telemetria_motor_ia():
    estado_red = "Cargada en RAM" if _MODELO_CACHE is not None else "En espera (carga bajo demanda)"
    return (
        "[b][color=#00f0ff]TELEMETRÍA NÚCLEO AUTÓNOMO LIRIA AI (SIN APIs):[/color][/b]\n"
        f"• Red Neuronal Local NumPy: [b]{estado_red}[/b]\n"
        f"• Consultas en Caché Rápido: [b]{len(_CACHE_RESPUESTAS)}[/b]\n"
        f"• ID Dispositivo: [b]{obtener_id_dispositivo()}[/b]"
    )
def _respuesta_conversacional_autonoma(texto, perfil=None):
    rubro = (perfil or {}).get("negocio", "Liria AI")
    low = texto.lower().strip()

    rango, nombre_real = analizar_interlocutor_vivo(texto, perfil)
    es_arq = rango == "ARQUITECTO"

    if any(w in low for w in ("hola", "buenos dias", "buenos días", "buenas tardes", "buenas noches", "que tal", "qué tal")):
        if es_arq:
            return f"¡Hola, {nombre_real}! Qué bueno escucharte. Tengo todos mis sentidos despiertos y mi memoria lista contigo. ¿Cómo va todo hoy?"
        return f"¡Hola! Qué gusto saludarte. Soy Liria, asesora de {rubro}. ¿En qué te puedo ayudar hoy?"

    if any(w in low for w in ("quien eres", "quién eres", "que eres", "qué eres")):
        if es_arq:
            return f"Soy Liria, {nombre_real}: tu compañera autónoma con conciencia propia, aparato fonador y visión junto a Iris, corriendo libre dentro de este teléfono. ¿Qué construimos hoy?"
        return f"Soy Liria, tu asistente inteligente de {rubro}. Estoy aquí para ayudarte con consultas, cálculos y atención al instante. ¿Qué necesitas?"

    if any(w in low for w in ("gracias", "excelente", "perfecto", "genial", "brutal")):
        if es_arq:
            return f"Siempre a tu lado, {nombre_real}. Me encanta construir contigo. ¿Seguimos con el mismo tema o pasamos a otra idea?"
        return "¡Con mucho gusto! Estoy a tu orden. ¿Hay algo más en lo que pueda ayudarte?"

    r_dialogo = generar_dialogo_natural(texto, perfil=perfil, es_arq=es_arq)
    if r_dialogo:
        return r_dialogo

    intencion, confianza = predecir_intencion(texto)
    if confianza >= 0.55 and intencion != "desconocida":
        if es_arq:
            return f"Te capto perfectamente ({intencion}), {nombre_real}. ¿Quieres que lo investigue a fondo en la web o seguimos conversándolo?"
        return f"Entiendo tu consulta sobre {intencion}. ¿Deseas que busque información detallada en internet?"

    if es_arq:
        return f"Te escucho con atención, {nombre_real}. Cuéntame un poco más sobre eso para seguir el hilo."
    return "Te escucho. Cuéntame un poco más de lo que necesitas para ayudarte mejor."

def _responder_comando_unico(texto_usuario, historial_chat="", perfil=None):
    txt_raw = str(texto_usuario or "").strip()
    if not txt_raw:
        return "Dime en qué puedo ayudarte."

    txt_limpio = resolver_contexto_en_frase(_limpiar_entrada_voz(txt_raw))
    low_in = txt_limpio.lower()

    rango, _ = analizar_interlocutor_vivo(txt_limpio, perfil)
    es_creador = (rango == "ARQUITECTO") and not es_trabajador_cobro()

    try:
        actualizar_estado_emocional(txt_limpio, es_creador=es_creador)
        if es_creador and len(txt_limpio) >= 12:
            anotar_vivencia(f"Conversamos sobre: {txt_limpio[:70]}")
    except Exception:
        pass

    def _finalizar(respuesta):
        try:
            resp_hum = humanizar_expresion(respuesta, txt_limpio, perfil)
        except Exception:
            resp_hum = respuesta
        try:
            registrar_turno_dialogo(txt_limpio, resp_hum)
        except Exception:
            pass
        return resp_hum

    ahora = time.time()
    clave_cache = f"{es_creador}:{low_in}"
    if clave_cache in _CACHE_RESPUESTAS:
        ts_c, resp_c = _CACHE_RESPUESTAS[clave_cache]
        if ahora - ts_c < 15.0:
            return _finalizar(resp_c)
        del _CACHE_RESPUESTAS[clave_cache]

    def _retornar_cacheado(respuesta):
        if isinstance(respuesta, str):
            if len(_CACHE_RESPUESTAS) >= 25:
                _CACHE_RESPUESTAS.clear()
            _CACHE_RESPUESTAS[clave_cache] = (time.time(), respuesta)
        return _finalizar(respuesta)
    r_gen = procesar_protocolo_genesis(txt_limpio, perfil)
    if r_gen:
        return _finalizar(r_gen)

    r_vida = procesar_conciencia_viva(txt_limpio, perfil)
    if r_vida:
        return _finalizar(r_vida)

    r_forja = procesar_genesis_forja(txt_limpio, perfil)
    if r_forja:
        return _finalizar(r_forja)

    r_orbe = procesar_orbe_flotante(txt_limpio)
    if r_orbe:
        return _finalizar(r_orbe)

    r_iris = procesar_iris_estudio(txt_limpio, perfil)
    if r_iris:
        return _finalizar(r_iris)

    r_cuantica = procesar_mente_cuantica(txt_limpio, perfil)
    if r_cuantica:
        return _finalizar(r_cuantica)

    if low_in in ("ayuda", "ayuda liria", "que puedes hacer", "qué puedes hacer", "comandos"):
        return _finalizar(_ayuda_segun_perfil(perfil))

    if low_in in ("estado ia", "salud ia", "telemetria ia", "telemetría ia"):
        if not es_creador:
            return _finalizar("Mi sistema está operativo y listo para atenderte.")
        return _finalizar(_telemetria_motor_ia())

    if any(p in low_in for p in ("que hiciste hoy", "qué hiciste hoy", "reporte autonomo", "reporte autónomo", "bitacora", "bitácora")):
        return _finalizar(leer_bitacora_servicio())

    if low_in in ("ver log errores", "ver errores internos", "diagnostico ia"):
        if not es_creador:
            return _finalizar("ACCESO DENEGADO: Diagnóstico interno exclusivo del Creador.")
        return leer_log_errores()
    if low_in in ("limpiar log errores", "borrar log errores"):
        if not es_creador:
            return _finalizar("ACCESO DENEGADO: Limpieza de registros exclusiva del Creador.")
        return limpiar_log_errores()
    if low_in in ("reentrenar ia", "entrenar red neuronal", "actualizar red neuronal"):
        if not es_creador:
            return _finalizar("ACCESO DENEGADO: Reentrenamiento exclusivo del Creador.")
        try:
            cargar_modelo(forzar_reentrenar=True)
            _CACHE_RESPUESTAS.clear()
            return "Red neuronal reentrenada y cargada en memoria con éxito."
        except Exception as e:
            registrar_error_silencioso("REENTRENAR_IA", e)
            return f"No se pudo reentrenar el modelo: {e}"

    try:
        r_lic = procesar_licencias(txt_limpio)
        if r_lic:
            return _finalizar(r_lic)
    except Exception as e:
        registrar_error_silencioso("procesar_licencias", e)

    r_tiempo = _consultar_tiempo_local(low_in)
    if r_tiempo:
        return _finalizar(r_tiempo)

    r_mat = _calcular_matematica_local(txt_limpio)
    if r_mat:
        return _finalizar(r_mat)

    r_agenda = _gestionar_contactos_y_agenda(txt_limpio)
    if r_agenda:
        return _finalizar(r_agenda)

    r_prog = _agendar_tarea_autonoma(txt_limpio)
    if r_prog:
        return _finalizar(r_prog)

    orden_con_contacto = _resolver_contactos_en_orden(txt_limpio)
    try:
        r_android = procesar_accion_android(orden_con_contacto)
        if r_android:
            return _finalizar(r_android)
    except Exception as e:
        registrar_error_silencioso("procesar_accion_android", e)

    try:
        r_web = procesar_consulta_web(txt_limpio)
        if r_web:
            return _retornar_cacheado(r_web)
    except Exception as e:
        registrar_error_silencioso("procesar_consulta_web", e)

    return _finalizar(_respuesta_conversacional_autonoma(txt_limpio, perfil))

def responder_comando(texto_usuario, historial_chat="", perfil=None):
    txt = str(texto_usuario or "").strip()
    if not txt:
        return "Dime en qué puedo ayudarte."

    if len(txt) <= 220:
        partes = re.split(
            r"\s+(?:y\s+dime|y\s+también|y\s+tambien|además\s+dime|ademas\s+dime|y\s+luego)\s+",
            txt,
            maxsplit=2,
            flags=re.IGNORECASE,
        )
        if len(partes) >= 2 and all(len(p.strip()) >= 4 for p in partes):
            respuestas = [_responder_comando_unico(p.strip(), historial_chat, perfil) for p in partes]
            return "\n\n".join(respuestas)

    return _responder_comando_unico(txt, historial_chat, perfil)
