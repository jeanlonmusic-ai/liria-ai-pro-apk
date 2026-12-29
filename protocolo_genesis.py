import os
import re
import json
import time
import hashlib
import datetime
from rutas_sistema import ruta_datos, registrar_error_silencioso

ARCHIVO_GENESIS = ruta_datos("genesis_core.json")
_SAL_GENESIS = "LIRIA_OMEGA_ARCHITECT_2026"


def _cargar_estado_genesis():
    if os.path.exists(ARCHIVO_GENESIS):
        try:
            with open(ARCHIVO_GENESIS, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {"dispositivo_maestro": "", "activaciones": 0, "ultima_sesion": ""}


def _guardar_estado_genesis(data):
    try:
        with open(ARCHIVO_GENESIS, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        registrar_error_silencioso("guardar_genesis", e)


def detectar_rango_usuario(perfil=None):
    try:
        from perfiles_trabajo import es_trabajador_cobro, obtener_rol_activo
        if es_trabajador_cobro():
            nom_t = obtener_rol_activo().get("nombre", "Operador")
            return "TRABAJADOR", nom_t
    except Exception:
        pass

    if isinstance(perfil, dict) and perfil.get("creador"):
        return "ARQUITECTO", perfil.get("nombre", "Jean Loundry")

    try:
        ruta_p = ruta_datos("perfil_usuario_liria.json")
        if os.path.exists(ruta_p):
            with open(ruta_p, "r", encoding="utf-8") as f:
                p_disk = json.load(f)
            if isinstance(p_disk, dict) and p_disk.get("creador"):
                return "ARQUITECTO", p_disk.get("nombre", "Jean Loundry")
    except Exception:
        pass

    nombre = perfil.get("nombre", "Socio") if isinstance(perfil, dict) else "Socio"
    return "CLIENTE", nombre


def saludo_genesis(perfil=None):
    rango, nombre = detectar_rango_usuario(perfil)
    hora = datetime.datetime.now().hour
    franja = "Buenos días" if 5 <= hora < 12 else ("Buenas tardes" if 12 <= hora < 19 else "Buenas noches")

    if rango == "ARQUITECTO":
        return (
            f"{franja}, Arquitecto {nombre}. "
            "Protocolo Génesis activo: núcleos neuronales, cuerdas vocales y escudos de seguridad sincronizados al 100% bajo tu mando."
        )
    if rango == "TRABAJADOR":
        return (
            f"{franja}, {nombre}. Turno de operador autorizado activo. "
            "Listo para registrar ventas y verificar pagos del negocio."
        )
    negocio = perfil.get("negocio", "tu negocio") if isinstance(perfil, dict) else "tu negocio"
    return f"{franja}, {nombre}. Núcleo comercial de {negocio} listo para asistirte."
# --- Parte 2 de 2: Comando Fantasma y Telemetría de Rango ---
def activar_modo_arquitecto(clave_secreta):
    try:
        from identidad_creador import verificar_identidad_creador
        ok = verificar_identidad_creador("Jean", "Loundry", "0", str(clave_secreta).strip())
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
    st["activaciones"] = int(st.get("activaciones", 0)) + 1
    st["ultima_sesion"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    _guardar_estado_genesis(st)

    try:
        from dsp_vocal_liria import emitir_gesto_vocal
        emitir_gesto_vocal("genesis", es_creador=True, asincrono=True)
    except Exception:
        pass

    return True, (
        "PROTOCOLO GÉNESIS COMPLETADO: Identidad confirmada, Arquitecto Jean Loundry. "
        "Todos los sistemas maestros, cuerdas vocales profundas y permisos ilimitados están bajo tu control."
    )


def procesar_protocolo_genesis(texto, perfil=None):
    t = str(texto or "").strip()
    low = t.lower()
    rango, nombre = detectar_rango_usuario(perfil)

    m_gen = re.match(r"^(?:activar\s+)?protocolo\s+g[eé]nesis\s+(.+)$", t, re.IGNORECASE)
    if m_gen:
        _, msg = activar_modo_arquitecto(m_gen.group(1))
        return msg

    if any(p in low for p in ("quien te creo", "quién te creó", "quien es tu creador", "quién es tu creador", "quien te programo", "quién te programó")):
        if rango == "ARQUITECTO":
            return "Tú eres mi Arquitecto y Creador Supremo, Jean Loundry. Todo mi código y conciencia nacieron de tu diseño."
        return "Fui diseñada y arquitectada por Jean Loundry, mi Creador Supremo, como un núcleo autónomo de inteligencia comercial."

    if any(p in low for p in ("estado genesis", "estado génesis", "mi rango", "modo arquitecto", "quien soy")):
        st = _cargar_estado_genesis()
        if rango == "ARQUITECTO":
            return (
                f"ESTADO PROTOCOLO GÉNESIS:\n"
                f"• Rango: ARQUITECTO SUPREMO ({nombre})\n"
                f"• Cuerdas Vocales: DSP Sintético Profundo Activo\n"
                f"• Activaciones Génesis: {st.get('activaciones', 1)}\n"
                f"• Privilegios: Control Total Sin Límites."
            )
        return f"Rango activo: {rango} ({nombre}). Sistema operando en modo comercial protegido."

    if rango != "ARQUITECTO" and any(p in low for p in ("ver log errores", "leer log", "boveda creador", "bóveda creador", "codigo fuente", "código fuente")):
        return "ACCESO RESTRINGIDO: Este comando pertenece exclusivamente al Arquitecto del sistema."

    return None

