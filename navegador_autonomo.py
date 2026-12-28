import re
import ssl
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from bs4 import BeautifulSoup
from rutas_sistema import registrar_error_silencioso

HEADERS_MOVIL = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 14; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Mobile Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-VE,es;q=0.9,en;q=0.8",
}

_CACHE_WEB = {}
_STOPWORDS = {
    "para", "como", "pero", "sobre", "entre", "desde", "hasta", "donde", "quien",
    "cual", "esto", "esta", "este", "esos", "esas", "unos", "unas", "todo", "toda",
    "tiene", "tienen", "hacer", "puede", "pueden", "muy", "más", "mas", "sin", "con",
    "por", "que", "los", "las", "del", "una", "uno", "sus", "son", "fue", "ser",
}


def _limpiar_texto(texto, max_len=750):
    t = re.sub(r"\[\d+\]", "", str(texto or ""))
    t = re.sub(r"\s+", " ", t).strip()
    return t[:max_len]


def _guardar_memoria(clave, valor):
    try:
        from memoria_autonoma import guardar_conocimiento
        guardar_conocimiento(clave, str(valor), categoria="internet")
    except Exception:
        pass


def _leer_memoria(clave):
    try:
        from memoria_autonoma import buscar_conocimiento
        return buscar_conocimiento(clave)
    except Exception:
        return None


def _descargar(url, data=None, timeout=11):
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    req = urllib.request.Request(url, data=data, headers=HEADERS_MOVIL)
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def _sintetizar_texto(texto_largo, consulta="", max_oraciones=3):
    oraciones = re.split(r"(?<=[.!?])\s+", str(texto_largo or ""))
    oraciones = [o.strip() for o in oraciones if 45 <= len(o.strip()) <= 260]
    if not oraciones:
        return _limpiar_texto(texto_largo, max_len=550)

    palabras_q = {w for w in re.findall(r"\w+", consulta.lower()) if len(w) >= 4 and w not in _STOPWORDS}
    frecuencias = {}
    for o in oraciones:
        for w in re.findall(r"\w+", o.lower()):
            if len(w) >= 4 and w not in _STOPWORDS:
                frecuencias[w] = frecuencias.get(w, 0) + 1

    puntuadas = []
    for idx, o in enumerate(oraciones):
        palabras_o = re.findall(r"\w+", o.lower())
        score = sum(frecuencias.get(w, 0) for w in palabras_o)
        if palabras_q:
            score += sum(8 for w in palabras_o if w in palabras_q)
        if idx < 3:
            score += 4
        puntuadas.append((score, idx, o))

    mejores = sorted(puntuadas, key=lambda x: x[0], reverse=True)[:max_oraciones]
    mejores_ordenadas = [x[2] for x in sorted(mejores, key=lambda x: x[1])]
    return " ".join(mejores_ordenadas)[:650]
def obtener_tasa_bcv_numerica():
    try:
        html = _descargar("https://bcv.org.ve", timeout=10)
        soup = BeautifulSoup(html, "html.parser")
        dolar_div = soup.find("div", id="dolar")
        euro_div = soup.find("div", id="euro")

        usd_txt = dolar_div.find("strong").get_text(strip=True) if dolar_div and dolar_div.find("strong") else ""
        eur_txt = euro_div.find("strong").get_text(strip=True) if euro_div and euro_div.find("strong") else ""

        usd_val = float(usd_txt.replace(".", "").replace(",", ".")) if usd_txt else 0.0
        eur_val = float(eur_txt.replace(".", "").replace(",", ".")) if eur_txt else 0.0

        if usd_val > 0:
            _guardar_memoria("bcv_usd_num", f"{usd_val:.4f}")
            if eur_val > 0:
                _guardar_memoria("bcv_eur_num", f"{eur_val:.4f}")
            return usd_val, eur_val
    except Exception as e:
        registrar_error_silencioso("obtener_tasa_bcv_numerica", e)

    try:
        u_cache = float(_leer_memoria("bcv_usd_num") or 0.0)
        e_cache = float(_leer_memoria("bcv_eur_num") or 0.0)
        return u_cache, e_cache
    except Exception:
        return 0.0, 0.0


def consultar_tasa_bcv_web():
    usd, eur = obtener_tasa_bcv_numerica()
    if usd > 0:
        msg = f"Tasa oficial BCV: Dólar en {usd:,.2f} Bs."
        if eur > 0:
            msg += f" y Euro en {eur:,.2f} Bs."
        return msg
    return buscar_web_sin_api("precio dolar oficial BCV hoy Venezuela")


def convertir_divisa_bcv(texto):
    low = str(texto or "").lower()
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(dolares|dólares|usd|\$|euros|eur|€|bolivares|bolívares|bs)", low)
    if not m:
        return None
    monto = float(m.group(1).replace(",", "."))
    moneda = m.group(2)
    usd, eur = obtener_tasa_bcv_numerica()
    if usd <= 0:
        return "No pude obtener la tasa BCV en este momento para hacer el cálculo."

    if moneda in ("dolares", "dólares", "usd", "$"):
        return f"{monto:,.2f} USD equivalen a {monto * usd:,.2f} Bs. (Tasa BCV: {usd:,.2f} Bs)."
    if moneda in ("euros", "eur", "€"):
        tasa_e = eur if eur > 0 else usd
        return f"{monto:,.2f} EUR equivalen a {monto * tasa_e:,.2f} Bs. (Tasa BCV: {tasa_e:,.2f} Bs)."
    if moneda in ("bolivares", "bolívares", "bs"):
        return f"{monto:,.2f} Bs. equivalen a {monto / usd:,.2f} USD (Tasa BCV: {usd:,.2f} Bs)."
    return None


def buscar_noticias_rss(tema="Venezuela"):
    q = str(tema or "Venezuela").strip()
    try:
        url_rss = "https://google.com" + urllib.parse.quote(q) + "&hl=es-419&gl=VE&ceid=VE:es-419"
        xml_raw = _descargar(url_rss, timeout=10)
        root = ET.fromstring(xml_raw)
        titulares = []
        for item in root.findall(".//item")[:4]:
            titulo = item.findtext("title") or ""
            titulo = _limpiar_texto(titulo.split(" - ")[0], max_len=145)
            if titulo and titulo not in titulares:
                titulares.append(titulo)
        if titulares:
            res = f"Titulares recientes sobre '{q}':\n• " + "\n• ".join(titulares)
            _guardar_memoria(f"noticias_{q.lower()[:20]}", res)
            return res
    except Exception as e:
        registrar_error_silencioso("buscar_noticias_rss", e)
    return None


def buscar_wikipedia_es(tema):
    q = str(tema or "").strip()
    if not q:
        return "Indica qué concepto deseas consultar."
    try:
        slug = urllib.parse.quote(q.replace(" ", "_"))
        html = _descargar("https://wikipedia.org" + slug, timeout=10)
        soup = BeautifulSoup(html, "html.parser")
        parrafos = []
        for p in soup.select("div.mw-parser-output > p"):
            txt = _limpiar_texto(p.get_text(" ", strip=True), max_len=350)
            if len(txt) > 65:
                parrafos.append(txt)
            if len(parrafos) >= 2:
                break
        if parrafos:
            res = f"Según Wikipedia sobre '{q}':\n" + _sintetizar_texto(" ".join(parrafos), q, max_oraciones=3)
            _guardar_memoria(f"wiki_{q.lower()[:25]}", res)
            return res
    except Exception as e:
        registrar_error_silencioso("buscar_wikipedia_es", e)
    return f"No encontré un artículo enciclopédica directa para '{q}'."
def _extraer_texto_url(url, consulta=""):
    u = str(url or "").strip()
    if not u.startswith(("http://", "https://")):
        u = "https://" + u
    html = _descargar(u, timeout=10)
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "aside", "form", "noscript"]):
        tag.decompose()
    titulo = _limpiar_texto(soup.title.string, max_len=80) if soup.title and soup.title.string else u
    cuerpo = _limpiar_texto(soup.get_text(" ", strip=True), max_len=3500)
    resumen = _sintetizar_texto(cuerpo, consulta, max_oraciones=3)
    return titulo, resumen


def leer_pagina_web(url, consulta=""):
    u = str(url or "").strip()
    if not u:
        return "Dime la dirección web que quieres que lea."
    try:
        titulo, resumen = _extraer_texto_url(u, consulta)
        if resumen:
            return f"Lectura de {titulo}:\n{resumen}"
        return "La página no tiene texto legible."
    except Exception as e:
        registrar_error_silencioso("leer_pagina_web", e)
        return f"No pude abrir la dirección {u}."


def buscar_web_sin_api(consulta, profundo=False):
    q = str(consulta or "").strip()
    if not q:
        return "Dime qué tema quieres que investigue en internet."

    clave_c = f"{profundo}:{q.lower()}"
    if clave_c in _CACHE_WEB:
        ts, res_c = _CACHE_WEB[clave_c]
        if time.time() - ts < 300:
            return res_c

    try:
        datos = urllib.parse.urlencode({"q": q, "kl": "ve-es"}).encode("utf-8")
        html = _descargar("https://duckduckgo.com", data=datos, timeout=12)
        soup = BeautifulSoup(html, "html.parser")

        if profundo:
            enlaces = []
            for a in soup.find_all("a", class_="result-link"):
                href = str(a.get("href") or "").strip()
                if href.startswith("http") and "duckduckgo.com" not in href:
                    enlaces.append(href)
                if len(enlaces) >= 2:
                    break

            if enlaces:
                hallazgos = []
                with ThreadPoolExecutor(max_workers=2) as pool:
                    futuros = {pool.submit(_extraer_texto_url, u, q): u for u in enlaces}
                    for fut in as_completed(futuros, timeout=13):
                        try:
                            tit, res_u = fut.result()
                            if res_u and len(res_u) > 40:
                                hallazgos.append(f"[{tit}]: {res_u}")
                        except Exception:
                            pass
                if hallazgos:
                    salida = f"Investigación profunda sobre '{q}':\n" + "\n\n".join(hallazgos)
                    _CACHE_WEB[clave_c] = (time.time(), salida[:850])
                    _guardar_memoria(f"inv_{q.lower()[:25]}", salida[:650])
                    return salida[:850]

        snippets = []
        for td in soup.find_all("td", class_="result-snippet"):
            txt = _limpiar_texto(td.get_text(" ", strip=True), max_len=190)
            if txt and len(txt) > 22 and txt not in snippets:
                snippets.append(txt)
            if len(snippets) >= 4:
                break

        if snippets:
            res = f"Resultados web sobre '{q}':\n• " + "\n• ".join(snippets)
            _CACHE_WEB[clave_c] = (time.time(), res)
            _guardar_memoria(f"web_{q.lower()[:25]}", res)
            return res
    except Exception as e:
        registrar_error_silencioso("buscar_web_sin_api", e)

    res_wiki = buscar_wikipedia_es(q)
    if "No encontré" not in res_wiki:
        return res_wiki

    respaldo = _leer_memoria(f"web_{q.lower()[:25]}") or _leer_memoria(f"inv_{q.lower()[:25]}")
    if respaldo:
        return f"Sin conexión estable ahora. Esto guardé anteriormente sobre '{q}':\n{respaldo}"
    return f"No pude obtener resultados en internet para '{q}'."


def consultar_clima_web(ciudad="Puerto Ordaz"):
    c = str(ciudad or "Puerto Ordaz").strip()
    try:
        url_clima = "https://wttr.in" + urllib.parse.quote(c) + "?format=%l:+%c+%t+(Sensación+%f),+Humedad+%h,+Viento+%w&lang=es"
        info = _limpiar_texto(_descargar(url_clima, timeout=8), max_len=200)
        if info and "Unknown" not in info and "<html" not in info.lower():
            _guardar_memoria(f"clima_{c.lower()}", info)
            return f"Clima actual en {info}"
    except Exception as e:
        registrar_error_silencioso("consultar_clima_web", e)

    respaldo = _leer_memoria(f"clima_{c.lower()}")
    if respaldo:
        return f"Último clima registrado en {c}: {respaldo}"
    return buscar_web_sin_api(f"clima hoy en {c}")


def procesar_consulta_web(texto):
    t = str(texto or "").strip()
    low = t.lower()

    conv = convertir_divisa_bcv(t)
    if conv:
        return conv

    if any(p in low for p in ("tasa bcv", "precio del dolar", "precio del dólar", "dolar hoy", "dólar hoy", "euro bcv", "a cuanto esta el dolar", "a cuánto está el dólar")):
        return consultar_tasa_bcv_web()

    m_url = re.search(r"((?:https?://)?(?:www\.)?[a-zA-Z0-9-]+\.[a-zA-Z]{2,}(?:/\S*)?)", t)
    if m_url and any(p in low for p in ("lee ", "leer ", "abre pagina", "abre página", "resume ", "analiza ")):
        return leer_pagina_web(m_url.group(1), t)

    if any(p in low for p in ("clima", "temperatura en", "va a llover", "pronostico", "pronóstico")):
        m_ciu = re.search(r"(?:clima|temperatura|pronóstico|pronostico)\s+(?:en|de)\s+([a-zA-ZáéíóúÁÉÍÓÚñÑ\s]+)", low)
        ciudad = m_ciu.group(1).strip() if m_ciu else "Puerto Ordaz"
        return consultar_clima_web(ciudad)

    if low.startswith(("noticias", "ultimas noticias", "últimas noticias", "que paso en", "qué pasó en")):
        tema = re.sub(r"^(?:ultimas\s+noticias|últimas\s+noticias|noticias|que\s+paso\s+en|qué\s+pasó\s+en)\s*(?:de|sobre)?\s*", "", t, flags=re.IGNORECASE).strip()
        res_not = buscar_noticias_rss(tema or "Venezuela")
        if res_not:
            return res_not

    if low.startswith(("investiga ", "investigar ", "analiza a fondo ", "busca a fondo ")):
        tema = re.sub(r"^(?:investiga|investigar|analiza\s+a\s+fondo|busca\s+a\s+fondo)\s+(?:sobre|que\s+es|qué\s+es)?\s*", "", t, flags=re.IGNORECASE).strip()
        return buscar_web_sin_api(tema, profundo=True)

    if low.startswith(("busca ", "buscar ", "googlea ", "consulta en internet ", "que es ", "qué es ", "quien es ", "quién es ")):
        tema = re.sub(r"^(?:busca\s+en\s+google|buscar\s+en\s+google|busca|buscar|googlea|consulta\s+en\s+internet|que\s+es|qué\s+es|quien\s+es|quién\s+es)\s+", "", t, flags=re.IGNORECASE).strip()
        return buscar_web_sin_api(tema, profundo=False)

    return None
