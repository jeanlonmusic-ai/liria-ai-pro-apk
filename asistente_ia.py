import os
import re
import json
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

# Imports blindados (ningún módulo faltante detiene el núcleo IA)
registrar_cedula_creador = _importar_seguro("doble_biometria_creador", "registrar_cedula_creador")
verificar_cedula_creador = _importar_seguro("doble_biometria_creador", "verificar_cedula_creador")
estado_doble_biometria = _importar_seguro("doble_biometria_creador", "estado_doble_biometria", lambda: "Biometría no disponible.")

construir_nueva_aplicacion = _importar_seguro("fabrica_apps_creador", "construir_nueva_aplicacion")
crear_videojuego_aaa = _importar_seguro("fabrica_apps_creador", "crear_videojuego_aaa")
crear_anime_top1 = _importar_seguro("fabrica_apps_creador", "crear_anime_top1")
crear_manga_top1_liria = _importar_seguro("fabrica_apps_creador", "crear_manga_top1_liria")

procesar_licencias = _importar_seguro("licencias", "procesar_licencias")
obtener_id_dispositivo = _importar_seguro("licencias", "obtener_id_dispositivo", lambda: "ANDROID_DEV")
procesar_guardian_cliente = _importar_seguro("guardian_cliente", "procesar_guardian_cliente")
procesar_perfiles_trabajo = _importar_seguro("perfiles_trabajo", "procesar_perfiles_trabajo")
es_trabajador_cobro = _importar_seguro("perfiles_trabajo", "es_trabajador_cobro", lambda: False)
procesar_comandos_promo = _importar_seguro("pases_promo", "procesar_comandos_promo")
procesar_antivirus = _importar_seguro("antivirus_supremo", "procesar_antivirus")
registrar_evolucion_mental = _importar_seguro("liria_ambicion", "registrar_evolucion_mental")
pensar_como_humano = _importar_seguro("cerebro_humano_liria", "pensar_como_humano")
consultar_red_companera = _importar_seguro("red_companera_liria", "consultar_red_companera")
consultar_red_aether = _importar_seguro("red_companera_aether", "consultar_red_aether")
consultar_red_orion = _importar_seguro("red_orion", "consultar_red_orion")
ejecutar_poderes_dinamicos = _importar_seguro("escudo_10000x", "ejecutar_poderes_dinamicos")
procesar_autopromo = _importar_seguro("liria_autopromo", "procesar_autopromo")
procesar_corporativo_pro = _importar_seguro("liria_corporativo_pro", "procesar_corporativo_pro")
procesar_beyond_top1 = _importar_seguro("liria_beyond_top1", "procesar_beyond_top1")
procesar_top1_pro = _importar_seguro("liria_top1_pro", "procesar_top1_pro")
procesar_gamificacion = _importar_seguro("liria_gamificacion", "procesar_gamificacion")
procesar_cerebro_comercial = _importar_seguro("liria_cerebro_comercial", "procesar_cerebro_comercial")
procesar_restaurante_30x = _importar_seguro("liria_restaurante_30x", "procesar_restaurante_30x")
procesar_empresa_30x = _importar_seguro("liria_empresa_30x", "procesar_empresa_30x")
procesar_estudio_creador = _importar_seguro("liria_estudio_creador", "procesar_estudio_creador")
procesar_entretenimiento = _importar_seguro("liria_entretenimiento", "procesar_entretenimiento")
procesar_juegos_rpg = _importar_seguro("liria_juegos_rpg", "procesar_juegos_rpg")
procesar_negocios = _importar_seguro("liria_negocios", "procesar_negocios")
procesar_utilidades_pro = _importar_seguro("liria_utilidades_pro", "procesar_utilidades_pro")
conversar_local = _importar_seguro("liria_charla_local", "conversar_local", lambda t: f"¡Aquí estoy! Procesando: {t}")
humanizar_respuesta = _importar_seguro("personalidad_humana", "humanizar_respuesta", lambda r, t="": r)
ejecutar_autodesarrollo = _importar_seguro("autodesarrollo", "ejecutar_autodesarrollo", lambda: "Módulo de autodesarrollo listo.")
es_pregunta_o_consulta = _importar_seguro("respondedor", "es_pregunta_o_consulta", lambda t: False)
responder_pregunta = _importar_seguro("respondedor", "responder_pregunta")
ejecutar_accion = _importar_seguro("liria_comandos", "ejecutar_accion")
buscar_en_google = _importar_seguro("buscador_google", "buscar_en_google")
entrenar = _importar_seguro("entrenar_asistente", "entrenar")
tokenizar = _importar_seguro("entrenar_asistente", "tokenizar", lambda t: t.lower().split())
procesar_anime_studio_50x = _importar_seguro("liria_anime_studio_50x", "procesar_anime_studio_50x")
procesar_voces_anime = _importar_seguro("liria_voces_anime", "procesar_voces_anime")
procesar_mangaka_memoria = _importar_seguro("liria_mangaka_memoria", "procesar_mangaka_memoria")
abrir_app_android = _importar_seguro("android_nativo", "abrir_app_android")
linterna_android = _importar_seguro("android_nativo", "linterna_android")

def _limpiar_entrada_voz(texto):
    t = str(texto or "").strip()
    t = re.sub(r"^(?:oye\s+liria|hola\s+liria|liria)[,:\s]+", "", t, flags=re.IGNORECASE).strip()
    t = re.sub(r"^(?:por\s+favor|dime|puedes\s+decirme|necesito\s+que)\s+", "", t, flags=re.IGNORECASE).strip()
    return t or str(texto or "").strip()

def _conversion_rapida_bcv(low_in):
    m_usd_bs = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:\$|usd|dolares|dólares)\s+(?:a|en)\s+(?:bs|bolivares|bolívares)", low_in)
    m_bs_usd = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:bs|bolivares|bolívares)\s+(?:a|en)\s+(?:\$|usd|dolares|dólares)", low_in)
    if not m_usd_bs and not m_bs_usd:
        return None
    try:
        from datos_pago import obtener_tasa_bcv_segura
        tasa = float(obtener_tasa_bcv_segura() or 0.0)
        if tasa <= 0:
            return "Sin conexión BCV ahora mismo para convertir el monto."
        if m_usd_bs:
            usd = float(m_usd_bs.group(1).replace(",", "."))
            return f"[b]${usd:,.2f} USD[/b] a tasa BCV ({tasa:,.2f} Bs.) = [b]{usd * tasa:,.2f} Bs.[/b]"
        bs = float(m_bs_usd.group(1).replace(",", "."))
        return f"[b]{bs:,.2f} Bs.[/b] a tasa BCV ({tasa:,.2f} Bs.) = [b]${bs / tasa:,.2f} USD[/b]"
    except Exception:
        return None

def _ayuda_segun_perfil(perfil):
    rol = str((perfil or {}).get("rol", "Comercio")).lower()
    es_creador = bool((perfil or {}).get("creador")) and not es_trabajador_cobro()
    lineas = [
        "[b][color=#00f0ff]COMANDOS RÁPIDOS DE LIRIA AI 2.0:[/color][/b]",
        "• Finanzas VE: 'tasa bcv', '35$ a bs', 'iva de 120', '15% de 300', 'ganancia 30% sobre 50'",
        "• Arte y Estudio: 'crear manga', 'crear anime', 'crea una portada de [título]'",
        "• Utilidades: 'que hora es', 'genera contraseña', 'validar rif J-12345678-9'",
    ]
    if "comida" in rol:
        lineas.append("• Restaurante: 'ver menu', 'mesas activas', 'corte de caja'")
    else:
        lineas.append("• Negocio: 'crea cotizacion para Cliente por 50$ de Servicio', 'corte de caja'")
    if es_creador:
        lineas.append("• Creador VIP: 'generar licencia [ID] [plan]', 'ingresos licencias', 'estado ia'")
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
    if any(k in intent for k in ("corporativo", "cotizacion", "nomina", "tarjeta")):
        return procesar_corporativo_pro("comandos corporativo", perfil)
    if any(k in intent for k in ("manga", "comic", "dibujo", "arte")):
        return procesar_mangaka_memoria(texto_usuario) or procesar_anime_studio_50x(texto_usuario)
    if any(k in intent for k in ("anime", "voz", "personaje")):
        return procesar_anime_studio_50x(texto_usuario) or procesar_voces_anime(texto_usuario)
    if any(k in intent for k in ("negocio", "venta", "gasto", "caja")):
        return procesar_negocios(texto_usuario)
    if any(k in intent for k in ("restaurante", "menu", "comida")):
        return procesar_restaurante_30x(texto_usuario)
    if any(k in intent for k in ("juego", "rpg", "aventura")):
        return procesar_juegos_rpg(texto_usuario)
    if any(k in intent for k in ("musica", "melodia", "entretenimiento")):
        return procesar_entretenimiento(texto_usuario)
    if any(k in intent for k in ("seguridad", "virus", "escudo")):
        return procesar_antivirus(texto_usuario)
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
    id_dev = obtener_id_dispositivo()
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
        if guardar and isinstance(respuesta, str) and not respuesta.startswith(("IMG_", "RECIBO_")):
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

    # 0. Comandos secretos de auditoría y mantenimiento del Creador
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

    # 1. Licencias, ID y claves pegadas directamente en el chat
    try:
        r_lic = procesar_licencias(txt_limpio)
        if r_lic:
            return r_lic
    except Exception as e:
        registrar_error_silencioso("procesar_licencias", e)

    # 2. Tasa BCV oficial directa y conversión rápida USD/Bs.
    frases_dolar = (
        "tasa bcv", "precio dolar", "precio del dolar",
        "cuanto esta el dolar", "cuanto amanecio el dolar",
        "amanecio el dolar", "valor del dolar", "dolar hoy", "dolar bcv",
    )
    es_conversion = any(u in low_in for u in ("a bolivares", "en bolivares", "a bs", "en bs", "a dolares", "en dolares"))
    if any(p in low_in for p in frases_dolar) and not es_conversion:
        try:
            from datos_pago import obtener_tasa_bcv_segura
            tasa = obtener_tasa_bcv_segura()
            resp_bcv = f"TASA OFICIAL BCV HOY: {tasa:,.2f} Bs. por $1 USD." if tasa > 0 else "Sin conexión BCV ahora mismo."
            return _retornar_cacheado(resp_bcv)
        except Exception as e:
            registrar_error_silencioso("TASA_BCV", e)
            return "No pude consultar la tasa BCV ahora mismo."

    if "estado biometria" in low_in or "estado doble biometria" in low_in:
        return estado_doble_biometria()

    if any(p in low_in for p in ("enciende la linterna", "encender linterna", "prende la linterna")):
        return linterna_android(True)
    if any(p in low_in for p in ("apaga la linterna", "apagar linterna")):
        return linterna_android(False)

    try:
        r_ego = registrar_evolucion_mental(txt_limpio)
        if r_ego:
            return r_ego
    except Exception as e:
        registrar_error_silencioso("liria_ambicion", e)

    # 3. Enrutamiento directo por comandos especialistas
    modulos = [
        ("guardian_cliente", lambda t: procesar_guardian_cliente(t)),
        ("antivirus_supremo", lambda t: procesar_antivirus(t)),
        ("perfiles_trabajo", lambda t: procesar_perfiles_trabajo(t, id_dev)),
        ("pases_promo", lambda t: procesar_comandos_promo(t, id_dev)),
        ("liria_voces_anime", lambda t: procesar_voces_anime(t)),
        ("liria_anime_studio_50x", lambda t: procesar_anime_studio_50x(t)),
        ("liria_mangaka_memoria", lambda t: procesar_mangaka_memoria(t)),
        ("liria_corporativo_pro", lambda t: procesar_corporativo_pro(t, perfil)),
        ("liria_beyond_top1", lambda t: procesar_beyond_top1(t)),
        ("liria_top1_pro", lambda t: procesar_top1_pro(t)),
        ("liria_gamificacion", lambda t: procesar_gamificacion(t)),
        ("liria_cerebro_comercial", lambda t: procesar_cerebro_comercial(t)),
        ("liria_restaurante_30x", lambda t: procesar_restaurante_30x(t)),
        ("liria_empresa_30x", lambda t: procesar_empresa_30x(t)),
        ("liria_estudio_creador", lambda t: procesar_estudio_creador(t)),
        ("liria_entretenimiento", lambda t: procesar_entretenimiento(t)),
        ("liria_juegos_rpg", lambda t: procesar_juegos_rpg(t)),
        ("liria_negocios", lambda t: procesar_negocios(t)),
        ("liria_utilidades_pro", lambda t: procesar_utilidades_pro(t)),
        ("escudo_10000x", lambda t: ejecutar_poderes_dinamicos(t, perfil)),
        ("liria_autopromo", lambda t: procesar_autopromo(t)),
        ("liria_comandos", lambda t: ejecutar_accion(t, historial_chat)),
    ]

    for nombre_mod, modulo in modulos:
        try:
            res = modulo(txt_limpio)
            if res:
                return res
        except Exception as e:
            registrar_error_silencioso(nombre_mod, e)

    r_conv_bcv = _conversion_rapida_bcv(low_in)
    if r_conv_bcv:
        return _retornar_cacheado(r_conv_bcv)

    if low_in.startswith(("abre ", "abrir ", "inicia ", "ejecuta ")):
        res_app = abrir_app_android(low_in)
        if res_app:
            return res_app

    # 4. Redes compañeras (Orion, Aether, Liria) antes de respuestas genéricas
    for nombre_red, red in (
        ("red_orion", consultar_red_orion),
        ("red_companera_aether", consultar_red_aether),
        ("red_companera_liria", consultar_red_companera),
    ):
        try:
            r_red = red(txt_limpio)
            if r_red:
                return _retornar_cacheado(r_red)
        except Exception as e:
            registrar_error_silencioso(nombre_red, e)

    # 5. Enrutamiento neuronal si el usuario escribió en lenguaje natural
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

    # Soporte de consultas dobles encadenadas por voz o texto ("tasa bcv y dime qué hora es")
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
            if not str(r1).startswith(("IMG_", "RECIBO_")) and not str(r2).startswith(("IMG_", "RECIBO_")):
                return f"{r1}\n\n{r2}"

    return _responder_comando_unico(txt, historial_chat, perfil)
