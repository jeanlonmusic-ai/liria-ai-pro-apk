import os, re, json, datetime
from PIL import Image, ImageDraw, ImageFont
from datos_pago import obtener_tasa_bcv_segura as _tasa_bcv

DB_REST = "restaurante_30x_db.json"
OUT_REST = "salidas_liria/Restaurante_Pro"
os.makedirs(OUT_REST, exist_ok=True)

def _cargar_r():
    if os.path.exists(DB_REST):
        try: return json.load(open(DB_REST, encoding="utf-8"))
        except Exception: pass
    return {"menu": {}, "mesas": {}, "deliveries": [], "insumos": {}}

def _guardar_r(db):
    json.dump(db, open(DB_REST, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

def _fuente(tam):
    for r in ["/system/fonts/Roboto-Bold.ttf", "/system/fonts/Roboto-Regular.ttf"]:
        if os.path.exists(r):
            try: return ImageFont.truetype(r, tam)
            except Exception: pass
    return ImageFont.load_default()

def _img_menu_dia(menu):
    W, H = 950, max(700, 320 + len(menu) * 75)
    img = Image.new("RGB", (W, H), (24, 18, 16))
    d = ImageDraw.Draw(img)
    d.rectangle([25, 25, W - 25, H - 25], outline=(245, 158, 11), width=6)
    d.rectangle([25, 25, W - 25, 175], fill=(185, 28, 28))
    d.text((60, 55), "MENÚ DEL DÍA • CARTA DIGITAL", fill=(255, 255, 255), font=_fuente(42))
    tasa = _tasa_bcv()
    y = 220
    for plato, info in list(menu.items())[:16]:
        if not info.get("disponible", True): continue
        p = info["precio"]
        bs = f" | {p * tasa:,.2f} Bs." if tasa > 0 else ""
        d.text((60, y), f"• {plato.title()[:26]}", fill=(255, 255, 255), font=_fuente(32))
        d.text((520, y), f"${p:,.2f}{bs}", fill=(251, 191, 36), font=_fuente(32))
        y += 70
    ruta = os.path.join(OUT_REST, f"Menu_Dia_{datetime.datetime.now().strftime('%H%M%S')}.png")
    img.save(ruta, quality=95)
    return ruta

def procesar_restaurante_30x(texto):
    low = texto.strip().lower()
    db = _cargar_r()
    if low in ["comandos restaurante", "ayuda restaurante", "menu restaurante", "funciones restaurante"]:
        return "SUITE RESTAURANTE: 'agrega plato hamburguesa costo 3$ precio 7$', 'ver menu', 'mesa 4 pide 2 hamburguesa', 'cuenta mesa 4', 'mesas activas', 'cobra mesa 4', 'crea menu del dia'."
    m_pla = re.match(r"^(?:agrega|crea|registra)\s+plato\s+(.+?)\s+costo\s+\$?\s*(\d+(?:[.,]\d+)?)\s*\$?\s+precio\s+\$?\s*(\d+(?:[.,]\d+)?)\s*\$?$", low)
    if m_pla:
        plato, costo, precio = m_pla.group(1).strip(), float(m_pla.group(2).replace(",", ".")), float(m_pla.group(3).replace(",", "."))
        db["menu"][plato] = {"costo": costo, "precio": precio, "disponible": True}
        _guardar_r(db)
        return f"Plato '{plato.title()}' añadido: Costo ${costo:.2f} | Venta ${precio:.2f}."
    if low in ["ver menu", "ver menú", "carta", "menu del dia", "menú del día"]:
        if not db["menu"]: return "El menú está vacío."
        tasa = _tasa_bcv()
        return "CARTA DEL RESTAURANTE:\n" + "\n".join(f"• {k.title()}: ${v['precio']:.2f}" + (f" ({v['precio']*tasa:,.2f} Bs.)" if tasa > 0 else "") for k, v in db["menu"].items())
    m_mesa = re.match(r"^mesa\s+(\d+)\s+pide\s+(\d+)\s+(.+)$", low)
    if m_mesa:
        num, cant, plato = m_mesa.group(1), int(m_mesa.group(2)), m_mesa.group(3).strip()
        if plato not in db["menu"]: return f"El plato '{plato}' no está en el menú."
        precio = db["menu"][plato]["precio"]
        db["mesas"].setdefault(num, []).append({"plato": plato, "cant": cant, "precio": precio, "subtotal": cant * precio})
        _guardar_r(db)
        return f"Mesa #{num}: {cant}x {plato.title()}. Total mesa: ${sum(x['subtotal'] for x in db['mesas'][num]):,.2f} USD."
    m_cta = re.match(r"^cuenta\s+mesa\s+(\d+)$", low)
    if m_cta:
        items = db["mesas"].get(m_cta.group(1), [])
        if not items: return f"La Mesa #{m_cta.group(1)} está vacía."
        tot = sum(x["subtotal"] for x in items)
        return f"CUENTA MESA #{m_cta.group(1)}: Total ${tot:,.2f} USD."
    if low in ["mesas activas", "ver mesas", "estado mesas"]:
        act = {k: v for k, v in db["mesas"].items() if v}
        return ("MESAS OCUPADAS:\n" + "\n".join(f"• Mesa #{k}: ${sum(x['subtotal'] for x in v):,.2f}" for k, v in act.items())) if act else "Todas las mesas están libres."
    m_cob = re.match(r"^cobra\s+mesa\s+(\d+)$", low)
    if m_cob:
        items = db["mesas"].get(m_cob.group(1), [])
        if not items: return "Esa mesa ya está cerrada."
        tot = sum(x["subtotal"] for x in items)
        db["mesas"][m_cob.group(1)] = []
        _guardar_r(db)
        try:
            from liria_negocios import procesar_negocios
            procesar_negocios(f"registra venta {tot}$ Consumo Mesa {m_cob.group(1)}")
        except Exception: pass
        return f"Mesa #{m_cob.group(1)} cobrada (${tot:,.2f} sumados a caja)."
    if low in ["crea menu del dia", "crea menú del día", "imagen menu"]:
        if not db["menu"]: return "Agrega platos al menú primero."
        return f"IMG_BIZ::{_img_menu_dia(db['menu'])}::Menú del Día HD generado."
    return None
