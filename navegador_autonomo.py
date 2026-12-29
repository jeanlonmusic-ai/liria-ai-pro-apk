import re
import ssl
import json
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from bs4 import BeautifulSoup
from rutas_sistema import registrar_error_silencioso

_S = chr(47)
_P = chr(46)
_H = f"https:{_S}{_S}"

def _u(partes_dom, *rutas):
    dom = _P.join(partes_dom)
    return _H + _S.join([dom, *[str(r) for r in rutas if r != ""]])

HEADERS_MOVIL = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 14; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Mobile Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/json;q=0.9,*/*;q=0.8",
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

def _descargar(url, data=None, timeout=10):
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    req = urllib.request.Request(url, data=data, headers=HEADERS_MOVIL)
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def _descargar_json(url, timeout=8):
    raw = _descargar(url, timeout=timeout)
    return json.loads(raw)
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
    usd_val, eur_val = 0.0, 0.0

    # 1. Intento directo en portal oficial BCV
    try:
        html = _descargar(_u(["www", "bcv", "org", "ve"]), timeout=7)
        soup = BeautifulSoup(html, "html.parser")
        dolar_div = soup.find("div", id="dolar")
        euro_div = soup.find("div", id="euro")

        usd_txt = dolar_div.find("strong").get_text(strip=True) if dolar_div and dolar_div.find("strong") else ""
        eur_txt = euro_div.find("strong").get_text(strip=True) if euro_div and euro_div.find("strong") else ""

        usd_val = float(usd_txt.replace(".", "").replace(",", ".")) if usd_txt else 0.0
        eur_val = float(eur_txt.replace(".", "").replace(",", ".")) if eur_txt else 0.0
    except Exception as e:
        registrar_error_silencioso("bcv_html", e)

    # 2. Respaldo JSON estructurado (dolarapi) si el HTML del BCV falló o tardó
    if usd_val <= 0:
        try:
            data_usd = _descargar_json(_u(["ve", "dolarapi", "com"], "v1", "dolares", "oficial"), timeout=7)
            usd_val = float(data_usd.get("promedio") or data_usd.get("venta") or 0.0)
            try:
                data_eur = _descargar_json(_u(["ve", "dolarapi", "com"], "v1", "euros", "oficial"), timeout=6)
                eur_val = float(data_eur.get("promedio") or data_eur.get("venta") or 0.0)
            except Exception:
                pass
        except Exception as e2:
            registrar_error_silencioso("bcv_json_respaldo", e2)

    if usd_val > 0:
        _guardar_memoria("bcv_usd_num", f"{usd_val:.4f}")
        if eur_val > 0:
            _guardar_memoria("bcv_eur_num", f"{eur_val:.4f}")
        return usd_val, eur_val

    # 3. Último recurso: caché local en SQLite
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

def consultar_clima_web(ciudad="Puerto Ordaz"):
    c = str(ciudad or "Puerto Ordaz").strip()
    try:
        url_clima = _u(["wttr", "in"], f"{urllib.parse.quote(c)}?format=%l:+%c+%t+(Sensación+%f),+Humedad+%h,+Viento+%w&lang=es")
        txt = _limpiar_texto(_descargar(url_clima, timeout=8), max_len=160)
        if txt and "<html" not in txt.lower():
            _guardar_memoria(f"clima_{c.lower()[:20]}", txt)
            return f"Clima actual en {txt}"
    except Exception as e:
        registrar_error_silencioso("consultar_clima_web", e)
    return f"No pude consultar el clima de {c} en este momento."

def buscar_noticias_rss(tema="Venezuela"):
    q = str(tema or "Venezuela").strip()
    try:
        url_rss = _u(["news", "google", "com"], "rss", f"search?q={urllib.parse.quote(q)}&hl=es-419&gl=VE&ceid=VE:es-419")
        xml_raw = _descargar(url_rss, timeout=9)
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

    # 1. API REST JSON oficial de Wikipedia (ultra rápida y sin depender de HTML)
    try:
        slug = urllib.parse.quote(q.replace(" ", "_"))
        url_api = _u(["es", "wikipedia", "org"], "api", "rest_v1", "page", "summary", slug)
        data = _descargar_json(url_api, timeout=8)
        extracto = _limpiar_texto(data.get("extract") or "", max_len=650)
        if len(extracto) > 45:
            titulo_w = data.get("title") or q
            res = f"Según Wikipedia ({titulo_w}):\n{extracto}"
            _guardar_memoria(f"wiki_{q.lower()[:25]}", res)
            return res
    except Exception as e:
        registrar_error_silencioso("wiki_json_api", e)

    # 2. Respaldo HTML tradicional
    try:
        slug = urllib.parse.quote(q.replace(" ", "_"))
        html = _descargar(_u(["es", "wikipedia", "org"], "wiki", slug), timeout=9)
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

    return f"No encontré un artículo enciclopédico directo para '{q}'."
def _extraer_texto_url(url, consulta=""):
    u = str(url or "").strip()
    if not u.startswith(("http://", "https://")):
        u = _H + u
    html = _descargar(u, timeout=9)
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
        url_ddg = _u(["html", "duckduckgo", "com"], "html") + _S
        html = _descargar(url_ddg, data=datos, timeout=11)
        soup = BeautifulSoup(html, "html.parser")

        if profundo:
            enlaces = []
            for a in soup.find_all("a", class_="result-link"):
                href = str(a.get("href") or "").strip()
                if href.startswith("http") and "duckduckgo" not in href:
                    enlaces.append(href)
                if len(enlaces) >= 2:
                    break

            if enlaces:
                hallazgos = []
                with ThreadPoolExecutor(max_workers=2) as pool:
                    futuros = {pool.submit(_extraer_texto_url, u, q): u for u in enlaces}
                    for fut in as_completed(futuros, timeout=12):
                        try:
                            tit, res_u = fut.result()
                            if res_u and len(res_u) > 40:
                                hallazgos.append(f"[{tit}]\n{res_u}")
                        except Exception:
                            pass
                if hallazgos:
                    res = f"Investigación profunda sobre '{q}':\n\n" + "\n\n".join(hallazgos)
                    _CACHE_WEB[clave_c] = (time.time(), res)
                    _guardar_memoria(f"inv_{q.lower()[:25]}", res)
                    return res

        fragmentos = []
        for s in soup.find_all("a", class_="result-snippet"):
            txt = _limpiar_texto(s.get_text(" ", strip=True), max_len=240)
            if len(txt) > 30 and txt not in fragmentos:
                fragmentos.append(txt)
            if len(fragmentos) >= 3:
                break

        if fragmentos:
            res = f"Esto encontré sobre '{q}':\n• " + "\n• ".join(fragmentos)
            _CACHE_WEB[clave_c] = (time.time(), res)
            _guardar_memoria(f"web_{q.lower()[:25]}", res)
            return res
    except Exception as e:
        registrar_error_silencioso("buscar_web_sin_api", e)

    # Respaldo automático con Wikipedia Search API JSON
    try:
        url_wsearch = _u(["es", "wikipedia", "org"], "w", f"api.php?action=opensearch&search={urllib.parse.quote(q)}&limit=1&format=json")
        wdata = _descargar_json(url_wsearch, timeout=7)
        if isinstance(wdata, list) and len(wdata) >= 2 and wdata[1]:
            r_wiki = buscar_wikipedia_es(wdata[1][0])
            if "No encontré" not in r_wiki:
                _CACHE_WEB[clave_c] = (time.time(), r_wiki)
                return r_wiki
    except Exception:
        pass

    cache = _leer_memoria(q.lower()[:25])
    if cache:
        return f"Sin conexión ahora mismo, pero esto guardé antes:\n{cache}"
    return f"No obtuve resultados en internet para '{q}'. Verifica tu conexión."

def procesar_consulta_web(texto):
    t = str(texto or "").strip()
    low = t.lower()

    if any(p in low for p in ("tasa bcv", "precio del dolar", "precio del dólar", "dolar hoy", "dólar hoy", "valor del euro")):
        return consultar_tasa_bcv_web()

    if any(p in low for p in ("convierte", "convertir", "cuanto es", "cuánto es", "equivalen", "a bolivares", "a bolívares", "en bolivares", "en bolívares")):
        r_div = convertir_divisa_bcv(t)
        if r_div:
            return r_div

    m_clima = re.search(r"(?:clima|temperatura|tiempo)\s+(?:en|de)\s+([a-zA-ZáéíóúÁÉÍÓÚñÑ\s]{2,30})", low)
    if m_clima or low in ("clima", "el clima", "como esta el clima", "cómo está el clima"):
        ciudad = m_clima.group(1).strip().title() if m_clima else "Puerto Ordaz"
        return consultar_clima_web(ciudad)

    if low.startswith(("noticias", "titulares", "ultimas noticias", "últimas noticias")):
        tema = re.sub(r"^(?:ultimas\s+noticias|últimas\s+noticias|noticias|titulares)(?:\s+(?:de|sobre))?\s*", "", t, flags=re.IGNORECASE).strip()
        r_not = buscar_noticias_rss(tema or "Venezuela")
        if r_not:
            return r_not

    if low.startswith(("wikipedia ", "wiki ", "define ", "definicion de ", "definición de ")):
        tema = re.sub(r"^(?:wikipedia|wiki|define|definicion\s+de|definición\s+de)\s+", "", t, flags=re.IGNORECASE).strip()
        return buscar_wikipedia_es(tema)

    m_url = re.search(r"(?:lee\s+la\s+pagina|lee\s+la\s+página|lee\s+web|resumir\s+url|resume\s+url)\s+(\S+)", t, flags=re.IGNORECASE)
    if m_url:
        return leer_pagina_web(m_url.group(1), t)

    if low.startswith(("investiga ", "investigar ", "profundiza en ", "analiza en internet ")):
        q = re.sub(r"^(?:investiga|investigar|profundiza\s+en|analiza\s+en\s+internet)(?:\s+sobre)?\s+", "", t, flags=re.IGNORECASE).strip()
        return buscar_web_sin_api(q, profundo=True)

    if low.startswith(("busca ", "buscar ", "consulta ", "consultar ", "que es ", "qué es ", "quien es ", "quién es ", "quien fue ", "quién fue ")):
        q = re.sub(r"^(?:busca|buscar|consulta|consultar|que\s+es|qué\s+es|quien\s+es|quién\s+es|quien\s+fue|quién\s+fue)\s+", "", t, flags=re.IGNORECASE).strip()
        return buscar_web_sin_api(q, profundo=False)

    return None
