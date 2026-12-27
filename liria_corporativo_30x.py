import os, re, json, datetime
from PIL import Image, ImageDraw, ImageFont
from datos_pago import obtener_tasa_bcv_segura as _tasa_bcv

def _ruta_base_android():
    try:
        from android.storage import app_storage_path
        return app_storage_path()
    except Exception:
        return os.path.abspath(".")

BASE_DIR = _ruta_base_android()
DB_CORP = os.path.join(BASE_DIR, "corporativo_30x_db.json")
OUT_CORP = os.path.join(BASE_DIR, "salidas_liria", "Corporativo_Pro")
os.makedirs(OUT_CORP, exist_ok=True)

def _cargar_c():
    if os.path.exists(DB_CORP):
        try:
            with open(DB_CORP, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"empleados": {}, "proveedores": {}, "metas": []}

def _guardar_c(db):
    with open(DB_CORP, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)

def _fuente(tam):
    for r in ["/system/fonts/Roboto-Bold.ttf", "/system/fonts/Roboto-Regular.ttf"]:
        if os.path.exists(r):
            try:
                return ImageFont.truetype(r, tam)
            except Exception:
                pass
    return ImageFont.load_default()

def _img_tarjeta(nombre, cargo, tel, empresa):
    W, H = 1000, 580
    img = Image.new("RGB", (W, H), (15, 23, 42))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 28, H], fill=(16, 185, 129))
    d.rectangle([28, 0, W, H], outline=(51, 65, 85), width=4)
    d.text((75, 55), empresa.upper()[:26], fill=(56, 189, 248), font=_fuente(30))
    d.text((75, 165), nombre.title()[:24], fill=(255, 255, 255), font=_fuente(56))
    d.text((75, 245), cargo.upper()[:30], fill=(16, 185, 129), font=_fuente(30))
    d.line([(75, 325), (W - 75, 325)], fill=(51, 65, 85), width=3)
    d.text((75, 365), f"Contacto Directo: {tel}", fill=(226, 232, 240), font=_fuente(30))
    d.text((75, 420), "Atención Corporativa y Pagos BCV", fill=(148, 163, 184), font=_fuente(24))
    ruta = os.path.join(OUT_CORP, f"Tarjeta_{datetime.datetime.now().strftime('%H%M%S')}.png")
    img.save(ruta, quality=95)
    return ruta

def _img_cotizacion(cliente, concepto, monto_usd):
    W, H = 900, 1150
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 175], fill=(30, 58, 138))
    d.text((55, 45), "COTIZACIÓN FORMAL", fill=(255, 255, 255), font=_fuente(46))
    d.text((55, 108), f"Fecha: {datetime.datetime.now().strftime('%d/%m/%Y')}  |  Validez: 7 días", fill=(191, 219, 254), font=_fuente(24))
    d.text((55, 225), f"PREPARADO PARA: {cliente.upper()[:30]}", fill=(15, 23, 42), font=_fuente(30))
    d.rectangle([55, 300, W - 55, 620], fill=(241, 245, 249), outline=(203, 213, 225), width=2)
    d.text((85, 335), "DESCRIPCIÓN DEL SERVICIO / PRODUCTO:", fill=(71, 85, 105), font=_fuente(24))
    d.text((85, 385), concepto[:38], fill=(15, 23, 42), font=_fuente(32))
    d.text((85, 515), f"INVERSIÓN TOTAL: ${monto_usd:,.2f} USD", fill=(22, 163, 74), font=_fuente(42))
    tasa = _tasa_bcv()
    if tasa > 0:
        d.text((85, 570), f"Total Bolívares (Tasa BCV {tasa:,.2f}): {monto_usd * tasa:,.2f} Bs.", fill=(51, 65, 85), font=_fuente(25))
    ruta = os.path.join(OUT_CORP, f"Cotizacion_{datetime.datetime.now().strftime('%H%M%S')}.png")
    img.save(ruta, quality=95)
    return ruta

def procesar_corporativo_30x(texto, perfil=None):
    low = texto.strip().lower()
    db = _cargar_c()
    if low in ["comandos corporativo", "ayuda corporativo", "funciones corporativo"]:
        return "SUITE CORPORATIVA: 'agrega empleado Ana sueldo 45$', 'ver nomina', 'pagar nomina', 'calcula margen costo 12$ venta 25$', 'crea tarjeta Juan | Gerente | 04141234567 | MiEmpresa', 'crea cotizacion para Pedro por 120$ de Mantenimiento'."
    m_emp = re.match(r"^(?:agrega|registra)\s+empleado\s+(.+?)\s+sueldo\s+\$?\s*(\d+(?:[.,]\d+)?)\s*\$?$", low)
    if m_emp:
        nom, sdo = m_emp.group(1).strip().title(), float(m_emp.group(2).replace(",", "."))
        db["empleados"][nom] = {"sueldo": sdo}
        _guardar_c(db)
        return f"Empleado '{nom}' añadido a nómina con sueldo semanal/quincenal de ${sdo:,.2f} USD."
    if low in ["ver nomina", "ver nómina", "empleados", "lista empleados"]:
        if not db["empleados"]:
            return "Nómina vacía."
        tot = sum(v["sueldo"] for v in db["empleados"].values())
        return f"NÓMINA ACTUAL (Total: ${tot:,.2f} USD):\n" + "\n".join(f"• {k}: ${v['sueldo']:,.2f}" for k, v in db["empleados"].items())
    if low in ["pagar nomina", "pagar nómina", "liquida nomina"]:
        if not db["empleados"]:
            return "No hay empleados registrados."
        tot = sum(v["sueldo"] for v in db["empleados"].values())
        try:
            from liria_negocios import procesar_negocios
            procesar_negocios(f"registra gasto {tot}$ Pago de Nómina ({len(db['empleados'])} emp.)")
        except Exception:
            pass
        return f"Nómina pagada (${tot:,.2f} USD descontados de caja)."
    m_mar = re.match(r"^calcula\s+margen\s+costo\s+\$?\s*(\d+(?:[.,]\d+)?)\s*\$?\s+venta\s+\$?\s*(\d+(?:[.,]\d+)?)\s*\$?$", low)
    if m_mar:
        c, v = float(m_mar.group(1).replace(",", ".")), float(m_mar.group(2).replace(",", "."))
        gan = v - c
        pct = (gan / v * 100) if v > 0 else 0
        return f"ANÁLISIS DE RENTABILIDAD:\n• Costo: ${c:,.2f} | Venta: ${v:,.2f}\n• Ganancia neta: ${gan:,.2f} USD | Margen real: {pct:.1f}%"
    m_tar = re.match(r"^crea\s+tarjeta\s+([^|]+)\|([^|]+)\|([^|]+)\|(.+)$", texto.strip(), re.IGNORECASE)
    if m_tar:
        ruta = _img_tarjeta(m_tar.group(1).strip(), m_tar.group(2).strip(), m_tar.group(3).strip(), m_tar.group(4).strip())
        return f"IMG_BIZ::{ruta}::Tarjeta de presentación corporativa lista."
    m_cot = re.match(r"^crea\s+cotizaci[oó]n\s+para\s+(.+?)\s+por\s+\$?\s*(\d+(?:[.,]\d+)?)\s*\$?\s+de\s+(.+)$", low)
    if m_cot:
        ruta = _img_cotizacion(m_cot.group(1).strip(), m_cot.group(3).strip(), float(m_cot.group(2).replace(",", ".")))
        return f"IMG_BIZ::{ruta}::Cotización formal generada para {m_cot.group(1).title()}."
    return None

procesar_corporativo_pro = procesar_corporativo_30x
