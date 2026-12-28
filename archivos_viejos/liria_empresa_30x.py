import os, re, csv, json, datetime
from PIL import Image, ImageDraw, ImageFont
from datos_pago import obtener_tasa_bcv_segura as _tasa_bcv

DB_EMP = "empresa_30x_db.json"
OUT_DIR = "salidas_liria/Negocio_Pro"
os.makedirs(OUT_DIR, exist_ok=True)

def _cargar_db():
    if os.path.exists(DB_EMP):
        try: return json.load(open(DB_EMP, encoding="utf-8"))
        except Exception: pass
    return {"inventario": {}, "fiados": {}, "clientes": {}, "citas": [], "pedidos": [], "meta_diaria": 0.0}

def _guardar_db(db):
    json.dump(db, open(DB_EMP, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

def _fuente(tam):
    for r in ["/system/fonts/Roboto-Bold.ttf", "/system/fonts/Roboto-Regular.ttf"]:
        if os.path.exists(r):
            try: return ImageFont.truetype(r, tam)
            except Exception: pass
    return ImageFont.load_default()

def _img_flyer(producto, precio_usd):
    W, H = 900, 1200
    img = Image.new("RGB", (W, H), (15, 23, 42))
    d = ImageDraw.Draw(img)
    d.rectangle([30, 30, W - 30, H - 30], outline=(245, 158, 11), width=8)
    d.rectangle([60, 80, 420, 155], fill=(239, 68, 68))
    d.text((85, 98), "OFERTA ESPECIAL", fill=(255, 255, 255), font=_fuente(34))
    d.text((60, 240), producto.upper()[:24], fill=(255, 255, 255), font=_fuente(58))
    d.rectangle([60, 460, W - 60, 740], fill=(30, 41, 59), outline=(16, 185, 129), width=4)
    d.text((95, 550), f"${precio_usd:,.2f} USD", fill=(16, 185, 129), font=_fuente(86))
    tasa = _tasa_bcv()
    if tasa > 0:
        d.text((95, 665), f"Pago Móvil BCV: {precio_usd * tasa:,.2f} Bs.", fill=(255, 255, 255), font=_fuente(32))
    ruta = os.path.join(OUT_DIR, f"Flyer_{datetime.datetime.now().strftime('%H%M%S')}.png")
    img.save(ruta, quality=95)
    return ruta

def _img_lista_precios(inv):
    W, H = 900, max(600, 260 + len(inv) * 65)
    img = Image.new("RGB", (W, H), (15, 23, 42))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 140], fill=(14, 116, 144))
    d.text((45, 42), "LISTA DE PRECIOS ACTUALIZADA", fill=(255, 255, 255), font=_fuente(38))
    tasa = _tasa_bcv()
    y = 180
    for prod, info in list(inv.items())[:18]:
        p_usd = info["precio"]
        txt_bs = f" | {p_usd * tasa:,.2f} Bs." if tasa > 0 else ""
        d.text((45, y), f"• {prod.title()[:24]}", fill=(241, 245, 249), font=_fuente(28))
        d.text((470, y), f"${p_usd:,.2f}{txt_bs}", fill=(52, 211, 153), font=_fuente(28))
        y += 60
    ruta = os.path.join(OUT_DIR, f"ListaPrecios_{datetime.datetime.now().strftime('%H%M%S')}.png")
    img.save(ruta, quality=95)
    return ruta

def procesar_empresa_30x(texto):
    t = texto.strip()
    low = t.lower()
    db = _cargar_db()

    if low in ["comandos negocio", "ayuda negocio", "funciones negocio", "menu negocio"]:
        return "SUITE EMPRESARIAL LIRIA 30x: 'agrega producto camisa costo 6$ precio 12$ stock 20', 'ver inventario', 'vende 2 camisa', 'fiado a Carlos 18$', 'ver fiados', 'abono de Carlos 10$', 'crea flyer oferta Zapatos 35$', 'crea lista de precios'."

    m_inv = re.match(r"^(?:agrega|registra|crea)\s+producto\s+(.+?)\s+costo\s+\$?\s*(\d+(?:[.,]\d+)?)\s*\$?\s+precio\s+\$?\s*(\d+(?:[.,]\d+)?)\s*\$?\s+stock\s+(\d+)$", low)
    if m_inv:
        prod = m_inv.group(1).strip()
        costo, precio, stock = float(m_inv.group(2).replace(",", ".")), float(m_inv.group(3).replace(",", ".")), int(m_inv.group(4))
        db["inventario"][prod] = {"costo": costo, "precio": precio, "stock": stock}
        _guardar_db(db)
        return f"Producto '{prod.title()}' guardado: Costo ${costo:.2f} | Venta ${precio:.2f} | Stock: {stock} uds."

    if low in ["ver inventario", "inventario", "mis productos", "catalogo productos"]:
        if not db["inventario"]: return "Inventario vacío."
        tasa = _tasa_bcv()
        lineas = [f"• {k.title()}: ${v['precio']:.2f}" + (f" ({v['precio']*tasa:,.2f} Bs.)" if tasa > 0 else "") + f" | Stock: {v['stock']}" for k, v in db["inventario"].items()]
        return "INVENTARIO ACTUAL:\n" + "\n".join(lineas)

    m_ven = re.match(r"^vende\s+(\d+)\s+(.+)$", low)
    if m_ven:
        cant, prod = int(m_ven.group(1)), m_ven.group(2).strip()
        if prod not in db["inventario"]: return f"No encontré '{prod}' en el inventario."
        item = db["inventario"][prod]
        if item["stock"] < cant: return f"Stock insuficiente: quedan {item['stock']} uds."
        item["stock"] -= cant
        total_v = cant * item["precio"]
        _guardar_db(db)
        try:
            from liria_negocios import procesar_negocios
            procesar_negocios(f"registra venta {total_v}$ {cant}x {prod}")
        except Exception: pass
        return f"Venta exitosa: {cant}x {prod.title()} por ${total_v:,.2f} USD. Stock restante: {item['stock']}."

    m_fia = re.match(r"^fiado\s+a\s+(.+?)\s+\$?\s*(\d+(?:[.,]\d+)?)\s*\$?\s*(?:por\s+)?(.*)$", low)
    if m_fia:
        cli, monto, det = m_fia.group(1).strip().title(), float(m_fia.group(2).replace(",", ".")), m_fia.group(3).strip() or "Crédito"
        db["fiados"].setdefault(cli, {"deuda": 0.0, "detalle": ""})
        db["fiados"][cli]["deuda"] += monto
        db["fiados"][cli]["detalle"] = det
        _guardar_db(db)
        return f"Fiado anotado a {cli}: +${monto:,.2f} USD. Total deuda: ${db['fiados'][cli]['deuda']:,.2f}."

    if low in ["ver fiados", "cuentas por cobrar", "quien me debe", "deudores"]:
        activos = {k: v for k, v in db["fiados"].items() if v["deuda"] > 0}
        if not activos: return "No tienes cuentas por cobrar pendientes."
        tot = sum(v["deuda"] for v in activos.values())
        return f"CUENTAS POR COBRAR (Total: ${tot:,.2f} USD):\n" + "\n".join(f"• {k}: ${v['deuda']:,.2f} ({v['detalle']})" for k, v in activos.items())

    m_abo = re.match(r"^abono\s+de\s+(.+?)\s+\$?\s*(\d+(?:[.,]\d+)?)\s*\$?$", low)
    if m_abo:
        cli, pago = m_abo.group(1).strip().title(), float(m_abo.group(2).replace(",", "."))
        if cli in db["fiados"] and db["fiados"][cli]["deuda"] > 0:
            db["fiados"][cli]["deuda"] = max(0.0, db["fiados"][cli]["deuda"] - pago)
            _guardar_db(db)
            return f"Abono registrado de {cli}: -${pago:,.2f} USD. Resta: ${db['fiados'][cli]['deuda']:,.2f}."
        return f"{cli} no tiene deuda pendiente."

    m_fly = re.match(r"^crea\s+flyer\s+oferta\s+(.+?)\s+\$?\s*(\d+(?:[.,]\d+)?)\s*\$?$", low)
    if m_fly:
        ruta = _img_flyer(m_fly.group(1).strip(), float(m_fly.group(2).replace(",", ".")))
        return f"IMG_BIZ::{ruta}::Flyer promocional creado en Descargas/Liria_AI."

    if low in ["crea lista de precios", "genera lista de precios"]:
        if not db["inventario"]: return "Agrega productos primero."
        return f"IMG_BIZ::{_img_lista_precios(db['inventario'])}::Lista de precios visual creada."

    return None
