import os, time, math, random, textwrap, datetime, urllib.parse, requests, urllib3
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
from firma_autor import estampar_firma_imagen
from rutas_sistema import ruta_datos, registrar_error_silencioso

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def _dir_salida():
    base = "/sdcard/Download/Liria_AI/Mangas_Liria" if os.path.exists("/sdcard/Download") else ruta_datos("Mangas_Liria")
    os.makedirs(base, exist_ok=True)
    return base

CARPETA_SALIDA = _dir_salida()

def _fuente(tam):
    for r in ["/system/fonts/Roboto-Bold.ttf", "/system/fonts/Roboto-Regular.ttf", "/system/fonts/DroidSans-Bold.ttf"]:
        if os.path.exists(r):
            try:
                return ImageFont.truetype(r, tam)
            except Exception:
                pass
    return ImageFont.load_default()

def _arte_procedural_manga(w, h, semilla, modo="accion"):
    rng = random.Random(semilla)
    img = Image.new("RGB", (w, h), (16, 22, 36))
    d = ImageDraw.Draw(img)

    # Degradado dramático de fondo
    for y in range(0, h, 4):
        t = y / max(1, h)
        if modo == "portada":
            c = (int(12 + 45 * t), int(18 + 30 * t), int(48 + 85 * (1 - t)))
        elif modo == "energia":
            c = (int(10 + 25 * t), int(24 + 55 * t), int(58 + 75 * t))
        else:
            c = (int(22 + 30 * t), int(26 + 34 * t), int(42 + 48 * t))
        d.line([(0, y), (w, y)], fill=c, width=4)

    # Luna / Sol energético
    cx, cy = int(w * 0.5), int(h * 0.34)
    radio_base = min(w, h) // 4
    color_aura = (0, 230, 255) if modo != "portada" else (245, 165, 25)
    for r in range(radio_base + 45, radio_base - 10, -12):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color_aura)
    d.ellipse([cx - radio_base + 10, cy - radio_base + 10, cx + radio_base - 10, cy + radio_base - 10], fill=(242, 250, 255))

    # Líneas cinéticas manga
    for ang in range(0, 360, 10):
        rad = math.radians(ang)
        x1 = cx + int(math.cos(rad) * (radio_base + 15))
        y1 = cy + int(math.sin(rad) * (radio_base + 15))
        x2 = cx + int(math.cos(rad) * max(w, h))
        y2 = cy + int(math.sin(rad) * max(w, h))
        d.line([(x1, y1), (x2, y2)], fill=(210, 235, 255), width=2)

    # Silueta de guerrero anime en primer plano
    px, py = w // 2, int(h * 0.56)
    escala = min(w, h) / 420.0
    sw = int(90 * escala)
    sh = int(140 * escala)

    # Capa y bufanda
    d.polygon([(px - sw, h), (px + sw, h), (px + int(sw * 0.6), py), (px - int(sw * 0.6), py)], fill=(12, 15, 24), outline=color_aura, width=2)
    d.polygon([(px - int(sw * 0.65), py + 6), (px + int(sw * 0.65), py + 6), (px + int(sw * 1.25), py + int(45 * escala)), (px - int(sw * 1.1), py + int(32 * escala))], fill=(220, 35, 60))

    # Cabeza y cabello anime puntiagudo
    hr = int(42 * escala)
    d.ellipse([px - hr, py - hr * 2, px + hr, py], fill=(15, 18, 28), outline=(90, 120, 160), width=2)
    d.polygon([
        (px - int(hr * 1.2), py - int(hr * 1.2)),
        (px - int(hr * 0.8), py - int(hr * 2.5)),
        (px, py - int(hr * 2.0)),
        (px + int(hr * 0.8), py - int(hr * 2.5)),
        (px + int(hr * 1.2), py - int(hr * 1.2)),
    ], fill=(15, 18, 28))

    # Ojos brillantes
    ew = int(16 * escala)
    eh = int(6 * escala)
    d.polygon([(px - hr // 2 - ew, py - hr), (px - hr // 2 + 4, py - hr + eh), (px - hr // 2 - ew + 4, py - hr + eh * 2)], fill=(255, 215, 45))
    d.polygon([(px + hr // 2 + ew, py - hr), (px + hr // 2 - 4, py - hr + eh), (px + hr // 2 + ew - 4, py - hr + eh * 2)], fill=(255, 215, 45))

    # Destello de espada
    d.line([(px - int(110 * escala), py + int(75 * escala)), (px + int(130 * escala), py - int(95 * escala))], fill=(255, 255, 255), width=max(3, int(6 * escala)))
    d.line([(px - int(110 * escala), py + int(75 * escala)), (px + int(130 * escala), py - int(95 * escala))], fill=color_aura, width=max(1, int(2 * escala)))

    # Chispas de energía
    for _ in range(35):
        rx, ry = rng.randint(8, w - 8), rng.randint(8, h - 8)
        d.ellipse([rx, ry, rx + 4, ry + 4], fill=color_aura)

    return ImageEnhance.Contrast(img).enhance(1.15)
def _obtener_ilustracion(prompt_en, w, h, semilla, modo_respaldo="accion"):
    url = f"https://pollinations.ai{urllib.parse.quote(prompt_en)}?width={w}&height={h}&seed={semilla}&model=flux&nologo=true"
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0 (Linux; Android 14)"}, timeout=18, verify=False)
        if r.status_code == 200 and "image" in r.headers.get("Content-Type", "") and len(r.content) > 4500:
            return Image.open(BytesIO(r.content)).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
    except Exception as e:
        registrar_error_silencioso("generador_manga_img", e)

    return _arte_procedural_manga(w, h, semilla, modo=modo_respaldo)

def _dibujar_globo(draw, x1, y1, x2, y2, texto, fuente, fondo=(255, 255, 255), borde=(15, 23, 42), color_txt=(15, 23, 42)):
    ancho_px = max(120, x2 - x1 - 24)
    chars_linea = max(16, ancho_px // 11)
    lineas = textwrap.wrap(texto.strip(), width=chars_linea)[:3]
    alto_box = max(56, 20 + len(lineas) * 24)
    bx1, by1, bx2, by2 = x1 + 10, y2 - alto_box - 10, x2 - 10, y2 - 10
    draw.rounded_rectangle([bx1, by1, bx2, by2], radius=12, fill=fondo, outline=borde, width=3)
    for i, ln in enumerate(lineas):
        draw.text((bx1 + 12, by1 + 8 + i * 23), ln, fill=color_txt, font=fuente)

def crear_pagina_manga(tema="Batalla Cibernética", estilo="Shonen"):
    W, H = 900, 1280
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([20, 20, W - 20, H - 68], outline=(15, 23, 42), width=6)

    f_hdr = _fuente(22)
    f_dia = _fuente(18)
    f_sfx = _fuente(28)

    d.text((38, 28), f"MANGA: {tema.upper()[:34]} • {estilo.upper()}", fill=(15, 23, 42), font=f_hdr)

    paneles = [
        {
            "box": (38, 66, W - 38, 440),
            "prompt": f"anime manga wide shot {tema}, dramatic skyline, {estilo} manga ink illustration, crisp lineart",
            "dialogo": f"¡El destino de {tema} se decide en este instante!",
            "sfx": "¡DOOOOM!",
            "modo": "accion"
        },
        {
            "box": (38, 456, 442, 850),
            "prompt": f"close up anime hero eyes glowing power aura {tema}, {estilo} manga style, high contrast",
            "dialogo": "¡El poder del núcleo acaba de despertar!",
            "sfx": "¡SHING!",
            "modo": "energia"
        },
        {
            "box": (458, 456, W - 38, 850),
            "prompt": f"anime rival warrior leaping with energy blade {tema}, dynamic speed lines, {estilo} manga",
            "dialogo": "¡No daré ni un solo paso atrás!",
            "sfx": "¡ZAS!",
            "modo": "accion"
        },
        {
            "box": (38, 866, W - 38, H - 84),
            "prompt": f"epic anime final clash explosion lightning shockwave {tema}, {estilo} manga double spread",
            "dialogo": "Capítulo 1 • Continuará en la próxima batalla...",
            "sfx": "¡KRAKOOOM!",
            "modo": "energia"
        }
    ]

    semilla_base = int(time.time())
    for idx, p in enumerate(paneles):
        x1, y1, x2, y2 = p["box"]
        vw, vh = x2 - x1, y2 - y1
        arte = _obtener_ilustracion(p["prompt"], vw, vh, semilla_base + idx * 17, modo_respaldo=p["modo"])
        img.paste(arte, (x1, y1))
        d.rectangle([x1, y1, x2, y2], outline=(15, 23, 42), width=4)

        sfx = p["sfx"]
        for ox, oy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
            d.text((x1 + 16 + ox, y1 + 14 + oy), sfx, fill=(255, 255, 255), font=f_sfx)
        d.text((x1 + 16, y1 + 14), sfx, fill=(220, 38, 38), font=f_sfx)

        _dibujar_globo(d, x1, y1, x2, y2, p["dialogo"], f_dia)

    ruta = os.path.join(CARPETA_SALIDA, f"Manga_{datetime.datetime.now().strftime('%H%M%S')}.png")
    img.save(ruta, "PNG")
    estampar_firma_imagen(ruta)
    return ruta

def crear_portada_manga(titulo="Liria: Ascensión"):
    W, H = 900, 1280
    prompt_portada = (
        f"official shonen manga volume 1 cover illustration for {titulo}, "
        "heroic anime warrior with glowing energy sword, dramatic lighting, vibrant colors, crisp lineart, no text"
    )
    img = _obtener_ilustracion(prompt_portada, W, H, int(time.time()), modo_respaldo="portada")
    d = ImageDraw.Draw(img)

    # Marco de portada editorial
    d.rectangle([24, 24, W - 24, H - 68], outline=(0, 240, 255), width=6)
    d.rectangle([34, 34, W - 34, H - 78], outline=(245, 158, 11), width=2)

    # Banda superior VOLUMEN 01
    d.rounded_rectangle([54, 52, 340, 108], radius=10, fill=(245, 158, 11))
    d.text((74, 62), "VOLUMEN 01 • EDICIÓN PRO", fill=(12, 18, 34), font=_fuente(20))

    # Título principal con sombra para máxima lectura
    f_tit = _fuente(54)
    lineas_tit = textwrap.wrap(titulo.upper(), width=18)[:3]
    for i, ln in enumerate(lineas_tit):
        y_t = 130 + i * 64
        for ox, oy in [(-3, 3), (3, 3), (0, -2)]:
            d.text((58 + ox, y_t + oy), ln, fill=(8, 12, 24), font=f_tit)
        d.text((58, y_t), ln, fill=(255, 255, 255), font=f_tit)

    # Sello inferior de estudio
    d.rounded_rectangle([54, H - 145, W - 54, H - 92], radius=10, fill=(10, 14, 26), outline=(0, 240, 255), width=2)
    d.text((74, H - 130), "LIRIA AI MANGA STUDIO • OBRA ORIGINAL", fill=(0, 240, 255), font=_fuente(21))

    ruta = os.path.join(CARPETA_SALIDA, f"Portada_{datetime.datetime.now().strftime('%H%M%S')}.png")
    img.save(ruta, "PNG")
    estampar_firma_imagen(ruta)
    return ruta
