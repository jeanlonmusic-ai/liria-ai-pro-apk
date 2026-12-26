from doble_biometria_creador import registrar_cedula_creador, verificar_cedula_creador, estado_doble_biometria
from fabrica_apps_creador import construir_nueva_aplicacion, crear_videojuego_aaa, crear_anime_top1, crear_manga_top1_liria
from guardian_cliente import procesar_guardian_cliente
from perfiles_trabajo import procesar_perfiles_trabajo
from pases_promo import procesar_comandos_promo
from antivirus_supremo import procesar_antivirus
from liria_ambicion import registrar_evolucion_mental
from cerebro_humano_liria import pensar_como_humano
from red_companera_liria import consultar_red_companera
from red_companera_aether import consultar_red_aether
from red_companero_orion import consultar_red_orion
from escudo_10000x import ejecutar_poderes_dinamicos
from liria_autopromo import procesar_autopromo
from liria_corporativo_pro import procesar_corporativo_pro
from liria_beyond_top1 import procesar_beyond_top1
from liria_top1_pro import procesar_top1_pro
from liria_gamificacion import procesar_gamificacion
from liria_cerebro_comercial import procesar_cerebro_comercial
from liria_restaurante_30x import procesar_restaurante_30x
from liria_empresa_30x import procesar_empresa_30x
from liria_estudio_creador import procesar_estudio_creador
from liria_entretenimiento import procesar_entretenimiento
from liria_juegos_rpg import procesar_juegos_rpg
from liria_negocios import procesar_negocios
from liria_utilidades_pro import procesar_utilidades_pro
from liria_charla_local import conversar_local
from personalidad_humana import humanizar_respuesta
from autodesarrollo import ejecutar_autodesarrollo
from respondedor import es_pregunta_o_consulta, responder_pregunta
from liria_comandos import ejecutar_accion
from buscador_google import buscar_en_google
from entrenar_asistente import entrenar, tokenizar
from licencias import obtener_id_dispositivo
from liria_anime_studio_50x import procesar_anime_studio_50x
from liria_voces_anime import procesar_voces_anime
from liria_mangaka_memoria import procesar_mangaka_memoria
import numpy as np, json, os, re

def cargar_modelo():
    if not os.path.exists("modelo_asistente.npz"):
        entrenar()
    datos = np.load("modelo_asistente.npz")
    return datos["W1"], datos["b1"], datos["W2"], datos["b2"], list(datos["vocabulario"]), list(datos["intenciones"])

def predecir_intencion(texto):
    W1, b1, W2, b2, vocabulario, intenciones = cargar_modelo()
    tokens = set(tokenizar(texto))
    x = np.array([[1.0 if w in tokens else 0.0 for w in vocabulario]])
    a1 = np.maximum(0, x @ W1 + b1)
    z2 = a1 @ W2 + b2
    exp_x = np.exp(z2 - np.max(z2, axis=1, keepdims=True))
    probs = exp_x / np.sum(exp_x, axis=1, keepdims=True)
    idx = np.argmax(probs)
    return intenciones[idx], float(probs[0][idx])

def responder_comando(texto_usuario, historial_chat="", perfil=None):
    low_in = texto_usuario.strip().lower()
    id_dev = obtener_id_dispositivo()

    if any(p in low_in for p in ["tasa bcv", "precio dolar", "cuanto esta el dolar", "dolar hoy"]):
        from datos_pago import obtener_tasa_bcv_segura
        tasa = obtener_tasa_bcv_segura()
        return f"TASA OFICIAL BCV HOY: {tasa:,.2f} Bs. por $1 USD." if tasa > 0 else "Sin conexión BCV ahora mismo."

    if "estado biometria" in low_in or "estado doble biometria" in low_in:
        return estado_doble_biometria()

    r_ego = registrar_evolucion_mental(texto_usuario)
    if r_ego:
        return r_ego

    for modulo in (
        lambda t: procesar_guardian_cliente(t),
        lambda t: procesar_antivirus(t),
        lambda t: procesar_perfiles_trabajo(t, id_dev),
        lambda t: procesar_comandos_promo(t, id_dev),
        lambda t: procesar_voces_anime(t),
        lambda t: procesar_anime_studio_50x(t),
        lambda t: procesar_mangaka_memoria(t),
        lambda t: procesar_corporativo_pro(t, perfil),
        lambda t: procesar_beyond_top1(t),
        lambda t: procesar_top1_pro(t),
        lambda t: procesar_gamificacion(t),
        lambda t: procesar_cerebro_comercial(t),
        lambda t: procesar_restaurante_30x(t),
        lambda t: procesar_empresa_30x(t),
        lambda t: procesar_estudio_creador(t),
        lambda t: procesar_entretenimiento(t),
        lambda t: procesar_juegos_rpg(t),
        lambda t: procesar_negocios(t),
        lambda t: procesar_utilidades_pro(t),
        lambda t: ejecutar_poderes_dinamicos(t, perfil),
        lambda t: procesar_autopromo(t),
        lambda t: ejecutar_accion(t, historial_chat),
    ):
        try:
            res = modulo(texto_usuario)
            if res:
                return res
        except Exception:
            pass

    if any(p in low_in for p in ["autodesarrollate", "autodesarróllate", "evoluciona", "estudia por tu cuenta"]):
        return humanizar_respuesta(ejecutar_autodesarrollo(), texto_usuario)

    if es_pregunta_o_consulta(texto_usuario):
        resp_q = responder_pregunta(texto_usuario)
        if resp_q:
            return humanizar_respuesta(resp_q, texto_usuario)

    for red in (consultar_red_companera, consultar_red_aether, consultar_red_orion):
        r_red = red(texto_usuario)
        if r_red:
            return r_red

    r_hum = pensar_como_humano(texto_usuario, perfil)
    if r_hum:
        return r_hum

    return humanizar_respuesta(conversar_local(texto_usuario), texto_usuario)
