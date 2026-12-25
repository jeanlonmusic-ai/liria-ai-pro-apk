import re, json, math, random, string, urllib.request
from datos_pago import obtener_tasa_bcv_segura

def _tasa_bcv():
    return obtener_tasa_bcv_segura()

def procesar_utilidades_pro(texto):
    t = texto.strip()
    low = t.lower()

    if any(p in low for p in ["tasa bcv", "precio del dolar", "precio del dólar", "dolar bcv", "dólar bcv", "a como esta el dolar", "a cómo está el dólar"]):
        tasa = _tasa_bcv()
        if tasa > 0:
            return f"TASA OFICIAL BCV HOY:\n• 1 USD = {tasa:,.2f} Bs.\n• 5 USD = {tasa*5:,.2f} Bs. | 10 USD = {tasa*10:,.2f} Bs."
        return "No pude consultar la tasa BCV en este momento (revisa tu conexión a internet)."

    m_usd_bs = re.match(r"^(?:cuanto\s+son|cuánto\s+son|convierte|calcula)?\s*(\d+(?:[.,]\d+)?)\s*(?:dolares|dólares|usd|\$)\s*(?:a|en)\s*(?:bolivares|bolívares|bs)$", low)
    if m_usd_bs:
        cant = float(m_usd_bs.group(1).replace(",", "."))
        tasa = _tasa_bcv()
        if tasa > 0:
            return f"CONVERSIÓN BCV: ${cant:,.2f} USD equivalen a {cant * tasa:,.2f} Bs. (Tasa: {tasa:,.2f} Bs./$)."
        return "Sin conexión para obtener la tasa BCV actual."

    m_bs_usd = re.match(r"^(?:cuanto\s+son|cuánto\s+son|convierte|calcula)?\s*(\d+(?:[.,]\d+)?)\s*(?:bolivares|bolívares|bs)\s*(?:a|en)\s*(?:dolares|dólares|usd|\$)$", low)
    if m_bs_usd:
        bs = float(m_bs_usd.group(1).replace(",", "."))
        tasa = _tasa_bcv()
        if tasa > 0:
            return f"CONVERSIÓN BCV: {bs:,.2f} Bs. equivalen a ${bs / tasa:,.2f} USD (Tasa: {tasa:,.2f} Bs./$)."
        return "Sin conexión para obtener la tasa BCV actual."

    m_pct = re.match(r"^(?:cuanto\s+es\s+el\s+|cuánto\s+es\s+el\s+|calcula\s+el\s+)?(\d+(?:[.,]\d+)?)\s*%\s*de\s*(\d+(?:[.,]\d+)?)$", low)
    if m_pct:
        p, total = float(m_pct.group(1).replace(",", ".")), float(m_pct.group(2).replace(",", "."))
        res = (p / 100.0) * total
        return f"CÁLCULO DE PORCENTAJE:\n• El {p:g}% de {total:,.2f} es: {res:,.2f}\n• Total con +{p:g}%: {total + res:,.2f} | Con -{p:g}%: {total - res:,.2f}"

    if any(p in low for p in ["genera contraseña", "genera contrasena", "crear contraseña", "password seguro", "clave segura"]):
        chars = string.ascii_letters + string.digits + "!@#$%&*-_"
        pwd = "".join(random.SystemRandom().choice(chars) for _ in range(14))
        return f"CONTRASEÑA SEGURA GENERADA (14 caracteres):\n{pwd}"

    m_mat = re.match(r"^(?:calcula|cuanto\s+es|cuánto\s+es|resuelve)?\s*([0-9\s\+\-\*\/\(\)\.\^%]+)$", low)
    if m_mat and any(op in m_mat.group(1) for op in ["+", "-", "*", "/", "^"]):
        expr = m_mat.group(1).replace("^", "**").strip()
        if re.match(r"^[0-9\s\+\-\*\/\(\)\.]+$", expr):
            try:
                val = eval(expr, {"__builtins__": None}, {})
                return f"RESULTADO: {m_mat.group(1).strip()} = {val:,.4f}".rstrip("0").rstrip(".")
            except Exception:
                pass

    return None
