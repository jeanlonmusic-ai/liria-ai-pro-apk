import os
import json
import time
import ssl
import datetime
import urllib.request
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
    "wa_num": "584241447501",
}

def cargar_metodos_extra():
    if os.path.exists(ARCHIVO_METODOS_EXTRA):
        try:
            with open(ARCHIVO_METODOS_EXTRA, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except Exception as e:
            registrar_error_silencioso("cargar_metodos_extra", e)
    return {}

def guardar_metodo_pago(nombre, detalle):
    clave = str(nombre or "").strip().title()
    info = str(detalle or "").strip()
    if not clave or not info:
        return "Debes indicar el nombre y los datos del método de pago."
    metodos = cargar_metodos_extra()
    metodos[clave] = info
    try:
        with open(ARCHIVO_METODOS_EXTRA, "w", encoding="utf-8") as f:
            json.dump(metodos, f, ensure_ascii=False, indent=2)
        return f"Método de pago '{clave}' guardado."
    except Exception as e:
        registrar_error_silencioso("guardar_metodo_pago", e)
        return f"No pude guardar el método de pago: {e}"

def eliminar_metodo_pago(nombre):
    metodos = cargar_metodos_extra()
    clave = next((k for k in metodos if k.lower() == str(nombre or "").strip().lower()), None)
    if clave:
        del metodos[clave]
        try:
            with open(ARCHIVO_METODOS_EXTRA, "w", encoding="utf-8") as f:
                json.dump(metodos, f, ensure_ascii=False, indent=2)
            return f"Método de pago '{clave}' eliminado."
        except Exception as e:
            registrar_error_silencioso("eliminar_metodo_pago", e)
    return f"No encontré el método '{nombre}'."

def _a_float_seguro(val):
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, str):
        limpio = val.strip().replace(",", ".")
        try:
            return float(limpio)
        except ValueError:
            return 0.0
    return 0.0

def _extraer_valor_tasa(data):
    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict) and str(item.get("fuente", "")).lower() in ("oficial", "bcv"):
                sub = _extraer_valor_tasa(item)
                if sub > 0:
                    return sub
    if isinstance(data, dict):
        for clave in ("promedio", "venta", "compra", "precio", "price", "usd", "bcv"):
            val = data.get(clave)
            num = _a_float_seguro(val)
            if num > 0:
                return num
            if isinstance(val, dict):
                sub = _extraer_valor_tasa(val)
                if sub > 0:
                    return sub
    return 0.0

def obtener_tasa_bcv_segura(forzar=False):
    ahora = time.time()
    cache_tasa = 0.0
    if os.path.exists(ARCHIVO_CACHE_BCV):
        try:
            with open(ARCHIVO_CACHE_BCV, "r", encoding="utf-8") as f:
                d = json.load(f)
            cache_tasa = _a_float_seguro(d.get("tasa", 0))
            if not forzar and cache_tasa > 0 and (ahora - float(d.get("ts", 0))) < 1800:
                return cache_tasa
        except Exception:
            pass

    ctx_ssl = ssl._create_unverified_context()
    fuentes = [
        URL_BCV_OFICIAL,
        "https://dolarapi.com",
        "https://dolarapi.com",
        "https://pydolarve.org",
    ]
    vistos = set()
    for url in fuentes:
        if not url or not url.startswith("http") or url in vistos:
            continue
        vistos.add(url)
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0 LiriaAI/2.0 (Android)", "Accept": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=7, context=ctx_ssl) as r:
                raw = json.loads(r.read().decode("utf-8", errors="ignore"))
                tasa = _extraer_valor_tasa(raw)
                if tasa <= 0 and isinstance(raw, dict) and "monitors" in raw:
                    tasa = _extraer_valor_tasa(raw["monitors"].get("bcv", {}))
                if tasa > 0:
                    try:
                        with open(ARCHIVO_CACHE_BCV, "w", encoding="utf-8") as f:
                            json.dump(
                                {
                                    "tasa": tasa,
                                    "tasa_anterior": cache_tasa if cache_tasa > 0 else tasa,
                                    "ts": ahora,
                                    "fecha": datetime.datetime.now().strftime("%d/%m/%Y %H:%M"),
                                },
                                f,
                            )
                    except Exception:
                        pass
                    return tasa
        except Exception as e:
            registrar_error_silencioso(f"BCV_FETCH:{url}", e)

    return cache_tasa
def obtener_detalle_tasa_bcv(forzar=False):
    tasa = obtener_tasa_bcv_segura(forzar=forzar)
    if tasa <= 0:
        return "Sin conexión BCV ahora mismo. Verifica tu internet e intenta de nuevo."
    fecha_str = "Reciente"
    var_str = ""
    if os.path.exists(ARCHIVO_CACHE_BCV):
        try:
            with open(ARCHIVO_CACHE_BCV, "r", encoding="utf-8") as f:
                d = json.load(f)
            fecha_str = d.get("fecha", "Reciente")
            ant = _a_float_seguro(d.get("tasa_anterior", 0))
            if ant > 0 and round(tasa - ant, 2) != 0:
                diff = tasa - ant
                signo = "+" if diff > 0 else ""
                var_str = f" | Variación: {signo}{diff:,.2f} Bs."
        except Exception:
            pass
    return f"TASA OFICIAL BCV: {tasa:,.2f} Bs. por $1 USD (Actualizado: {fecha_str}{var_str})."

def convertir_usd_a_bs(monto_usd):
    tasa = obtener_tasa_bcv_segura()
    usd = _a_float_seguro(monto_usd)
    if tasa <= 0:
        return 0.0, "No tengo tasa BCV guardada aún para convertir."
    bs = round(usd * tasa, 2)
    return bs, f"${usd:,.2f} USD = {bs:,.2f} Bs. (Tasa BCV: {tasa:,.2f} Bs.)"

def convertir_bs_a_usd(monto_bs):
    tasa = obtener_tasa_bcv_segura()
    bs = _a_float_seguro(monto_bs)
    if tasa <= 0:
        return 0.0, "No tengo tasa BCV guardada aún para convertir."
    usd = round(bs / tasa, 2)
    return usd, f"{bs:,.2f} Bs. = ${usd:,.2f} USD (Tasa BCV: {tasa:,.2f} Bs.)"

def generar_mensaje_cobro_cliente(monto_usd, concepto="Servicio / Compra"):
    tasa = obtener_tasa_bcv_segura()
    usd = _a_float_seguro(monto_usd)
    linea_bs = f"\n• Total en Bs.: {usd * tasa:,.2f} Bs. (BCV {tasa:,.2f})" if tasa > 0 else ""
    lineas = [
        f"DATOS DE PAGO — {concepto}",
        f"• Monto: ${usd:,.2f} USD{linea_bs}",
        f"• Pago Móvil: {PAGO_DATA['banco']}",
        f"• Cédula: V-{PAGO_DATA['cedula']}",
        f"• Teléfono: {PAGO_DATA['telefono']}",
    ]
    for nombre, detalle in cargar_metodos_extra().items():
        lineas.append(f"• {nombre}: {detalle}")
    return "\n".join(lineas)

def obtener_monto_bs():
    tasa = obtener_tasa_bcv_segura()
    return f" ({tasa * float(PAGO_DATA['precio_usd']):,.2f} Bs. a tasa BCV {tasa:,.2f})" if tasa > 0 else ""

def obtener_texto_pago_completo():
    tasa = obtener_tasa_bcv_segura()
    bs_s = f" ({float(PAGO_DATA['precio_semanal']) * tasa:,.2f} Bs.)" if tasa > 0 else ""
    bs_m = f" ({float(PAGO_DATA['precio_mensual']) * tasa:,.2f} Bs.)" if tasa > 0 else ""
    bs_a = f" ({float(PAGO_DATA['precio_anual']) * tasa:,.2f} Bs.)" if tasa > 0 else ""
    bs_v = f" ({float(PAGO_DATA['precio_usd']) * tasa:,.2f} Bs.)" if tasa > 0 else ""
    lineas = [
        "=== PLANES LIRIA AI 1000x PRO ===",
        f"• Semanal (7 días): ${PAGO_DATA['precio_semanal']} USD{bs_s}",
        f"• Mensual (30 días): ${PAGO_DATA['precio_mensual']} USD{bs_m}",
        f"• Anual (365 días): ${PAGO_DATA['precio_anual']} USD{bs_a}",
        f"• De por vida (Vitalicia): ${PAGO_DATA['precio_usd']} USD{bs_v}",
        "",
        "=== MÉTODOS DE PAGO DISPONIBLES ===",
        f"• Pago Móvil: {PAGO_DATA['banco']} | V-{PAGO_DATA['cedula']} | {PAGO_DATA['telefono']}",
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
