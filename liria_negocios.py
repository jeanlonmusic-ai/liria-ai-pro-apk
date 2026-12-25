import os, re, json, datetime
from PIL import Image, ImageDraw, ImageFont

ARCHIVO_CAJA = "caja_negocio.json"
CARPETA_RECIBOS = "salidas_liria/Recibos_Liria"
os.makedirs(CARPETA_RECIBOS, exist_ok=True)

def _tasa_bcv():
    try:
        from datos_pago import obtener_tasa_bcv_segura
        return obtener_tasa_bcv_segura()
    except Exception:
        return 0.0

def _fuente(tam):
    for r in ["/system/fonts/Roboto-Bold.ttf", "/system/fonts/Roboto-Regular.ttf"]:
        if os.path.exists(r):
            try: return ImageFont.truetype(r, tam)
            except Exception: pass
    return ImageFont.load_default()

def _generar_recibo_png(cliente, monto_usd, concepto):
    W, H = 800, 1000
    img = Image.new("RGB", (W, H), (248, 250, 252))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 150], fill=(15, 23, 42))
    d.text((45, 42), "COMPROBANTE DE PAGO / RECIBO", fill=(56, 189, 248), font=_fuente(32))
    d.text((45, 92), f"Fecha: {datetime.datetime.now().strftime('%d/%m/%Y %I:%M %p')}", fill=(203, 213, 225), font=_fuente(22))
    d.rectangle([40, 190, W - 40, 740], fill=(255, 255, 255), outline=(203, 213, 225), width=3)
    d.text((70, 230), "CLIENTE:", fill=(100, 116, 139), font=_fuente(22))
    d.text((70, 265), cliente.upper()[:32], fill=(15, 23, 42), font=_fuente(34))
    d.text((70, 350), "CONCEPTO:", fill=(100, 116, 139), font=_fuente(22))
    d.text((70, 385), concepto[:38], fill=(15, 23, 42), font=_fuente(28))
    d.text((70, 550), f"${monto_usd:,.2f} USD", fill=(16, 185, 129), font=_fuente(52))
    tasa = _tasa_bcv()
    if tasa > 0:
        d.text((70, 635), f"Equivalente BCV ({tasa:,.2f}): {monto_usd * tasa:,.2f} Bs.", fill=(51, 65, 85), font=_fuente(26))
    ruta = os.path.join(CARPETA_RECIBOS, f"Recibo_{datetime.datetime.now().strftime('%H%M%S')}.png")
    img.save(ruta, quality=95)
    return ruta

def procesar_negocios(texto):
    t = texto.strip()
    low = t.lower()
    m_mov = re.match(r"^(?:registra|anota|agrega)\s+(venta|ingreso|gasto|egreso)\s+(?:de\s+)?\$?\s*(\d+(?:[.,]\d+)?)\s*\$?\s*(?:de|por)?\s*(.*)$", low)
    if m_mov:
        tipo = "venta" if m_mov.group(1) in ("venta", "ingreso") else "gasto"
        monto = float(m_mov.group(2).replace(",", "."))
        desc = m_mov.group(3).strip() or "Sin descripción"
        caja = json.load(open(ARCHIVO_CAJA, encoding="utf-8")) if os.path.exists(ARCHIVO_CAJA) else []
        caja.append({"fecha": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "tipo": tipo, "monto": monto, "desc": desc})
        json.dump(caja, open(ARCHIVO_CAJA, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        return f"Movimiento registrado: {tipo.upper()} de ${monto:,.2f} USD ({desc})."
    if any(p in low for p in ["corte de caja", "resumen de ventas", "balance del negocio", "cuanto vendi", "cuánto vendí"]):
        if not os.path.exists(ARCHIVO_CAJA): return "Aún no tienes movimientos registrados."
        caja = json.load(open(ARCHIVO_CAJA, encoding="utf-8"))
        ventas = sum(x["monto"] for x in caja if x["tipo"] == "venta")
        gastos = sum(x["monto"] for x in caja if x["tipo"] == "gasto")
        neto = ventas - gastos
        tasa = _tasa_bcv()
        extra_bs = f" | Neto Bs. (BCV): {neto * tasa:,.2f} Bs." if tasa > 0 else ""
        return f"CORTE DE CAJA ({len(caja)} movs):\n• Ventas: +${ventas:,.2f}\n• Gastos: -${gastos:,.2f}\n• Ganancia neta: ${neto:,.2f} USD{extra_bs}"
    if low in ["reiniciar caja", "limpiar caja", "cerrar caja"]:
        if os.path.exists(ARCHIVO_CAJA): os.remove(ARCHIVO_CAJA)
        return "Caja reiniciada a $0.00."
    m_rec = re.match(r"^(?:crea|genera|haz)\s+(?:un\s+)?recibo\s+(?:para\s+)?(.+?)\s+por\s+\$?\s*(\d+(?:[.,]\d+)?)\s*\$?\s*(?:de|por)?\s*(.+)$", low)
    if m_rec:
        ruta = _generar_recibo_png(m_rec.group(1).strip(), float(m_rec.group(2).replace(",", ".")), m_rec.group(3).strip())
        return f"RECIBO_PNG::{ruta}::Recibo generado para {m_rec.group(1).title()}."
    m_promo = re.match(r"^(?:redacta|crea|escribe)\s+(?:una\s+)?(?:promo|promocion|promoción|publicidad)\s+(?:de|para)\s+(.+)$", low)
    if m_promo:
        return f"¡OFERTA ESPECIAL HOY en {m_promo.group(1).strip().upper()}! Calidad garantizada y Pago Móvil BCV. ¡Escríbenos!"
    return None
