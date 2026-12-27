import os, json, time, ssl, urllib.request
from rutas_sistema import ruta_datos, registrar_error_silencioso

try:
    from urls_config import URL_BCV_OFICIAL
except Exception:
    URL_BCV_OFICIAL = "https://dolarapi.com"

ARCHIVO_METODOS_EXTRA = ruta_datos("metodos_pago_extra.json")
ARCHIVO_CACHE_BCV = ruta_datos("tasa_bcv_cache.json")

PAGO_DATA = {
    "banco": "Venezolano de Crédito",
    "cedula": "31636471",
    "telefono": "04241447501",
    "precio_semanal": "5",
    "precio_mensual": "10",
    "precio_anual": "60",
    "precio_usd": "155",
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

def _extraer_valor_tasa(data):
    if isinstance(data, dict):
        for clave in ("promedio", "venta", "compra", "precio", "price", "usd", "bcv"):
            val = data.get(clave)
            if isinstance(val, (int, float)) and float(val) > 0:
                return float(val)
            if isinstance(val, dict):
                sub = _extraer_valor_tasa(val)
                if sub > 0:
                    return sub
    return 0.0

def obtener_tasa_bcv_segura():
    ahora = time.time()
    cache_tasa = 0.0
    if os.path.exists(ARCHIVO_CACHE_BCV):
        try:
            with open(ARCHIVO_CACHE_BCV, "r", encoding="utf-8") as f:
                d = json.load(f)
            cache_tasa = float(d.get("tasa", 0))
            if cache_tasa > 0 and (ahora - float(d.get("ts", 0))) < 1800:
                return cache_tasa
        except Exception:
            pass

    ctx_ssl = ssl._create_unverified_context()
    fuentes = [
        URL_BCV_OFICIAL,
        "https://dolarapi.com",
        "https://pydolarve.org",
    ]
    vistos = set()
    for url in fuentes:
        if not url or url in vistos:
            continue
        vistos.add(url)
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0 LiriaAI/2.0", "Accept": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=7, context=ctx_ssl) as r:
                raw = json.loads(r.read().decode("utf-8"))
                tasa = _extraer_valor_tasa(raw)
                if tasa <= 0 and isinstance(raw, dict) and "monitors" in raw:
                    tasa = _extraer_valor_tasa(raw["monitors"].get("bcv", {}))
                if tasa > 0:
                    try:
                        with open(ARCHIVO_CACHE_BCV, "w", encoding="utf-8") as f:
                            json.dump({"tasa": tasa, "ts": ahora}, f)
                    except Exception:
                        pass
                    return tasa
        except Exception as e:
            registrar_error_silencioso(f"BCV_FETCH:{url}", e)

    return cache_tasa

def obtener_monto_bs():
    tasa = obtener_tasa_bcv_segura()
    return f" ({tasa * float(PAGO_DATA['precio_usd']):,.2f} Bs. a tasa BCV {tasa:,.2f})" if tasa > 0 else ""

def obtener_texto_pago_completo():
    tasa = obtener_tasa_bcv_segura()
    bs_s = f" ({float(PAGO_DATA['precio_semanal'])*tasa:,.2f} Bs.)" if tasa > 0 else ""
    bs_m = f" ({float(PAGO_DATA['precio_mensual'])*tasa:,.2f} Bs.)" if tasa > 0 else ""
    bs_a = f" ({float(PAGO_DATA['precio_anual'])*tasa:,.2f} Bs.)" if tasa > 0 else ""
    bs_v = f" ({float(PAGO_DATA['precio_usd'])*tasa:,.2f} Bs.)" if tasa > 0 else ""
    lineas = [
        "=== PLANES LIRIA AI 1000x PRO ===",
        f"• Semanal (7 días): ${PAGO_DATA['precio_semanal']} USD{bs_s}",
        f"• Mensual (30 días): ${PAGO_DATA['precio_mensual']} USD{bs_m}",
        f"• Anual (365 días): ${PAGO_DATA['precio_anual']} USD{bs_a}",
        f"• De por vida (Vitalicia): ${PAGO_DATA['precio_usd']} USD{bs_v}",
        "",
        "=== MÉTODOS DE PAGO DISPONIBLES ===",
        f"• Pago Móvil: {PAGO_DATA['banco']} | V-{PAGO_DATA['cedula']} | {PAGO_DATA['telefono']}"
    ]
    for nombre, detalle in cargar_metodos_extra().items():
        lineas.append(f"• {nombre}: {detalle}")
    lineas.append("\nToca 'Copiar Pago' o envía tu comprobante por WhatsApp para activar.")
    return "\n".join(lineas)

def obtener_texto_copiar_pago():
    base = (
        f"Pago Móvil: {PAGO_DATA['banco']} | CI: {PAGO_DATA['cedula']} | Tel: {PAGO_DATA['telefono']} | "
        f"Planes: Semanal ${PAGO_DATA['precio_semanal']} / Mensual ${PAGO_DATA['precio_mensual']} / "
        f"Anual ${PAGO_DATA['precio_anual']} / Vitalicia ${PAGO_DATA['precio_usd']} (Tasa BCV)"
    )
    extras = cargar_metodos_extra()
    return f"{base} || {' | '.join(f'{k}: {v}' for k, v in extras.items())}" if extras else base

INFO_PAGO = ""
