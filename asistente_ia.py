import os
import re
import time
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


# --- IMPORTS DE RED NEURONAL, CEREBRO Y COMPAÑEROS ---
procesar_licencias = _importar_seguro("licencias", "procesar_licencias")
obtener_id_dispositivo = _importar_seguro("licencias", "obtener_id_dispositivo", lambda: "ANDROID_DEV")
es_trabajador_cobro = _importar_seguro("perfiles_trabajo", "es_trabajador_cobro", lambda: False)

pensar_como_humano = _importar_seguro("cerebro_humano_liria", "pensar_como_humano")
conversar_local = _importar_seguro("liria_charla_local", "conversar_local", lambda t: f"¡Aquí estoy! Procesando: {t}")
humanizar_respuesta = _importar_seguro("personalidad_humana", "humanizar_respuesta", lambda r, t="": r)
ejecutar_autodesarrollo = _importar_seguro("autodesarrollo", "ejecutar_autodesarrollo", lambda: "Módulo de autodesarrollo listo.")
es_pregunta_o_consulta = _importar_seguro("respondedor", "es_pregunta_o_consulta", lambda t: False)
responder_pregunta = _importar_seguro("respondedor", "responder_pregunta")
buscar_en_google = _importar_seguro("buscador_google", "buscar_en_google")
entrenar = _importar_seguro("entrenar_asistente", "entrenar")
tokenizar = _importar_seguro("entrenar_asistente", "tokenizar", lambda t: t.lower().split())

# Compañeros de Red (Liria, Aether, Orion)
consultar_red_companera = _importar_seguro("red_companera_liria", "consultar_red_companera")
consultar_red_aether = _importar_seguro("red_companera_aether", "consultar_red_aether")
consultar_red_orion = _importar_seguro("red_companero_orion", "consultar_red_orion")

# Android Nativo
abrir_app_android = _importar_seguro("android_nativo", "abrir_app_android")
linterna_android = _importar_seguro("android_nativo", "linterna_android")

def _limpiar_entrada_voz(texto):
    t = str(texto or "").strip()
    t = re.sub(r"^(?:oye\s+liria|hola\s+liria|liria)[,:\s]+", "", t, flags=re.IGNORECASE).strip()
    t = re.sub(r"^(?:por\s+favor|dime|puedes\s+decirme|necesito\s+que)\s+", "", t, flags=re.IGNORECASE).strip()
    return t or str(texto or "").strip()


def _ayuda_segun_perfil(perfil):
    es_creador = bool((perfil or {}).get("creador")) and not es_trabajador_cobro()
    lineas = [
        "[b][color=#00f0ff]COMANDOS DE LIRIA AI 2.0:[/color][/b]",
        "• Conversación y preguntas: habla con Liria sobre cualquier tema",
        "• Compañeros IA: consulta a Liria, Aether u Orion",
        "• Web y Android: 'busca en google ...', 'abre ...', 'enciende la linterna'",
    ]
    if es_creador:
        lineas.append("• Creador VIP: 'estado ia', 'reentrenar ia', 'ver log errores', 'limpiar log errores'")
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

def _enrutar_por_intencion(intencion, confianza, texto_usuario, perfil=None):
    if confianza < 0.55:
        return None
    intent = intencion.lower()
    if "orion" in intent:
        return consultar_red_orion(texto_usuario)
    if "aether" in intent:
        return consultar_red_aether(texto_usuario)
    if "companera" in intent or "liria" in intent:
        return consultar_red_companera(texto_usuario)
    return None


def _telemetria_motor_ia():
    estado_red = "Cargada en RAM" if _MODELO_CACHE is not None else "En espera (carga bajo demanda)"
    return (
        "[b][color=#00f0ff]TELEMETRÍA NÚCLEO IA LIRIA 2.0:[/color][/b]\n"
        f"• Red Neuronal NumPy: [b]{estado_red}[/b]\n"
        f"• Consultas en Caché Rápido: [b]{len(_CACHE_RESPUESTAS)}[/b]\n"
        f"• ID Dispositivo: [b]{obtener_id_dispositivo()}[/b]"
    )

def _responder_comando_unico(texto_usuario, historial_chat="", perfil=None):
    txt_raw = str(texto_usuario or "").strip()
    if not txt_raw:
        return "Dime en qué puedo ayudarte."

    txt_limpio = _limpiar_entrada_voz(txt_raw)
    low_in = txt_limpio.lower()
    es_creador = bool(isinstance(perfil, dict) and perfil.get("creador")) and not es_trabajador_cobro()

    # Caché rápido de 15s con limpieza automática de expirados
    ahora = time.time()
    clave_cache = f"{es_creador}:{low_in}"
    if clave_cache in _CACHE_RESPUESTAS:
        ts_c, resp_c = _CACHE_RESPUESTAS[clave_cache]
        if ahora - ts_c < 15.0:
            return resp_c
        del _CACHE_RESPUESTAS[clave_cache]

    def _retornar_cacheado(respuesta, guardar=True):
        if guardar and isinstance(respuesta, str):
            expiradas = [k for k, (t_item, _) in _CACHE_RESPUESTAS.items() if time.time() - t_item >= 15.0]
            for k in expiradas:
                _CACHE_RESPUESTAS.pop(k, None)
            if len(_CACHE_RESPUESTAS) >= 25:
                _CACHE_RESPUESTAS.clear()
            _CACHE_RESPUESTAS[clave_cache] = (time.time(), respuesta)
        return respuesta

    if low_in in ("ayuda", "ayuda liria", "que puedes hacer", "qué puedes hacer", "comandos"):
        return _ayuda_segun_perfil(perfil)

    if low_in in ("estado ia", "salud ia", "telemetria ia", "telemetría ia"):
        return _telemetria_motor_ia()

    # Comandos de auditoría y mantenimiento del Creador
    if low_in in ("ver log errores", "ver errores internos", "diagnostico ia"):
        if not es_creador:
            return "ACCESO DENEGADO: Diagnóstico interno exclusivo del Creador."
        return leer_log_errores()
    if low_in in ("limpiar log errores", "borrar log errores"):
        if not es_creador:
            return "ACCESO DENEGADO: Limpieza de registros exclusiva del Creador."
        return limpiar_log_errores()
    if low_in in ("reentrenar ia", "entrenar red neuronal", "actualizar red neuronal"):
        if not es_creador:
            return "ACCESO DENEGADO: Reentrenamiento exclusivo del Creador."
        try:
            cargar_modelo(forzar_reentrenar=True)
            _CACHE_RESPUESTAS.clear()
            return "Red neuronal reentrenada y cargada en memoria con éxito."
        except Exception as e:
            registrar_error_silencioso("REENTRENAR_IA", e)
            return f"No se pudo reentrenar el modelo: {e}"

    # Licencias y claves pegadas directamente en el chat
    try:
        r_lic = procesar_licencias(txt_limpio)
        if r_lic:
            return r_lic
    except Exception as e:
        registrar_error_silencioso("procesar_licencias", e)

    if any(p in low_in for p in ("enciende la linterna", "encender linterna", "prende la linterna")):
        return linterna_android(True)
    if any(p in low_in for p in ("apaga la linterna", "apagar linterna")):
        return linterna_android(False)

    if low_in.startswith(("abre ", "abrir ", "inicia ", "ejecuta ")):
        res_app = abrir_app_android(low_in)
        if res_app:
            return res_app

    # Redes compañeras (Orion, Aether, Liria)
    for nombre_red, red in (
        ("red_companero_orion", consultar_red_orion),
        ("red_companera_aether", consultar_red_aether),
        ("red_companera_liria", consultar_red_companera),
    ):
        try:
            r_red = red(txt_limpio)
            if r_red:
                return _retornar_cacheado(r_red)
        except Exception as e:
            registrar_error_silencioso(nombre_red, e)

    # Enrutamiento neuronal
    intencion, confianza = predecir_intencion(txt_limpio)
    r_neuronal = _enrutar_por_intencion(intencion, confianza, txt_limpio, perfil)
    if r_neuronal:
        return r_neuronal

    if any(p in low_in for p in ("autodesarrollate", "autodesarróllate", "evoluciona", "estudia por tu cuenta")):
        try:
            return humanizar_respuesta(ejecutar_autodesarrollo(), txt_limpio)
        except Exception as e:
            registrar_error_silencioso("autodesarrollo", e)

    if low_in.startswith(("busca en google ", "buscar en google ", "googlea ")):
        consulta_web = re.sub(r"^(?:busca\s+en\s+google|buscar\s+en\s+google|googlea)\s+", "", txt_limpio, flags=re.IGNORECASE).strip()
        if consulta_web:
            try:
                r_web = buscar_en_google(consulta_web)
                if r_web:
                    return r_web
            except Exception as e:
                registrar_error_silencioso("buscador_google", e)

    try:
        if es_pregunta_o_consulta(txt_limpio):
            resp_q = responder_pregunta(txt_limpio)
            if resp_q:
                return humanizar_respuesta(resp_q, txt_limpio)
    except Exception as e:
        registrar_error_silencioso("respondedor", e)

    try:
        r_hum = pensar_como_humano(txt_limpio, perfil)
        if r_hum:
            return r_hum
    except Exception as e:
        registrar_error_silencioso("cerebro_humano_liria", e)

    return humanizar_respuesta(conversar_local(txt_limpio), txt_limpio)


def responder_comando(texto_usuario, historial_chat="", perfil=None):
    txt = str(texto_usuario or "").strip()
    if not txt:
        return "Dime en qué puedo ayudarte."

    if len(txt) <= 180:
        m_doble = re.split(
            r"\s+(?:y\s+dime|y\s+también|y\s+tambien|además\s+dime|ademas\s+dime)\s+",
            txt,
            maxsplit=1,
            flags=re.IGNORECASE,
        )
        if len(m_doble) == 2 and len(m_doble[0].strip()) >= 4 and len(m_doble[1].strip()) >= 4:
            r1 = _responder_comando_unico(m_doble[0], historial_chat, perfil)
            r2 = _responder_comando_unico(m_doble[1], historial_chat, perfil)
            return f"{r1}\n\n{r2}"

    return _responder_comando_unico(txt, historial_chat, perfil)

