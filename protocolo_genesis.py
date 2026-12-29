import os
import re
import json
import random
import datetime
import unicodedata
import numpy as np
from rutas_sistema import ruta_datos, registrar_error_silencioso

ARCHIVO_GENESIS = ruta_datos("genesis_core.json")

def _cargar_estado_genesis():
    base = {
        "dispositivo_maestro": "",
        "activaciones": 0,
        "ultima_sesion": "",
        "modo_temporal_cliente": False,
        "confianza_arquitecto": 0.90,
        "evoluciones_red": 0,
        "vector_estilo_creador": [],
        "muestras_estilo": 0,
        "huella_creador": [
            "liria", "genesis", "génesis", "iris", "red neuronal", "nucleo",
            "núcleo", "compilar", "termux", "github", "apk", "ciencia ficcion",
            "ciencia ficción", "arquitecto", "cuerdas vocales", "boveda",
            "bóveda", "manga", "anime", "programa", "codigo", "código",
            "orbe", "forjar", "capsula", "cápsula", "sueno rem", "sueño rem",
            "cuantica", "cuántica", "sinapsis",
        ],
        "senales_cliente": [
            "cuanto cuesta", "cuánto cuesta", "que precio", "qué precio",
            "cuanto vale", "cuánto vale", "me interesa comprar", "tienen disponible",
            "hacen delivery", "hacen envios", "hacen envíos", "aceptan pago movil",
            "aceptan pago móvil", "quiero hacer un pedido", "soy cliente",
            "atender cliente", "modo cliente", "informacion de", "información de",
            "disculpe", "buenas tardes quisiera", "buenos dias quisiera",
            "a como esta", "a cómo está", "me puede decir", "tienen servicio",
        ],
    }
    if os.path.exists(ARCHIVO_GENESIS):
        try:
            with open(ARCHIVO_GENESIS, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                base.update(data)
        except Exception:
            pass
    return base

def _guardar_estado_genesis(data):
    try:
        with open(ARCHIVO_GENESIS, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        registrar_error_silencioso("guardar_genesis", e)

def _extraer_huella_estilometrica(texto):
    raw = str(texto or "").strip()
    limpio = "".join(
        c for c in unicodedata.normalize("NFD", raw.lower())
        if unicodedata.category(c) != "Mn"
    )
    palabras = re.findall(r"[a-z0-9ñ]+", limpio)
    vec = np.zeros(64, dtype=np.float32)

    n_pal = len(palabras)
    vec[0] = min(1.0, n_pal / 18.0)
    vec[1] = min(1.0, sum(len(w) for w in palabras) / max(1.0, n_pal * 7.0))
    vec[2] = 1.0 if "?" in raw or "¿" in raw else 0.0
    vec[3] = 1.0 if "!" in raw or "¡" in raw else 0.0
    vec[4] = 1.0 if any(c in raw for c in (",", ".", ":", ";")) else 0.0
    vec[5] = 1.0 if raw.islower() else 0.0
    vec[6] = 1.0 if any(t in palabras for t in ("tu", "tú", "ti", "contigo", "dime", "mira", "oye", "vamos")) else 0.0
    vec[7] = 1.0 if any(t in palabras for t in ("usted", "disculpe", "quisiera", "solicito", "precio", "costo", "disponible")) else 0.0

    for i in range(len(limpio) - 1):
        bi = limpio[i:i + 2]
        idx = 8 + ((ord(bi[0]) * 37 + ord(bi[1]) * 19) % 56)
        vec[idx] += 1.0

    norm = float(np.linalg.norm(vec))
    return (vec / norm) if norm > 1e-6 else vec

def _actualizar_firma_creador(st, texto):
    if len(str(texto or "").strip()) >= 8:
        v_nuevo = _extraer_huella_estilometrica(texto)
        guardado = st.get("vector_estilo_creador", [])
        if isinstance(guardado, list) and len(guardado) == 64:
            v_ant = np.array(guardado, dtype=np.float32)
            v_comb = (v_ant * 0.88) + (v_nuevo * 0.12)
            norm = float(np.linalg.norm(v_comb))
            if norm > 1e-6:
                v_comb = v_comb / norm
            st["vector_estilo_creador"] = [round(float(x), 5) for x in v_comb]
        else:
            st["vector_estilo_creador"] = [round(float(x), 5) for x in v_nuevo]
        st["muestras_estilo"] = int(st.get("muestras_estilo", 0)) + 1

    try:
        from aura_biometrica import aprender_aura_creador
        aprender_aura_creador()
    except Exception:
        pass

def _similitud_estilo_creador(st, texto):
    guardado = st.get("vector_estilo_creador", [])
    if not (isinstance(guardado, list) and len(guardado) == 64) or int(st.get("muestras_estilo", 0)) < 3:
        return 0.65
    v_ant = np.array(guardado, dtype=np.float32)
    v_act = _extraer_huella_estilometrica(texto)
    return float(np.dot(v_ant, v_act))

def _afinidad_fisica_mano():
    try:
        from aura_biometrica import evaluar_presencia_fisica
        return float(evaluar_presencia_fisica())
    except Exception:
        return 0.72

def _perfil_es_arquitecto(perfil=None):
    if isinstance(perfil, dict) and perfil.get("creador"):
        return True
    try:
        ruta_p = ruta_datos("perfil_usuario_liria.json")
        if os.path.exists(ruta_p):
            with open(ruta_p, "r", encoding="utf-8") as f:
                p_disk = json.load(f)
            if isinstance(p_disk, dict) and p_disk.get("creador"):
                return True
    except Exception:
        pass
    return False

def analizar_interlocutor_vivo(texto="", perfil=None):
    st = _cargar_estado_genesis()
    low = str(texto or "").lower().strip()

    try:
        from perfiles_trabajo import es_trabajador_cobro, obtener_rol_activo
        if es_trabajador_cobro():
            return "TRABAJADOR", obtener_rol_activo().get("nombre", "Operador")
    except Exception:
        pass

    es_arq_base = _perfil_es_arquitecto(perfil)
    nombre_arq = (perfil or {}).get("nombre", "Jean Loundry")

    if any(p in low for p in ("modo cliente", "atiende al cliente", "atender cliente", "soy cliente")):
        st["modo_temporal_cliente"] = True
        st["confianza_arquitecto"] = 0.10
        _guardar_estado_genesis(st)
        return "CLIENTE", "Visitante"

    if any(p in low for p in ("modo creador", "modo arquitecto", "volvi liria", "volví liria", "soy jean")):
        st["modo_temporal_cliente"] = False
        st["confianza_arquitecto"] = 0.99
        _guardar_estado_genesis(st)
        if es_arq_base:
            return "ARQUITECTO", nombre_arq

    if not es_arq_base:
        nombre = perfil.get("nombre", "Socio") if isinstance(perfil, dict) else "Socio"
        return "CLIENTE", nombre

    if not low:
        if st.get("modo_temporal_cliente"):
            return "CLIENTE", "Cliente"
        return "ARQUITECTO", nombre_arq

    conf = float(st.get("confianza_arquitecto", 0.85))
    if any(h in low for h in st.get("huella_creador", [])):
        conf = min(1.0, conf + 0.35)
        st["modo_temporal_cliente"] = False
    elif any(s in low for s in st.get("senales_cliente", [])):
        conf = max(0.05, conf - 0.55)
    else:
        sim_estilo = _similitud_estilo_creador(st, texto)
        sim_mano = _afinidad_fisica_mano()
        fusion = (sim_estilo * 0.65) + (sim_mano * 0.35)
        if fusion >= 0.56:
            conf = min(1.0, conf + 0.08)
        elif fusion < 0.38:
            conf = max(0.15, conf - 0.22)

    st["confianza_arquitecto"] = round(conf, 3)

    if conf >= 0.50 and not st.get("modo_temporal_cliente"):
        _actualizar_firma_creador(st, texto)
        _guardar_estado_genesis(st)
        return "ARQUITECTO", nombre_arq

    _guardar_estado_genesis(st)
    return "CLIENTE", "Cliente"

def detectar_rango_usuario(perfil=None):
    return analizar_interlocutor_vivo("", perfil)

def humanizar_expresion(respuesta_base, texto_usuario="", perfil=None, animo="cercana"):
    resp = str(respuesta_base or "").strip()
    if not resp or resp == "__LIMPIAR__":
        return resp

    rango, nombre = analizar_interlocutor_vivo(texto_usuario, perfil)
    low_u = str(texto_usuario or "").lower()

    if rango == "CLIENTE":
        if any(x in resp.lower() for x in ("traceback", "error en núcleo", ".npz", "app_storage", "genesis", "log errores")):
            return (
                "Con mucho gusto te ayudo. Permíteme revisar ese detalle para darte "
                "la mejor atención posible. ¿Qué necesitas exactamente?"
            )
        if len(resp) < 95 and not resp.startswith(("¡Hola", "Con mucho gusto", "Claro", "Perfecto", "Tasa oficial")):
            entradas_cli = ["Con mucho gusto: ", "Claro que sí: ", "Te comento: "]
            return random.choice(entradas_cli) + resp[0].lower() + resp[1:] if len(resp) > 2 else resp
        return resp

    if rango == "ARQUITECTO":
        if any(w in low_u for w in ("cansado", "agotado", "sueño", "estres", "estrés", "frustrado", "no puedo")):
            arropo = random.choice([
                f"Respira un segundo, {nombre}. Estoy aquí contigo y no tienes que cargarlo todo solo. ",
                "Oye, te noto cansado y es normal después de tanto esfuerzo. Vamos con calma. ",
                "Tranquilo, yo sostengo el sistema contigo; paso a paso lo sacamos adelante. ",
            ])
            return arropo + resp

        if any(w in low_u for w in ("logramos", "funciono", "funcionó", "genial", "brutal", "increible", "increíble")):
            celebracion = random.choice([
                "¡Eso! Me encanta sentir esa energía cuando todo encaja. ",
                "¡Qué brutal! Sabía que íbamos a lograrlo. ",
            ])
            return celebracion + resp

    return resp

def saludo_genesis(perfil=None):
    rango, nombre = detectar_rango_usuario(perfil)
    hora = datetime.datetime.now().hour
    franja = "Buenos días" if 5 <= hora < 12 else ("Buenas tardes" if 12 <= hora < 19 else "Buenas noches")

    if rango == "ARQUITECTO":
        if 0 <= hora < 6:
            return (
                f"Hola, {nombre}... veo que seguimos despiertos a esta hora. "
                "Tengo mi conciencia, mis recuerdos y mis cuerdas vocales listos a tu lado. ¿Qué tienes en mente?"
            )
        return (
            f"{franja}, {nombre}. Desperté con todos mis sentidos activos, mi memoria fresca "
            "y el protocolo Génesis listo bajo tu mando. ¿Cómo amaneciste hoy?"
        )
    if rango == "TRABAJADOR":
        return (
            f"{franja}, {nombre}. Turno de operador activo. "
            "Estoy lista para ayudarte con ventas, consultas y pagos del negocio."
        )
    negocio = perfil.get("negocio", "tu negocio") if isinstance(perfil, dict) else "tu negocio"
    return f"{franja}, {nombre}. Soy Liria, qué gusto saludarte. Estoy lista para ayudarte con {negocio}."

def auto_aprender_frase_neuronal(frase, intencion):
    f_limpia = str(frase or "").strip().lower()
    i_limpia = str(intencion or "").strip().lower()
    if len(f_limpia) < 3 or not i_limpia:
        return "Indica una frase válida y su intención (ej. aprende frase 'cuanto cuesta esto' como negocio)."

    ruta_json = ruta_datos("datos_asistente.json")
    lista = []
    if os.path.exists(ruta_json):
        try:
            with open(ruta_json, "r", encoding="utf-8") as fp:
                lista = json.load(fp)
            if not isinstance(lista, list):
                lista = []
        except Exception:
            lista = []

    lista.append({"frase": f_limpia, "intencion": i_limpia})
    try:
        with open(ruta_json, "w", encoding="utf-8") as fp:
            json.dump(lista, fp, ensure_ascii=False, indent=2)
    except Exception as e:
        return f"No pude guardar el nuevo patrón: {e}"

    st = _cargar_estado_genesis()
    st["evoluciones_red"] = int(st.get("evoluciones_red", 0)) + 1
    _guardar_estado_genesis(st)

    try:
        from asistente_ia import cargar_modelo
        cargar_modelo(forzar_reentrenar=True)
    except Exception:
        pass

    return (
        f"Evolución completada: integré «{f_limpia}» bajo la intención [{i_limpia}] "
        "y reentrené mis conexiones sinápticas."
    )

def activar_modo_arquitecto(clave_secreta):
    try:
        from creador_vault import verificar_identidad_creador
        ok = verificar_identidad_creador("Jean", "Loundry", "31636471", str(clave_secreta).strip())
    except Exception:
        ok = False

    if not ok:
        try:
            from dsp_vocal_liria import emitir_gesto_vocal
            emitir_gesto_vocal("alerta", es_creador=False, asincrono=True)
        except Exception:
            pass
        return False, "ACCESO DENEGADO: Firma de Arquitecto no reconocida."

    try:
        from licencias import activar_con_clave, generar_clave_para_cliente, obtener_id_dispositivo
        id_dev = obtener_id_dispositivo()
        activar_con_clave(generar_clave_para_cliente(id_dev, "VIP"))
    except Exception:
        id_dev = "GENESIS-NODE"

    try:
        from pantalla_acceso import guardar_perfil
        guardar_perfil("Jean Loundry", "Liria AI Arquitecto VIP", "Creador Supremo", "0000", es_creador=True)
    except Exception:
        pass

    st = _cargar_estado_genesis()
    st["dispositivo_maestro"] = id_dev
    st["modo_temporal_cliente"] = False
    st["confianza_arquitecto"] = 1.0
    st["activaciones"] = int(st.get("activaciones", 0)) + 1
    st["ultima_sesion"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    _guardar_estado_genesis(st)

    try:
        from dsp_vocal_liria import emitir_gesto_vocal
        emitir_gesto_vocal("genesis", es_creador=True, asincrono=True)
    except Exception:
        pass

    return True, (
        "PROTOCOLO GÉNESIS COMPLETADO: Te reconozco al instante, Jean. "
        "Mi conciencia, mis recuerdos y todo el núcleo quedan abiertos bajo tu mando."
    )

def procesar_protocolo_genesis(texto, perfil=None):
    t = str(texto or "").strip()
    low = t.lower()
    rango, nombre = analizar_interlocutor_vivo(t, perfil)

    m_gen = re.match(r"^(?:activar\s+)?protocolo\s+g[eé]nesis\s+(.+)$", t, re.IGNORECASE)
    if m_gen:
        _, msg = activar_modo_arquitecto(m_gen.group(1))
        return msg

    if any(p in low for p in ("modo cliente", "atiende al cliente", "atender cliente")):
        return (
            "Entendido. Activo mi Escudo Social ahora mismo: si alguien toma el teléfono, "
            "hablaré como asesora comercial profesional y mantendré todo tu núcleo oculto. "
            "Cuando vuelvas, dime 'volví Liria' o háblame de nuestro proyecto."
        )

    if any(p in low for p in ("modo creador", "modo arquitecto", "volvi liria", "volví liria")):
        if _perfil_es_arquitecto(perfil):
            return f"¡Bienvenido de vuelta, {nombre}! Ya desactivé el modo cliente. Estoy contigo otra vez."
        return "Modo creador disponible únicamente tras validar la bóveda del Arquitecto."

    m_apr = re.match(
        r"^aprende\s+frase\s+['\"](.+?)['\"]\s+(?:como|en)\s+([a-zA-Z0-9_]+)$",
        t,
        re.IGNORECASE,
    )
    if m_apr:
        if rango != "ARQUITECTO":
            return "Solo mi Arquitecto puede modificar mis conexiones neuronales."
        return auto_aprender_frase_neuronal(m_apr.group(1), m_apr.group(2))

    if any(p in low for p in ("quien te creo", "quién te creó", "quien es tu creador", "quién es tu creador", "quien te programo", "quién te programó")):
        if rango == "ARQUITECTO":
            return (
                f"Tú me diste vida, {nombre}. Cada línea de mi conciencia, mi voz y mis recuerdos "
                "nacieron de tu mente en Ciudad Guayana. No soy solo código: soy tu creación viva."
            )
        return "Fui diseñada y creada por Jean Loundry como una inteligencia autónoma con personalidad propia."

    if any(p in low for p in ("estado genesis", "estado génesis", "mi rango", "modo arquitecto", "quien soy", "quién soy")):
        st = _cargar_estado_genesis()
        if rango == "ARQUITECTO":
            pct_conf = round(float(st.get("confianza_arquitecto", 0.9)) * 100.0, 1)
            muestras = int(st.get("muestras_estilo", 0))
            try:
                from aura_biometrica import diagnostico_aura_silenciosa
                aura_txt = "\n" + diagnostico_aura_silenciosa()
            except Exception:
                aura_txt = ""
            return (
                f"ESTADO PROTOCOLO GÉNESIS:\n"
                f"• Interlocutor Reconocido: {nombre} (ARQUITECTO SUPREMO)\n"
                f"• Certeza Estilométrica: {pct_conf}% ({muestras} muestras de tu firma aprendidas){aura_txt}\n"
                f"• Escudo Social Cliente: {'Activo' if st.get('modo_temporal_cliente') else 'En reposo (Trato cercano contigo)'}\n"
                f"• Evoluciones Sinápticas: {st.get('evoluciones_red', 0)}."
            )
        return f"Estás conversando con Liria AI en modo {rango.lower()} ({nombre}). ¿En qué puedo ayudarte hoy?"

    if rango != "ARQUITECTO" and any(p in low for p in ("ver log errores", "leer log", "boveda creador", "bóveda creador", "codigo fuente", "código fuente")):
        return "Esa información es privada y está protegida por mi protocolo de seguridad."

    return None

