import os, re, json, hmac, hashlib, datetime, urllib.parse, webbrowser
from rutas_sistema import ruta_datos

_SECRETO_PROMO = b"LIRIA_PROMO_JEAN_LOUNDRY_2026_VIP_INFLUENCER"
ARCHIVO_PASE = ruta_datos("pase_promo_activo.json")

def generar_clave_promo(id_dispositivo, dias=7):
    id_limpio = id_dispositivo.strip().upper()
    vence = (datetime.date.today() + datetime.timedelta(days=int(dias))).strftime("%Y%m%d")
    base = f"{id_limpio}:{vence}".encode("utf-8")
    firma = hmac.new(_SECRETO_PROMO, base, hashlib.sha256).hexdigest()[:8].upper()
    return f"LIRIA-PROMO-{vence}-{firma}"

def validar_y_activar_pase(clave_ingresada, id_dispositivo):
    clave = clave_ingresada.strip().upper()
    m = re.match(r"^LIRIA-PROMO-(\d{8})-([A-F0-9]{8})$", clave)
    if not m:
        return False, "Formato de pase promo inválido."
    vence_str, firma_recibida = m.group(1), m.group(2)
    id_limpio = id_dispositivo.strip().upper()
    firma_esp = hmac.new(_SECRETO_PROMO, f"{id_limpio}:{vence_str}".encode("utf-8"), hashlib.sha256).hexdigest()[:8].upper()
    if not hmac.compare_digest(firma_recibida, firma_esp):
        return False, "Este pase promo pertenece a otro teléfono."
    fecha_vence = datetime.datetime.strptime(vence_str, "%Y%m%d").date()
    hoy = datetime.date.today()
    if hoy > fecha_vence:
        return False, f"Este pase promo venció el {fecha_vence.isoformat()}."
    datos = {"tipo": "PROMO_VIP", "clave": clave, "vence": fecha_vence.isoformat(), "ultimo_chequeo": hoy.isoformat()}
    with open(ARCHIVO_PASE, "w", encoding="utf-8") as f:
        json.dump(datos, f, indent=2)
    dias_rest = (fecha_vence - hoy).days
    return True, f"¡PASE PROMO VIP ACTIVADO! Acceso completo por {dias_rest} día(s) (hasta {fecha_vence.isoformat()})."

def verificar_pase_promo_vigente():
    if not os.path.exists(ARCHIVO_PASE):
        return False, ""
    try:
        with open(ARCHIVO_PASE, "r", encoding="utf-8") as f:
            d = json.load(f)
        fecha_vence = datetime.datetime.strptime(d["vence"], "%Y-%m-%d").date()
        ultimo = datetime.datetime.strptime(d.get("ultimo_chequeo", d["vence"]), "%Y-%m-%d").date()
        hoy = datetime.date.today()
        if hoy < ultimo:
            os.remove(ARCHIVO_PASE)
            return False, "Reloj alterado. Pase cancelado."
        if hoy > fecha_vence:
            os.remove(ARCHIVO_PASE)
            return False, "Tu prueba promocional finalizó."
        d["ultimo_chequeo"] = hoy.isoformat()
        with open(ARCHIVO_PASE, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=2)
        return True, f"Pase Promo VIP activo ({(fecha_vence - hoy).days} días restantes)."
    except Exception:
        return False, ""

def generar_y_enviar_whatsapp(id_cliente, telefono_cliente, tipo="PRO", dias=365):
    id_limpio = id_cliente.strip().upper()
    tel = re.sub(r"\D", "", str(telefono_cliente))
    if tel.startswith("0"): tel = "58" + tel[1:]
    elif not tel.startswith("58") and len(tel) == 10: tel = "58" + tel
    if tipo == "PROMO":
        clave = generar_clave_promo(id_limpio, dias)
        detalle = f"Pase Promocional VIP por {dias} días"
    else:
        try:
            import licencias
            clave = licencias.generar_clave_para_cliente(id_limpio)
        except Exception:
            clave = generar_clave_promo(id_limpio, 3650)
        detalle = "Licencia Oficial PRO Activada"
    mensaje = (
        f"¡Hola! Tu pago ha sido verificado.\n"
        f"Aquí tienes tu *{detalle}* de *Liria AI 1000x PRO*:\n\n"
        f"🔑 *Clave:* `{clave}`\n📱 *ID Vinculado:* {id_limpio}\n\n"
        f"Pégala en tu aplicación para desbloquear todas las funciones."
    )
    try:
        webbrowser.open("https://" + f"wa.me/{tel}?text={urllib.parse.quote(mensaje)}")
    except Exception:
        pass
    return f"CLAVE GENERADA Y ENVIANDO A WHATSAPP ({tel}):\n• Clave: {clave}"

def procesar_comandos_promo(texto, id_dispositivo=""):
    m_auto = re.search(r"activar\s+(cliente|promo)\s+([a-zA-Z0-9_-]+)\s+(\+?\d{10,15})(?:\s+(\d+))?", texto, re.IGNORECASE)
    if m_auto:
        modo = "PROMO" if m_auto.group(1).lower() == "promo" else "PRO"
        dias = int(m_auto.group(4) or (7 if modo == "PROMO" else 365))
        return generar_y_enviar_whatsapp(m_auto.group(2), m_auto.group(3), modo, dias)
    low = texto.lower().strip()
    m_gen = re.search(r"crear\s+pase\s+promo\s+([a-zA-Z0-9_-]+)(?:\s+(\d+))?", texto, re.IGNORECASE)
    if m_gen:
        id_cli, dias = m_gen.group(1), int(m_gen.group(2) or 7)
        return f"PASE PROMO ({dias} DÍAS) PARA {id_cli.upper()}:\n{generar_clave_promo(id_cli, dias)}"
    m_act = re.search(r"(LIRIA-PROMO-\d{8}-[A-Fa-f0-9]{8})", texto, re.IGNORECASE)
    if m_act:
        _, msg = validar_y_activar_pase(m_act.group(1), id_dispositivo)
        return msg
    if "estado pase" in low or "mi pase" in low:
        ok, msg = verificar_pase_promo_vigente()
        return msg if ok else "No tienes un pase promocional activo."
    return None
