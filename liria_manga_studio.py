import os, re, time, json, urllib.parse, urllib.request
from PIL import Image, ImageDraw, ImageFont

CARPETA_MANGA = "salidas_liria/Manga_Liria"
ARCHIVO_APRENDIZAJE_MANGA = "aprendizaje_manga_liria.json"
os.makedirs(CARPETA_MANGA, exist_ok=True)

def _cargar_aprendizaje():
    if os.path.exists(ARCHIVO_APRENDIZAJE_MANGA):
        try: return json.load(open(ARCHIVO_APRENDIZAJE_MANGA, encoding="utf-8"))
        except Exception: pass
    return {"nivel": 1, "paginas_creadas": 0, "estilo_favorito": "shonen", "trazos": ["entintado_gpen", "trama_screentone"]}

def _guardar_aprendizaje(datos):
    json.dump(datos, open(ARCHIVO_APRENDIZAJE_MANGA, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

def _fuente(tam):
    for r in ["/system/fonts/Roboto-Bold.ttf", "/system/fonts/Roboto-Regular.ttf"]:
        if os.path.exists(r):
            try: return ImageFont.truetype(r, tam)
            except Exception: pass
    return ImageFont.load_default()

def _generar_vineta_ia(prompt, w, h, seed):
    try:
        p = urllib.parse.quote(f"japanese manga panel, black and white ink lineart, screentone shading, dramatic anime composition, {prompt[:180]}")
        url = f"https://pollinations.ai{p}?width={w}&height={h}&seed={seed}&model=flux&nologo=true"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 LiriaManga/2.0"})
        with urllib.request.urlopen(req, timeout=16) as r:
            datos = r.read()
            if len(datos) > 6000:
                tmp = os.path.join(CARPETA_MANGA, f"_tmp_{seed}.png")
                with open(tmp, "wb") as f:
                    f.write(datos)
                im = Image.open(tmp).convert("L").resize((w, h))
                try: os.remove(tmp)
                except Exception: pass
                return im
    except Exception:
        pass
    im = Image.new("L", (w, h), 245)
    d = ImageDraw.Draw(im)
    for y in range(0, h, 8):
        d.line([(0, y), (w, y)], fill=225, width=1)
    cx, cy = w // 2, h // 2
    d.ellipse([cx - 65, cy - 75, cx + 65, cy + 75], fill=252, outline=20, width=4)
    d.polygon([(cx - 80, cy - 10), (cx - 40, cy - 110), (cx, cy - 90), (cx + 45, cy - 105), (cx + 80, cy - 10)], fill=25)
    d.ellipse([cx - 32, cy - 12, cx - 12, cy + 12], fill=20)
    d.ellipse([cx + 12, cy - 12, cx + 32, cy + 12], fill=20)
    return im

def _dibujar_bocadillo(draw, texto, x, y, max_w=320):
    palabras = texto.split()
    lineas, actual = [], ""
    for p in palabras:
        if len(actual + " " + p) <= 22:
            actual = (actual + " " + p).strip()
        else:
            lineas.append(actual)
            actual = p
    if actual: lineas.append(actual)
    lineas = lineas[:3]
    bw = min(max_w, max(150, max(len(l) for l in lineas) * 14 + 36))
    bh = len(lineas) * 28 + 30
    draw.ellipse([x, y, x + bw, y + bh], fill=255, outline=15, width=4)
    draw.polygon([(x + bw // 2 - 12, y + bh - 4), (x + bw // 2 + 12, y + bh - 4), (x + bw // 2 - 20, y + bh + 22)], fill=255, outline=15)
    fnt = _fuente(20)
    for idx, l in enumerate(lineas):
        draw.text((x + 18, y + 14 + idx * 26), l, fill=10, font=fnt)

def crear_pagina_manga_completa(tema, dialogos=None):
    ap = _cargar_aprendizaje()
    ap["paginas_creadas"] += 1
    ap["nivel"] = 1 + (ap["paginas_creadas"] // 2)
    _guardar_aprendizaje(ap)

    W, H = 900, 1300
    pagina = Image.new("L", (W, H), 255)
    draw = ImageDraw.Draw(pagina)
    draw.rectangle([20, 20, W - 20, H - 20], outline=10, width=6)

    v1 = _generar_vineta_ia(f"{tema}, wide establishing shot", 820, 380, int(time.time()) % 9000 + 1)
    pagina.paste(v1, (40, 40))
    draw.rectangle([40, 40, 860, 420], outline=10, width=5)

    v2 = _generar_vineta_ia(f"{tema}, character close up intense expression", 395, 400, int(time.time()) % 9000 + 2)
    pagina.paste(v2, (40, 445))
    draw.rectangle([40, 445, 435, 845], outline=10, width=5)

    v3 = _generar_vineta_ia(f"{tema}, dynamic action attack pose", 395, 400, int(time.time()) % 9000 + 3)
    pagina.paste(v3, (465, 445))
    draw.rectangle([465, 445, 860, 845], outline=10, width=5)

    v4 = _generar_vineta_ia(f"{tema}, dramatic climax ending scene", 820, 390, int(time.time()) % 9000 + 4)
    pagina.paste(v4, (40, 870))
    draw.rectangle([40, 870, 860, 1260], outline=10, width=5)

    d_list = dialogos or ["¡Este poder apenas comienza!", "¡No retrocederé jamás!"]
    _dibujar_bocadillo(draw, d_list[0], 65, 60)
    if len(d_list) > 1:
        _dibujar_bocadillo(draw, d_list[1], 490, 465)

    ruta = os.path.join(CARPETA_MANGA, f"Manga_Pag_{int(time.time())}.png")
    pagina.convert("RGB").save(ruta, quality=95)
    return ruta, ap["nivel"]

def procesar_manga_studio(texto):
    low = texto.strip().lower()
    if any(p in low for p in ["nivel manga", "aprendizaje manga", "estadisticas manga"]):
        ap = _cargar_aprendizaje()
        return f"ESTUDIO DE MANGA LIRIA:\n• Nivel Artístico: {ap['nivel']}x\n• Páginas creadas: {ap['paginas_creadas']}\n• Técnicas dominadas: {', '.join(ap['trazos'])}"
    m = re.match(r"^(?:crea|dibuja|genera|haz)\s+(?:un\s+|una\s+)?(?:manga|pagina\s+de\s+manga|página\s+de\s+manga|comic|cómic)\s+(?:de|sobre)?\s*(.+)$", texto.strip(), re.IGNORECASE)
    if m:
        contenido = m.group(1).strip()
        partes = [p.strip() for p in contenido.split("|")]
        tema = partes[0]
        dialogos = partes[1:] if len(partes) > 1 else None
        ruta, nivel = crear_pagina_manga_completa(tema, dialogos)
        return f"IMG_BIZ::{ruta}::¡Página de Manga creada! (Nivel Artístico de Liria: {nivel}x). Guardada en Descargas/Liria_AI."
    return None
