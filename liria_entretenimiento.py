import re, urllib.parse, webbrowser

def procesar_entretenimiento(texto):
    low = texto.strip().lower()
    if low in ["cine y tiktok", "entretenimiento", "apps de video"]:
        return "ACCESO RÁPIDO: Escribe 'busca en tiktok [tema]', 'busca en youtube [tema]' o 'ver anime [nombre]'."
    plataformas = [
        ("tiktok", "https://" + "https://tiktok.com"),
        ("youtube", "https://" + "https://youtube.com"),
        ("anime", "https://" + "https://crunchyroll.com")
    ]
    for plat, base in plataformas:
        m = re.search(rf"(?:busca\s+en\s+{plat}|ver\s+{plat}|{plat})\s+(.+)$", low)
        if m:
            q = m.group(1).strip()
            webbrowser.open(base + urllib.parse.quote(q))
            return f"Abriendo '{q}' en {plat.title()}..."
    return None
