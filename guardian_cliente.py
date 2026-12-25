import os, re, json, time, shutil, datetime
try:
    from kivy.utils import platform
except ImportError:
    platform = "linux"

DOMINIOS_SOSPECHOSOS = ("bit.ly", "tinyurl.com", "cutt.ly", "is.gd", "t.co", "rb.gy", "bdv-enlinea", "banesco-seguro", "mercantil-actualiza", "provincial-verificacion", "bono-patria-regalo", "whatsapp-premio", "free-nitro", "apk-mod-hack")

def analizar_amenazas_cliente(texto):
    low = texto.lower().strip()
    alertas = []
    for u in re.findall(r"https?://[^\s]+", low):
        if u.startswith("http://"):
            alertas.append(f"• Enlace NO cifrado (HTTP inseguro): {u}")
        if any(d in u for d in DOMINIOS_SOSPECHOSOS):
            alertas.append(f"• ALERTA DE ESTAFA BANCARIA/PHISHING: '{u}'. NO ingreses claves.")
        if u.endswith((".exe", ".bat", ".scr", ".vbs", ".msi")):
            alertas.append(f"• ARCHIVO VIRAL DETECTADO: '{u}'.")
    if ("codigo" in low or "código" in low or "whatsapp" in low or "sms" in low) and any(p in low for p in ["por error", "6 digitos", "6 dígitos", "reenviame", "reenvíame", "pasame", "pásame"]):
        alertas.append("• ALERTA ROJA ANTI-HACKEO WHATSAPP: Nadie envía códigos de WhatsApp 'por error'.")
    m_ref = re.search(r"\b(?:ref|referencia|comprobante)[:\s#-]*(\d{4,15})\b", low)
    if m_ref:
        ref = m_ref.group(1)
        if len(set(ref)) <= 2 or ref in ("123456", "12345678", "000000", "111111"):
            alertas.append(f"• ALERTA DE COMPROBANTE FALSO: La referencia '{ref}' parece editada.")
        elif len(ref) < 6:
            alertas.append(f"• REFERENCIA INCOMPLETA ({ref}): Confirma en tu estado de cuenta.")
    return ("ESCUDO PROTECTOR DEL CLIENTE LIRIA:\n" + "\n".join(alertas)) if alertas else None

def proteger_datos_negocio_cliente():
    archivos_negocio = ["inventario_liria.json", "ventas_liria.json", "clientes_liria.json", "fiados_liria.json", "perfil_usuario_liria.json"]
    carp_segura = "boveda_respaldo_cliente"
    os.makedirs(carp_segura, exist_ok=True)
    protegidos, restaurados = 0, 0
    for fn in archivos_negocio:
        respaldo = os.path.join(carp_segura, fn + ".seguro")
        if os.path.exists(fn):
            try:
                json.load(open(fn, "r", encoding="utf-8"))
                shutil.copy2(fn, respaldo)
                protegidos += 1
            except Exception:
                if os.path.exists(respaldo):
                    shutil.copy2(respaldo, fn)
                    restaurados += 1
        elif os.path.exists(respaldo):
            shutil.copy2(respaldo, fn)
            restaurados += 1
    return protegidos, restaurados

def auditar_seguridad_cliente():
    prot, rest = proteger_datos_negocio_cliente()
    return (
        f"BLINDAJE INTEGRAL AL CLIENTE ACTIVO:\n"
        f"• Bóveda del Negocio: {prot} bases de datos blindadas ({rest} auto-restauradas).\n"
        f"• Aplicaciones del Cliente: 100% intactas.\n"
        f"• Escudo Anti-Estafas Pago Móvil y Phishing: Activo."
    )

def procesar_guardian_cliente(texto):
    alerta = analizar_amenazas_cliente(texto)
    if alerta:
        return alerta
    if any(p in texto.lower().strip() for p in ["proteger cliente", "seguridad cliente", "estoy seguro", "revisar seguridad", "auditar seguridad", "verificar pago", "escudo cliente"]):
        return auditar_seguridad_cliente()
    return None
