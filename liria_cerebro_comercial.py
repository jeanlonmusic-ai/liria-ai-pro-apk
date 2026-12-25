import os, re, json, datetime
from PIL import Image, ImageDraw, ImageFont
from datos_pago import obtener_tasa_bcv_segura as _tasa_bcv

OUT_DASH = "salidas_liria/Dashboard_Liria"
os.makedirs(OUT_DASH, exist_ok=True)

def _fuente(tam, bold=True):
    rutas = ["/system/fonts/Roboto-Bold.ttf" if bold else "/system/fonts/Roboto-Regular.ttf", "/system/fonts/DroidSans-Bold.ttf", "/system/fonts/Roboto-Regular.ttf"]
    for r in rutas:
        if os.path.exists(r):
            try: return ImageFont.truetype(r, tam)
            except Exception: pass
    return ImageFont.load_default()

def _leer_metricas_reales():
    ventas, gastos = 0.0, 0.0
    if os.path.exists("caja_negocio.json"):
        try:
            caja = json.load(open("caja_negocio.json", encoding="utf-8"))
            ventas = sum(x["monto"] for x in caja if x["tipo"] == "venta")
            gastos = sum(x["monto"] for x in caja if x["tipo"] == "gasto")
        except Exception: pass
    fiados_tot, inv_valor, stock_bajo = 0.0, 0.0, 0
    if os.path.exists("empresa_30x_db.json"):
        try:
            db = json.load(open("empresa_30x_db.json", encoding="utf-8"))
            fiados_tot = sum(v.get("deuda", 0.0) for v in db.get("fiados", {}).values())
            inv = db.get("inventario", {})
            inv_valor = sum(v.get("precio", 0.0) * v.get("stock", 0) for v in inv.values())
            stock_bajo = sum(1 for v in inv.values() if v.get("stock", 0) <= 3)
        except Exception: pass
    mesas_act, deliv_act = 0, 0
    if os.path.exists("restaurante_30x_db.json"):
        try:
            dbr = json.load(open("restaurante_30x_db.json", encoding="utf-8"))
            mesas_act = sum(1 for v in dbr.get("mesas", {}).values() if v)
            deliv_act = sum(1 for d in dbr.get("deliveries", []) if d.get("estado") == "En ruta")
        except Exception: pass
    return {"ventas": ventas, "gastos": gastos, "neto": ventas - gastos, "fiados": fiados_tot, "inv_valor": inv_valor, "stock_bajo": stock_bajo, "mesas": mesas_act, "deliveries": deliv_act}

def generar_dashboard_hd():
    m = _leer_metricas_reales()
    tasa = _tasa_bcv()
    W, H = 1080, 1480
    img = Image.new("RGB", (W, H), (10, 15, 28))
    d = ImageDraw.Draw(img)
    d.rectangle([28, 28, W - 28, H - 28], outline=(0, 240, 255), width=5)
    d.rectangle([28, 28, W - 28, 185], fill=(17, 24, 39))
    d.text((60, 55), "DASHBOARD EJECUTIVO • LIRIA AI PRO", fill=(0, 240, 255), font=_fuente(38))
    bcv_str = f"Tasa BCV Hoy: {tasa:,.2f} Bs./$" if tasa > 0 else "Modo Offline Activo"
    d.text((60, 115), f"{datetime.datetime.now().strftime('%d/%m/%Y %I:%M %p')}  |  {bcv_str}", fill=(148, 163, 184), font=_fuente(25, bold=False))
    d.rounded_rectangle([60, 220, W - 60, 465], radius=28, fill=(16, 42, 46), outline=(16, 185, 129), width=4)
    d.text((95, 248), "GANANCIA NETA EN CAJA HOY", fill=(110, 231, 183), font=_fuente(28))
    d.text((95, 298), f"${m['neto']:,.2f} USD", fill=(255, 255, 255), font=_fuente(82))
    if tasa > 0:
        d.text((95, 400), f"Equivalente en Bolívares: {m['neto'] * tasa:,.2f} Bs.", fill=(52, 211, 153), font=_fuente(30))
    tarjetas = [
        ("VENTAS BRUTAS", f"${m['ventas']:,.2f}", (56, 189, 248)),
        ("GASTOS / SALIDAS", f"${m['gastos']:,.2f}", (248, 113, 113)),
        ("POR COBRAR (FIADOS)", f"${m['fiados']:,.2f}", (251, 191, 36)),
        ("VALOR INVENTARIO", f"${m['inv_valor']:,.2f}", (167, 139, 250)),
        ("MESAS / DELIVERIES", f"{m['mesas']} M  |  {m['deliveries']} D", (45, 212, 191)),
        ("ALERTAS STOCK BAJO", f"{m['stock_bajo']} productos", (251, 146, 60) if m['stock_bajo'] > 0 else (52, 211, 153))
    ]
    for idx, (tit, val, col) in enumerate(tarjetas):
        x1, y1 = 60 + (idx % 2) * 490, 505 + (idx // 2) * 255
        d.rounded_rectangle([x1, y1, x1 + 470, y1 + 230], radius=24, fill=(19, 28, 48), outline=(45, 65, 105), width=2)
        d.text((x1 + 28, y1 + 28), tit, fill=(148, 163, 184), font=_fuente(24))
        d.text((x1 + 28, y1 + 92), val, fill=col, font=_fuente(48))
    ruta = os.path.join(OUT_DASH, f"Dashboard_Pro_{datetime.datetime.now().strftime('%H%M%S')}.png")
    img.save(ruta, quality=95)
    return ruta, m

def procesar_cerebro_comercial(texto):
    low = texto.strip().lower()
    if any(p in low for p in ["panel negocio", "dashboard", "estado del negocio", "metricas", "métricas", "resumen ejecutivo"]):
        ruta, m = generar_dashboard_hd()
        return f"IMG_BIZ::{ruta}::DASHBOARD EJECUTIVO: Neto ${m['neto']:,.2f} USD | Ventas ${m['ventas']:,.2f} | Fiados ${m['fiados']:,.2f}."
    m_bolos = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:dolares|dólares|usd|\$|verdes)\s*(?:a|en)\s*(?:bolos|bolivares|bolívares|bs|bcv)", low)
    if m_bolos:
        from liria_utilidades_pro import procesar_utilidades_pro
        return procesar_utilidades_pro(f"{m_bolos.group(1)} dolares a bolivares")
    m_ingreso_nat = re.match(r"^(?:me\s+pagaron|cobre|cobré|entró|entro|vendi|vendí)\s+\$?\s*(\d+(?:[.,]\d+)?)\s*\$?\s*(?:de|por)?\s*(.*)$", low)
    if m_ingreso_nat:
        from liria_negocios import procesar_negocios
        return procesar_negocios(f"registra venta {m_ingreso_nat.group(1)}$ {m_ingreso_nat.group(2).strip() or 'Venta directa'}")
    m_gasto_nat = re.match(r"^(?:gaste|gasté|pague|pagué|compre|compré)\s+\$?\s*(\d+(?:[.,]\d+)?)\s*\$?\s*(?:de|en|por)?\s*(.*)$", low)
    if m_gasto_nat:
        from liria_negocios import procesar_negocios
        return procesar_negocios(f"registra gasto {m_gasto_nat.group(1)}$ {m_gasto_nat.group(2).strip() or 'Gasto operativo'}")
    if any(p in low for p in ["cuanto llevo hoy", "cuánto llevo hoy", "cuanto he vendido", "como va la caja"]):
        from liria_negocios import procesar_negocios
        return procesar_negocios("corte de caja")
    return None
