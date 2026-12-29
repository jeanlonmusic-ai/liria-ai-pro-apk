import os, re, json, hmac, hashlib, datetime, urllib.parse, webbrowser
from rutas_sistema import ruta_datos

ARCHIVO_PERFILES = ruta_datos("perfiles_equipo_liria.json")
ARCHIVO_PASE_TRAB = ruta_datos("pase_trabajador_activo.json")
_SECRETO_TRAB = b"LIRIA_TRABAJADOR_JEAN_LOUNDRY_2026_CONTROL_TOTAL"

def _hash_pin(pin):
    return hashlib.sha256(f"LIRIA_PIN_{str(pin).strip()}".encode()).hexdigest()[:16]

def _cargar_perfiles():
    if os.path.exists(ARCHIVO_PERFILES):
        try:
            with open(ARCHIVO_PERFILES, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {
        "activo": {"nombre": "Dueño", "rol": "dueno"},
        "pin_dueno": _hash_pin("1000"),
        "trabajadores": {},
        "expulsados": [],
        "bitacora_turnos": []
    }

def _guardar_perfiles(d):
    with open(ARCHIVO_PERFILES, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)

def obtener_rol_activo():
    if os.path.exists(ARCHIVO_PASE_TRAB):
        try:
            with open(ARCHIVO_PASE_TRAB, "r", encoding="utf-8") as f:
                pt = json.load(f)
            return {"nombre": pt.get("nombre", "Trabajador"), "rol": "cobrador"}
        except Exception:
            pass
    return _cargar_perfiles().get("activo", {"nombre": "Dueño", "rol": "dueno"})

def es_trabajador_cobro():
    return obtener_rol_activo().get("rol") == "cobrador"

def generar_acceso_trabajador_remoto(nombre, id_dispositivo, tel_whatsapp=""):
    nom = re.sub(r"[^a-zA-Z0-9]", "", nombre.strip().upper())[:12] or "EMPLEADO"
    id_dev = id_dispositivo.strip().upper()
    vence = (datetime.date.today() + datetime.timedelta(days=7)).strftime("%Y%m%d")
    firma = hmac.new(_SECRETO_TRAB, f"ALTA:{nom}:{id_dev}:{vence}".encode(), hashlib.sha256).hexdigest()[:8].upper()
    clave = f"LIRIA-TRAB-{nom}-{vence}-{firma}"

    d = _cargar_perfiles()
    d["trabajadores"][nom.lower()] = {
        "nombre": nom.title(),
        "id_dispositivo": id_dev,
        "rol": "cobrador",
        "estado": "ACTIVO",
        "vence_ciclo": vence,
        "telefono": tel_whatsapp
    }
    _guardar_perfiles(d)

    if tel_whatsapp:
        tel = re.sub(r"\D", "", str(tel_whatsapp))
        if tel.startswith("0"): tel = "58" + tel[1:]
        msg = f"Hola {nom.title()}, aquí tienes tu acceso gratuito de *Trabajador Autorizado* en *Liria AI 1000x PRO*:\n\n🔑 *Clave:* `{clave}`\n📱 *ID:* {id_dev}\n\nPégala en tu app para entrar a trabajar."
        try:
            webbrowser.open("https://" + f"wa.me/{tel}?text={urllib.parse.quote(msg)}")
        except Exception:
            pass

    return f"TRABAJADOR AUTORIZADO (ACCESO GRATIS ACTIVO):\n• Empleado: {nom.title()}\n• ID Dispositivo: {id_dev}\n• Clave de Trabajo: {clave}\n(Control de seguridad activo: requiere tu confirmación cada 7 días o puedes expulsarlo cuando quieras)."

def expulsar_trabajador_sistema(nombre_o_id):
    d = _cargar_perfiles()
    busq = nombre_o_id.strip().lower()
    objetivo = None
    for k, info in list(d["trabajadores"].items()):
        if busq in k or busq == info.get("id_dispositivo", "").lower():
            objetivo = info
            del d["trabajadores"][k]
            break

    id_dev = objetivo["id_dispositivo"] if objetivo else nombre_o_id.strip().upper()
    nom = objetivo["nombre"] if objetivo else "TRABAJADOR"
    firma_baja = hmac.new(_SECRETO_TRAB, f"BAJA:{id_dev}".encode(), hashlib.sha256).hexdigest()[:8].upper()
    codigo_baja = f"LIRIA-BAJA-{id_dev}-{firma_baja}"

    d.setdefault("expulsados", []).append({
        "nombre": nom,
        "id_dispositivo": id_dev,
        "fecha_expulsion": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "codigo_revocacion": codigo_baja
    })
    _guardar_perfiles(d)

    if os.path.exists(ARCHIVO_PASE_TRAB):
        try:
            os.remove(ARCHIVO_PASE_TRAB)
        except Exception:
            pass

    return (
        f"TRABAJADOR EXPULSADO DEL SISTEMA:\n"
        f"• Nombre: {nom} ({id_dev})\n"
        f"• Estado: REMOVIDO DE TU EQUIPO.\n"
        f"• Código de Bloqueo Remoto: {codigo_baja}"
    )

def activar_o_revocar_pase_trabajador(texto_clave, id_dispositivo):
    clave = texto_clave.strip().upper()
    id_dev = id_dispositivo.strip().upper()

    m_baja = re.match(r"^LIRIA-BAJA-([A-Z0-9_-]+)-([A-F0-9]{8})$", clave)
    if m_baja:
        id_obj, firma = m_baja.group(1), m_baja.group(2)
        esp = hmac.new(_SECRETO_TRAB, f"BAJA:{id_obj}".encode(), hashlib.sha256).hexdigest()[:8].upper()
        if hmac.compare_digest(firma, esp) and id_obj == id_dev:
            if os.path.exists(ARCHIVO_PASE_TRAB):
                os.remove(ARCHIVO_PASE_TRAB)
            return True, "ACCESO DE TRABAJADOR REVOCADO: Has sido dado de baja por el Creador."

    m_alta = re.match(r"^LIRIA-TRAB-([A-Z0-9]+)-(\d{8})-([A-F0-9]{8})$", clave)
    if m_alta:
        nom, vence_str, firma = m_alta.group(1), m_alta.group(2), m_alta.group(3)
        esp = hmac.new(_SECRETO_TRAB, f"ALTA:{nom}:{id_dev}:{vence_str}".encode(), hashlib.sha256).hexdigest()[:8].upper()
        if not hmac.compare_digest(firma, esp):
            return False, "Esta llave de trabajador no corresponde a este teléfono."
        fecha_v = datetime.datetime.strptime(vence_str, "%Y%m%d").date()
        if datetime.date.today() > fecha_v:
            return False, "Este pase de trabajador venció. Solicita renovación al Creador."
        with open(ARCHIVO_PASE_TRAB, "w", encoding="utf-8") as f:
            json.dump({
                "nombre": nom.title(),
                "id_dispositivo": id_dev,
                "vence": fecha_v.isoformat(),
                "ultimo_dia": datetime.date.today().isoformat()
            }, f, indent=2)
        return True, f"¡BIENVENIDO AL EQUIPO, {nom.title()}! Acceso activo hasta {fecha_v.isoformat()}."

    return False, ""

def verificar_pase_trabajador_vigente():
    if not os.path.exists(ARCHIVO_PASE_TRAB):
        return False, ""
    try:
        with open(ARCHIVO_PASE_TRAB, "r", encoding="utf-8") as f:
            d = json.load(f)
        vence = datetime.datetime.strptime(d["vence"], "%Y-%m-%d").date()
        ultimo = datetime.datetime.strptime(d.get("ultimo_dia", d["vence"]), "%Y-%m-%d").date()
        hoy = datetime.date.today()
        if hoy < ultimo or hoy > vence:
            os.remove(ARCHIVO_PASE_TRAB)
            return False, "Tu turno de acceso gratuito como trabajador ha finalizado."
        d["ultimo_dia"] = hoy.isoformat()
        with open(ARCHIVO_PASE_TRAB, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=2)
        return True, f"Trabajador Activo: {d['nombre']} (Válido hasta {vence.isoformat()})"
    except Exception:
        return False, ""

def procesar_perfiles_trabajo(texto, id_dispositivo=""):
    low = texto.lower().strip()
    m_cod = re.search(r"(LIRIA-(?:TRAB|BAJA)-[A-Z0-9_-]+-[A-F0-9]{8})", texto, re.IGNORECASE)
    if m_cod:
        _, msg = activar_o_revocar_pase_trabajador(m_cod.group(1), id_dispositivo)
        if msg: return msg

    m_aut = re.search(r"autorizar\s+(?:trabajador|cobrador|empleado)\s+([a-zA-Z0-9_]+)\s+([a-zA-Z0-9_-]+)(?:\s+(\+?\d{10,15}))?", texto, re.IGNORECASE)
    if m_aut:
        if es_trabajador_cobro(): return "ACCESO DENEGADO: Solo el Creador puede autorizar trabajadores."
        return generar_acceso_trabajador_remoto(m_aut.group(1), m_aut.group(2), m_aut.group(3) or "")

    m_exp = re.search(r"(?:expulsar|eliminar|despedir|revocar)\s+(?:trabajador|cobrador|empleado)\s+([a-zA-Z0-9_-]+)", texto, re.IGNORECASE)
    if m_exp:
        if es_trabajador_cobro(): return "ACCESO DENEGADO: Un trabajador no puede expulsar personal."
        return expulsar_trabajador_sistema(m_exp.group(1))

    if any(p in low for p in ["gestionar trabajadores", "lista trabajadores", "mis trabajadores", "expulsar trabajador"]):
        if es_trabajador_cobro(): return f"ESTÁS EN MODO TRABAJADOR ({obtener_rol_activo().get('nombre')})."
        trabs = _cargar_perfiles().get("trabajadores", {})
        if not trabs: return "PANEL DE TRABAJADORES: Sin empleados activos. Usa: autorizar trabajador NOMBRE ID_TELEFONO"
        lineas = [f"• {v['nombre']} | ID: {v['id_dispositivo']} | Vence: {v['vence_ciclo']}" for v in trabs.values()]
        return "TRABAJADORES ACTIVOS:\n" + "\n".join(lineas)

    if es_trabajador_cobro():
        prohibidos = ["borrar venta", "eliminar venta", "eliminar producto", "borrar inventario", "crear pase promo", "activar cliente", "boveda creador", "cambiar datos pago"]
        if any(p in low for p in prohibidos): return "ACCIÓN BLOQUEADA PARA TRABAJADOR."
    return None

