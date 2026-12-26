URL_BCV_OFICIAL = "https://dolarapi.com"
_BASE_GEMINI = "https://googleapis.com"

def url_gemini_texto(api_key):
    return f"{_BASE_GEMINI}/gemini-2.5-flash:generateContent?key={api_key}"

def url_gemini_imagen(api_key):
    return f"{_BASE_GEMINI}/imagen-4.0-generate-001:predict?key={api_key}"

def url_pollinations_texto(query_encoded):
    return f"https://pollinations.ai{query_encoded}"

def url_pollinations_imagen(prompt_encoded, w, h, seed):
    return f"https://pollinations.ai{prompt_encoded}?width={w}&height={h}&seed={seed}&model=flux&nologo=true"

def url_tiktok_busqueda(q_encoded):
    return f"https://tiktok.com{q_encoded}"

def url_youtube_busqueda(q_encoded):
    return f"https://youtube.com{q_encoded}"

def url_crunchyroll_busqueda(q_encoded):
    return f"https://crunchyroll.com{q_encoded}"

def url_justwatch_busqueda(q_encoded):
    return f"https://justwatch.com{q_encoded}"

def url_reddit_subreddit(sub, limit=8):
    return f"https://reddit.com{sub}/hot.json?limit={limit}"

URL_TEST_VELOCIDAD = "https://ovh.net"

def url_whatsapp_directo(numero, texto_encoded=""):
    num = "".join(c for c in str(numero) if c.isdigit())
    base = "https://" + "wa.me/" + num
    return f"{base}?text={texto_encoded}" if texto_encoded else base
