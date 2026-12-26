import os, json, time, urllib.request
from urls_config import URL_BCV_OFICIAL

ARCHIVO_METODOS_EXTRA = "metodos_pago_extra.json"

PAGO_DATA = {
    "banco": "Venezolano de Crédito",
    "cedula": "31636471",
    "telefono": "04241447501",
    "precio_mensual": "2",
    "precio_anual": "4",
    "precio_usd": "5",
    "wa_num": "584241447501"
}

def cargar_metodos_extra():
    if os.path.exists(ARCHIVO_METODOS_EXTRA):
        try:
            with open(ARCHIVO_METODOS_EXTRA, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def guardar_metodo_pago(nombre, detalle):
    metodos = cargar_metodos_extra()
    metodos[nombre.strip().title()] = detalle.strip()
    with open(ARCHIVO_METODOS_EXTRA, "w", encoding="utf-8") as f:
        json.dump(metodos, f, ensure_ascii=False, indent=2)
    return f"Método de pago '{nombre.strip().title()}' guardado."

def eliminar_metodo_pago(nombre):
    metodos = cargar_metodos_extra()
    clave = next((k for k in metodos if k.lower() == nombre.strip().lower()), None)
    if clave:
        del metodos[clave]
        with open(ARCHIVO_METODOS_EXTRA, "w", encoding="utf-8") as f:
            json.dump(metodos, f, ensure_ascii=False, indent=2)
        return f"Método de pago '{clave}' eliminado."
    return f"No encontré el método '{nombre}'."

def obtener_tasa_bcv_segura():
    ahora = time.time()
    cache_tasa = 0.0
    if os.path.exists("tasa_bcv_cache.json"):
        try:
            d = json.load(open("tasa_bcv_cache.json", "r", encoding="utf-8"))
            cache_tasa = float(d.get("tasa", 0))
            if cache_tasa > 0 and (ahora - float(d.get("ts", 0))) < 1800:
                return cache_tasa
        except Exception:
            pass
    try:
        req = urllib.request.Request(URL_BCV_OFICIAL, headers={"User-Agent": "LiriaAI/2.0"})
        with urllib.request.urlopen(req, timeout=5) as r:
            tasa = float(json.loads(r.read().decode("utf-8")).get("promedio", 0))
            if tasa > 0:
                json.dump({"tasa": tasa, "ts": ahora}, open("tasa_bcv_cache.json", "w", encoding="utf-8"))
                return tasa
    except Exception:
        pass
    return cache_tasa

def obtener_monto_bs():
    tasa = obtener_tasa_bcv_segura()
    return f" ({tasa * float(PAGO_DATA['precio_usd']):,.2f} Bs. a tasa BCV {tasa:,.2f})" if tasa > 0 else ""

def obtener_texto_pago_completo():
    tasa = obtener_tasa_bcv_segura()
    bs_m = f" ({float(PAGO_DATA['precio_mensual'])*tasa:,.2f} Bs.)" if tasa > 0 else ""
    bs_a = f" ({float(PAGO_DATA['precio_anual'])*tasa:,.2f} Bs.)" if tasa > 0 else ""
    bs_v = f" ({float(PAGO_DATA['precio_usd'])*tasa:,.2f} Bs.)" if tasa > 0 else ""
    lineas = [
        "=== PLANES LIRIA AI 1000x PRO ===",
        f"• Mensual (30 días): ${PAGO_DATA['precio_mensual']} USD{bs_m}",
        f"• Anual (365 días): ${PAGO_DATA['precio_anual']} USD{bs_a}",
        f"• Vitalicia (De por vida): ${PAGO_DATA['precio_usd']} USD{bs_v}",
        "",
        "=== MÉTODOS DE PAGO DISPONIBLES ===",
        f"• Pago Móvil: {PAGO_DATA['banco']} | V-{PAGO_DATA['cedula']} | {PAGO_DATA['telefono']}"
    ]
    for nombre, detalle in cargar_metodos_extra().items():
        lineas.append(f"• {nombre}: {detalle}")
    lineas.append("\nToca 'Copiar Pago' para copiar todo o 'Enviar Capture WA' para activar tu licencia.")
    return "\n".join(lineas)

def obtener_texto_copiar_pago():
    base = f"Pago Móvil: {PAGO_DATA['banco']} | CI: {PAGO_DATA['cedula']} | Tel: {PAGO_DATA['telefono']} | Vitalicia: ${PAGO_DATA['precio_usd']} BCV"
    extras = cargar_metodos_extra()
    return f"{base} || {' | '.join(f'{k}: {v}' for k, v in extras.items())}" if extras else base

INFO_PAGO = obtener_texto_pago_completo()
