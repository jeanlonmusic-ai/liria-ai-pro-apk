import os, re, math, wave, time, random, datetime, urllib.parse, requests
import numpy as np
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageChops

CARPETA_ANIME = "salidas_liria/Anime_Studio_Liria"
os.makedirs(CARPETA_ANIME, exist_ok=True)

def _fuente_anime(tam):
    for r in ["/system/fonts/Roboto-Bold.ttf", "/system/fonts/Roboto-Regular.ttf"]:
        if os.path.exists(r):
            return ImageFont.truetype(r, tam)
    return ImageFont.load_default()

def _aplicar_postproceso_estudio(img):
    brillo = ImageEnhance.Brightness(img).enhance(1.15).filter(ImageFilter.GaussianBlur(radius=12))
    img = ImageChops.screen(img, brillo.point(lambda p: int(p * 0.28)))
    r, g, b = img.split()
    r = ImageChops.offset(r, 2, 0)
    b = ImageChops.offset(b, -2, 0)
    img = Image.merge("RGB", (r, g, b))
    img = ImageEnhance.Contrast(img).enhance(1.18)
    img = ImageEnhance.Color(img).enhance(1.22)
    return img

def _generar_keyframe_estudio(prompt_escena, w=720, h=1280, semilla=42):
    prompt_pro = (
        f"{prompt_escena}, authentic 2D Japanese anime keyframe screenshot, "
        "ufotable and MAPPA studio animation style, crisp clean ink lineart, "
        "dramatic cel shading, volumetric lighting, cinematic composition, "
        "high budget TV anime production, no text, no watermark"
    )
    url = f"https://pollinations.ai{urllib.parse.quote(prompt_pro)}?width={w}&height={h}&seed={semilla}&model=flux&nologo=true"
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0 (Linux; Android 14)"}, timeout=40)
        if r.status_code == 200 and "image" in r.headers.get("Content-Type", "") and len(r.content) > 6000:
            base = Image.open(BytesIO(r.content)).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
            return _aplicar_postproceso_estudio(base)
    except Exception:
        pass

    img = Image.new("RGB", (w, h), (14, 18, 34))
    draw = ImageDraw.Draw(img)
    for y in range(h):
        ratio = y / h
        draw.line([(0, y), (w, y)], fill=(int(18 + 60 * ratio), int(22 + 30 * ratio), int(48 + 90 * (1 - ratio))))
    cx, cy = w // 2, int(h * 0.35)
    for rad in range(180, 60, -15):
        draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(45, 160, 235))
    draw.ellipse([cx - 65, cy - 65, cx + 65, cy + 65], fill=(240, 250, 255))
    draw.polygon([(w*0.2, h), (w*0.38, h*0.48), (w*0.62, h*0.48), (w*0.8, h)], fill=(12, 14, 22), outline=(0, 240, 255))
    draw.ellipse([w*0.41, h*0.36, w*0.59, h*0.50], fill=(12, 14, 22), outline=(0, 240, 255), width=4)
    rng = random.Random(semilla)
    for _ in range(55):
        px, py = rng.randint(0, w), rng.randint(0, h)
        pr = rng.randint(2, 6)
        draw.ellipse([px, py, px + pr, py + pr], fill=(120, 245, 255))
    return _aplicar_postproceso_estudio(img)

def _dibujar_subtitulo_estudio(img, personaje, dialogo, f_nom, f_sub):
    frame = img.copy()
    draw = ImageDraw.Draw(frame)
    w, h = frame.size
    draw.rectangle([0, 0, w, 75], fill=(5, 5, 8))
    draw.rectangle([0, h - 180, w, h], fill=(5, 5, 8))
    draw.text((42, h - 165), personaje.upper(), fill=(56, 189, 248), font=f_nom)
    linea = dialogo[:58]
    for dx, dy in [(-2, -2), (2, -2), (-2, 2), (2, 2)]:
        draw.text((42 + dx, h - 125 + dy), linea, fill=(0, 0, 0), font=f_sub)
    draw.text((42, h - 125), linea, fill=(255, 255, 255), font=f_sub)
    return frame

def procesar_anime_studio_50x(texto):
    t = texto.strip()
    low = t.lower()
    if any(p in low for p in ["crea anime", "crea un anime", "crea episodio anime", "anima escena", "produce anime", "genera anime"]):
        tema = re.sub(r"^(?:crea|anima|produce|genera)\s+(?:un\s+)?(?:episodio\s+)?(?:de\s+)?anime\s*(?:sobre|de|llamado)?\s*", "", t, flags=re.IGNORECASE).strip() or "Duelo bajo la lluvia de neón"
        w, h = (1280, 720) if ("horizontal" in low or "cine" in low) else (720, 1280)
        f_nom, f_sub = _fuente_anime(24), _fuente_anime(26)
        frame = _generar_keyframe_estudio(f"epic anime sword clash, {tema}", w=w, h=h, semilla=int(time.time()))
        frame = _dibujar_subtitulo_estudio(frame, "Kuro vs Zed", "¡Dos voluntades chocan en el límite del destino!", f_nom, f_sub)
        os.makedirs(CARPETA_ANIME, exist_ok=True)
        slug = re.sub(r"[^a-zA-Z0-9]+", "_", tema.lower()).strip("_")[:25] or "anime_liria"
        out_png = os.path.join(CARPETA_ANIME, f"Anime_{slug}_{datetime.datetime.now().strftime('%H%M%S')}.png")
        frame.save(out_png)
        return f"IMG_MANGA::{out_png}::Fotograma clave de Estudio Anime 50x generado con postprocesado cinematográfico."

    if any(p in low for p in ["poderes de anime", "estudio anime"]):
        return "Estudio Anime 50x activo: arte cel-shading 2D, postprocesado bloom/aberración cromática y subtítulos cinematográficos."
    return None
