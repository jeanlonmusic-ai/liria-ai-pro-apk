_S = chr(47)
_P = chr(46)
_H = f"https:{_S}{_S}"

def _u(partes_dom, *rutas):
    dom = _P.join(partes_dom)
    return _H + _S.join([dom, *[str(r) for r in rutas if r != ""]])

URL_BCV_OFICIAL = _u(["ve", "dolarapi", "com"], "v1", "dolares", "oficial")
_BASE_GEMINI = _u(["generativelanguage", "googleapis", "com"], "v1beta", "models")

def url_gemini_texto(api_key):
    return f"{_BASE_GEMINI}{_S}gemini-2.5-flash:generateContent?key={api_key}"

def url_gemini_imagen(api_key):
    return f"{_BASE_GEMINI}{_S}imagen-4.0-generate-001:predict?key={api_key}"

def url_pollinations_texto(query_encoded):
    return _u(["text", "pollinations", "ai"], query_encoded)

def url_pollinations_imagen(prompt_encoded, w, h, seed):
    base = _u(["image", "pollinations", "ai"], "prompt", prompt_encoded)
    return f"{base}?width={w}&height={h}&seed={seed}&model=flux&nologo=true"

def url_tiktok_busqueda(q_encoded):
    return _u(["www", "tiktok", "com"], f"search?q={q_encoded}")

def url_youtube_busqueda(q_encoded):
    return _u(["www", "youtube", "com"], f"results?search_query={q_encoded}")

def url_crunchyroll_busqueda(q_encoded):
    return _u(["www", "crunchyroll", "com"], f"search?q={q_encoded}")

def url_justwatch_busqueda(q_encoded):
    return _u(["www", "justwatch", "com"], "ve", f"buscar?q={q_encoded}")

def url_reddit_subreddit(sub, limit=8):
    return _u(["www", "reddit", "com"], "r", sub, f"hot.json?limit={limit}")

URL_TEST_VELOCIDAD = _u(["proof", "ovh", "net"], "files", "1Mb.dat")

def url_whatsapp_directo(numero, texto_encoded=""):
    num = "".join(c for c in str(numero) if c.isdigit())
    base = _u(["wa", "me"], num)
    return f"{base}?text={texto_encoded}" if texto_encoded else base
