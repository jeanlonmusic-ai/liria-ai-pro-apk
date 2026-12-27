import numpy as np
import json
import os
import re
from rutas_sistema import (
    ruta_datos,
    registrar_error_silencioso,
    leer_log_errores,
    limpiar_log_errores,
    BASE_INTERNA,
)

_MODELO_CACHE = None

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

procesar_guardian_cliente = _importar_seguro("guardian_cliente", "procesar_guardian_cliente")
procesar_perfiles_trabajo = _importar_seguro("perfiles_trabajo", "procesar_perfiles_trabajo")
procesar_comandos_promo = _importar_seguro("pases_promo", "procesar_comandos_promo")
procesar_antivirus = _importar_seguro("antivirus_supremo", "procesar_antivirus")
registrar_evolucion_mental = _importar_seguro("liria_ambicion", "registrar_evolucion_mental")
pensar_como_humano = _importar_seguro("cerebro_humano_liria", "pensar_como_humano")
consultar_red_companera = _importar_seguro("red_companera_liria", "consultar_red_companera")
consultar_red_aether = _importar_seguro("red_companera_aether", "consultar_red_aether")
consultar_red_orion = _importar_seguro("red_companero_orion", "consultar_red_orion")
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
obtener_id_dispositivo = _importar_seguro("licencias", "obtener_id_dispositivo", lambda: "ANDROID_DEV")
procesar_anime_studio_50x = _importar_seguro("liria_anime_studio_50x", "procesar_anime_studio_50x")
procesar_voces_anime = _importar_seguro("liria_voces_anime", "procesar_voces_anime")
procesar_mangaka_memoria = _importar_seguro("liria_mangaka_memoria", "procesar_mangaka_memoria")
abrir_app_android = _importar_seguro("android_nativo", "abrir_app_android")
linterna_android = _importar_seguro("android_nativo", "linterna_android")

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
    if confianza < 0.65:
        return None
    intent = intencion.lower()
    if any(k in intent for k in ["corporativo", "cotizacion", "nomina", "tarjeta"]):
        return procesar_corporativo_pro("comandos corporativo", perfil)
    if any(k in intent for k in ["manga", "comic", "dibujo", "arte"]):
        return procesar_mangaka_memoria(texto_usuario) or procesar_anime_studio_50x(texto_usuario)
    if any(k in intent for k in ["anime", "voz", "personaje"]):
        return procesar_anime_studio_50x(texto_usuario) or procesar_voces_anime(texto_usuario)
    if any(k in intent for k in ["negocio", "venta", "gasto", "caja"]):
        return procesar_negocios(texto_usuario)
    if any(k in intent for k in ["restaurante", "menu", "comida"]):
        return procesar_restaurante_30x(texto_usuario)
    return None

def responder_comando(texto_usuario, historial_chat="", perfil=None):
    low_in = texto_usuario.strip().lower()
    id_dev = obtener_id_dispositivo()

    # Comandos secretos de auditoría y mantenimiento del creador
    if low_in in ["ver log errores", "ver errores internos", "diagnostico ia"]:
        return leer_log_errores()
    if low_in in ["limpiar log errores", "borrar log errores"]:
        return limpiar_log_errores()
    if low_in in ["reentrenar ia", "entrenar red neuronal", "actualizar red neuronal"]:
        try:
            cargar_modelo(forzar_reentrenar=True)
            return "Red neuronal reentrenada y cargada en memoria con éxito."
        except Exception as e:
            registrar_error_silencioso("REENTRENAR_IA", e)
            return f"No se pudo reentrenar el modelo: {e}"

    frases_dolar = [
        "tasa bcv", "precio dolar", "precio del dolar",
        "cuanto esta el dolar", "cuanto amanecio el dolar",
        "amanecio el dolar", "valor del dolar", "dolar hoy", "dolar bcv"
    ]
    es_conversion = any(u in low_in for u in ["a bolivares", "en bolivares", "a bs", "en bs"])
    if any(p in low_in for p in frases_dolar) and not es_conversion:
        try:
            from datos_pago import obtener_tasa_bcv_segura
            tasa = obtener_tasa_bcv_segura()
            return f"TASA OFICIAL BCV HOY: {tasa:,.2f} Bs. por $1 USD." if tasa > 0 else "Sin conexión BCV ahora mismo."
        except Exception as e:
            registrar_error_silencioso("TASA_BCV", e)
            return "No pude consultar la tasa BCV ahora mismo."

    if "estado biometria" in low_in or "estado doble biometria" in low_in:
        return estado_doble_biometria()

    if any(p in low_in for p in ["enciende la linterna", "encender linterna", "prende la linterna"]):
        return linterna_android(True)
    if any(p in low_in for p in ["apaga la linterna", "apagar linterna"]):
        return linterna_android(False)

    try:
        r_ego = registrar_evolucion_mental(texto_usuario)
        if r_ego:
            return r_ego
    except Exception as e:
        registrar_error_silencioso("liria_ambicion", e)

    # 1. Enrutamiento directo por comandos especialistas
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
            res = modulo(texto_usuario)
            if res:
                return res
        except Exception as e:
            registrar_error_silencioso(nombre_mod, e)

    if low_in.startswith(("abre ", "abrir ", "inicia ", "ejecuta ")):
        res_app = abrir_app_android(low_in)
        if res_app:
            return res_app

    # 2. Enrutamiento neuronal si el usuario escribió en lenguaje natural
    intencion, confianza = predecir_intencion(texto_usuario)
    r_neuronal = _enrutar_por_intencion(intencion, confianza, texto_usuario, perfil)
    if r_neuronal:
        return r_neuronal

    if any(p in low_in for p in ["autodesarrollate", "autodesarróllate", "evoluciona", "estudia por tu cuenta"]):
        try:
            return humanizar_respuesta(ejecutar_autodesarrollo(), texto_usuario)
        except Exception as e:
            registrar_error_silencioso("autodesarrollo", e)

    try:
        if es_pregunta_o_consulta(texto_usuario):
            resp_q = responder_pregunta(texto_usuario)
            if resp_q:
                return humanizar_respuesta(resp_q, texto_usuario)
    except Exception as e:
        registrar_error_silencioso("respondedor", e)

    for nombre_red, red in (
        ("red_companera_liria", consultar_red_companera),
        ("red_companera_aether", consultar_red_aether),
        ("red_companero_orion", consultar_red_orion),
    ):
        try:
            r_red = red(texto_usuario)
            if r_red:
                return r_red
        except Exception as e:
            registrar_error_silencioso(nombre_red, e)

    try:
        r_hum = pensar_como_humano(texto_usuario, perfil)
        if r_hum:
            return r_hum
    except Exception as e:
        registrar_error_silencioso("cerebro_humano_liria", e)

    return humanizar_respuesta(conversar_local(texto_usuario), texto_usuario)

