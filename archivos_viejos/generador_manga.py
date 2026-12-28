import os
import time
import math
import random
import textwrap
import datetime
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
import requests
import urllib3
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageOps
from kivy.utils import platform
from rutas_sistema import ruta_datos, registrar_error_silencioso

try:
    from firma_autor import estampar_firma_imagen
except Exception:
    estampar_firma_imagen = lambda r: None

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def _dir_salida():
    for base in ("/sdcard/Download/Liria_AI/Mangas_Liria", ruta_datos("Mangas_Liria")):
        try:
            os.makedirs(base, exist_ok=True)
            test_f = os.path.join(base, ".ok")
            with open(test_f, "w", encoding="utf-8") as f:
                f.write("1")
            os.remove(test_f)
            return base
        except Exception:
            continue
    fb = ruta_datos("mangas")
    os.makedirs(fb, exist_ok=True)
    return fb

CARPETA_SALIDA = _dir_salida()

def _notificar_galeria(ruta_archivo):
    if platform != "android" or not ruta_archivo or not os.path.exists(ruta_archivo):
        return
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        MediaScannerConnection = autoclass("android.media.MediaScannerConnection")
        ctx = PythonActivity.mActivity.getApplicationContext()
        MediaScannerConnection.scanFile(ctx, [os.path.abspath(ruta_archivo)], ["image/png"], None)
    except Exception:
        pass

def _obtener_api_key():
    try:
        rk = ruta_datos("pollinations_key.txt")
        if os.path.exists(rk):
            with open(rk, "r", encoding="utf-8") as f:
                return f.read().strip()
    except Exception:
        pass
    return os.environ.get("POLLINATIONS_API_KEY", "").strip()

def _fuente(tam):
    for r in ("/system/fonts/Roboto-Bold.ttf", "/system/fonts/Roboto-Regular.ttf", "/system/fonts/DroidSans-Bold.ttf"):
        if os.path.exists(r):
            try:
                return ImageFont.truetype(r, tam)
            except Exception:
                pass
    return ImageFont.load_default()
def _aplicar_screentone_bn(img_rgb):
    gris = ImageOps.autocontrast(img_rgb.convert("L"), cutoff=2)
    w, h = gris.size
    trama = Image.new("L", (8, 8), 0)
    ImageDraw.Draw(trama).point((2, 2), fill=150)
    patron = Image.new("L", (w, h), 0)
    for y in range(0, h, 8):
        for x in range(0, w, 8):
            patron.paste(trama, (x, y))
    mascara_oscura = gris.point(lambda p: 255 if p < 85 else 0)
    gris = Image.composite(patron, gris, mascara_oscura)
    return gris.convert("RGB")

def _arte_procedural_manga(w, h, semilla, modo="accion"):
    rng = random.Random(semilla)
    img = Image.new("RGB", (w, h), (16, 22, 36))
    d = ImageDraw.Draw(img)

    for y in range(0, h, 4):
        t = y / max(1, h)
        if modo == "portada":
            c = (int(12 + 45 * t), int(18 + 30 * t), int(48 + 85 * (1 - t)))
        elif modo == "energia":
            c = (int(10 + 25 * t), int(24 + 55 * t), int(58 + 75 * t))
        else:
            c = (int(22 + 30 * t), int(26 + 34 * t), int(42 + 48 * t))
        d.line([(0, y), (w, y)], fill=c, width=4)

    cx, cy = int(w * 0.5), int(h * 0.34)
    radio_base = min(w, h) // 4
    color_aura = (0, 230, 255) if modo != "portada" else (245, 165, 25)
    for r in range(radio_base + 45, radio_base - 10, -12):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color_aura)
    d.ellipse([cx - radio_base + 10, cy - radio_base + 10, cx + radio_base - 10, cy + radio_base - 10], fill=(242, 250, 255))

    for ang in range(0, 360, 10):
        rad = math.radians(ang)
        x1 = cx + int(math.cos(rad) * (radio_base + 15))
        y1 = cy + int(math.sin(rad) * (radio_base + 15))
        x2 = cx + int(math.cos(rad) * max(w, h))
        y2 = cy + int(math.sin(rad) * max(w, h))
        d.line([(x1, y1), (x2, y2)], fill=(210, 235, 255), width=2)

    px, py = w // 2, int(h * 0.56)
    escala = min(w, h) / 420.0
    sw = int(90 * escala)

    d.polygon([(px - sw, h), (px + sw, h), (px + int(sw * 0.6), py), (px - int(sw * 0.6), py)], fill=(12, 15, 24), outline=color_aura, width=2)
    d.polygon([(px - int(sw * 0.65), py + 6), (px + int(sw * 0.65), py + 6), (px + int(sw * 1.25), py + int(45 * escala)), (px - int(sw * 1.1), py + int(32 * escala))], fill=(220, 35, 60))

    hr = int(42 * escala)
    d.ellipse([px - hr, py - hr * 2, px + hr, py], fill=(15, 18, 28), outline=(90, 120, 160), width=2)
    d.polygon([
        (px - int(hr * 1.2), py - int(hr * 1.2)),
        (px - int(hr * 0.8), py - int(hr * 2.5)),
        (px, py - int(hr * 2.0)),
        (px + int(hr * 0.8), py - int(hr * 2.5)),
        (px + int(hr * 1.2), py - int(hr * 1.2)),
    ], fill=(15, 18, 28))

    ew = int(16 * escala)
    eh = int(6 * escala)
    d.polygon([(px - hr // 2 - ew, py - hr), (px - hr // 2 + 4, py - hr + eh), (px - hr // 2 - ew + 4, py - hr + eh * 2)], fill=(255, 215, 45))
    d.polygon([(px + hr // 2 + ew, py - hr), (px + hr // 2 - 4, py - hr + eh), (px + hr // 2 + ew - 4, py - hr + eh * 2)], fill=(255, 215, 45))

    d.line([(px - int(110 * escala), py + int(75 * escala)), (px + int(130 * escala), py - int(95 * escala))], fill=(255, 255, 255), width=max(3, int(6 * escala)))
    d.line([(px - int(110 * escala), py + int(75 * escala)), (px + int(130 * escala), py - int(95 * escala))], fill=color_aura, width=max(1, int(2 * escala)))

    for _ in range(35):
        rx, ry = rng.randint(8, w - 8), rng.randint(8, h - 8)
        d.ellipse([rx, ry, rx + 4, ry + 4], fill=color_aura)

    return ImageEnhance.Contrast(img).enhance(1.15)

def _obtener_ilustracion(prompt_en, w, h, semilla, modo_respaldo="accion", blanco_y_negro=False):
    q = urllib.parse.quote(str(prompt_en or "anime battle")[:260])
    urls = [
        f"https://pollinations.ai{q}?width={w}&height={h}&seed={semilla}&model=flux&nologo=true",
        f"https://pollinations.ai{q}?width={w}&height={h}&seed={semilla}&model=flux&nologo=true",
    ]
    headers = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) LiriaAI/2.0"}
    api_key = _obtener_api_key()
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    for url in urls:
        try:
            r = requests.get(url, headers=headers, timeout=18, verify=False)
            if r.status_code == 200 and len(r.content) > 4500:
                with Image.open(BytesIO(r.content)) as im_web:
                    res = im_web.convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
                    return _aplicar_screentone_bn(res) if blanco_y_negro else res
        except Exception as e:
            registrar_error_silencioso("generador_manga_img", e)

    arte_fb = _arte_procedural_manga(w, h, semilla, modo=modo_respaldo)
    return _aplicar_screentone_bn(arte_fb) if blanco_y_negro else arte_fb
def _dibujar_globo(draw, x1, y1, x2, y2, texto, fuente, fondo=(255, 255, 255), borde=(15, 23, 42), color_txt=(15, 23, 42)):
    ancho_px = max(120, x2 - x1 - 24)
    chars_linea = max(16, ancho_px // 11)
    lineas = textwrap.wrap(texto.strip(), width=chars_linea)[:3]
    alto_box = max(56, 20 + len(lineas) * 24)
    bx1, by1, bx2, by2 = x1 + 12, y2 - alto_box - 12, x2 - 12, y2 - 12

    cx_pico = (bx1 + bx2) // 2
    draw.polygon([(cx_pico - 12, by1 + 2), (cx_pico + 12, by1 + 2), (cx_pico - 4, by1 - 16)], fill=fondo, outline=borde)
    draw.rounded_rectangle([bx1, by1, bx2, by2], radius=14, fill=fondo, outline=borde, width=3)
    draw.line([(cx_pico - 10, by1), (cx_pico + 10, by1)], fill=fondo, width=4)

    for i, ln in enumerate(lineas):
        draw.text((bx1 + 14, by1 + 9 + i * 23), ln, fill=color_txt, font=fuente)

def crear_pagina_manga(tema="Batalla Cibernética", estilo="Shonen", dialogos_custom=None, capitulo=1, num_pagina=1, carpeta_destino=None):
    W, H = 900, 1280
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([20, 20, W - 20, H - 68], outline=(15, 23, 42), width=6)

    f_hdr = _fuente(22)
    f_dia = _fuente(18)
    f_sfx = _fuente(28)

    es_bn = any(k in str(estilo).lower() for k in ("blanco y negro", "ink", "seinen"))
    d.text((38, 28), f"CAP.{capitulo:02d} • {str(tema).upper()[:30]} • {str(estilo).upper()}", fill=(15, 23, 42), font=f_hdr)
    d.text((W - 140, 28), f"PÁG. {num_pagina:02d}", fill=(15, 23, 42), font=f_hdr)

    d_list = dialogos_custom if isinstance(dialogos_custom, (list, tuple)) and len(dialogos_custom) >= 4 else [
        f"¡El destino de {tema} se decide en este instante!",
        "¡El poder del núcleo acaba de despertar!",
        "¡No daré ni un solo paso atrás!",
        f"Capítulo {capitulo} • Continuará en la próxima batalla...",
    ]

    paneles = [
        {
            "box": (38, 66, W - 38, 440),
            "prompt": f"anime manga wide shot {tema}, dramatic skyline, {estilo} manga ink illustration, crisp lineart",
            "dialogo": d_list[0],
            "sfx": "¡DOOOOM!",
            "modo": "accion",
        },
        {
            "box": (38, 456, 442, 850),
            "prompt": f"close up anime hero eyes glowing power aura {tema}, {estilo} manga style, high contrast",
            "dialogo": d_list[1],
            "sfx": "¡SHING!",
            "modo": "energia",
        },
        {
            "box": (458, 456, W - 38, 850),
            "prompt": f"anime rival warrior leaping with energy blade {tema}, dynamic speed lines, {estilo} manga",
            "dialogo": d_list[2],
            "sfx": "¡ZAS!",
            "modo": "accion",
        },
        {
            "box": (38, 866, W - 38, H - 84),
            "prompt": f"epic anime final clash explosion lightning shockwave {tema}, {estilo} manga double spread",
            "dialogo": d_list[3],
            "sfx": "¡KRAKOOOM!",
            "modo": "energia",
        },
    ]

    semilla_base = int(time.time()) + num_pagina * 101

    def _generar_vineta(args):
        idx, p = args
        x1, y1, x2, y2 = p["box"]
        return idx, _obtener_ilustracion(p["prompt"], x2 - x1, y2 - y1, semilla_base + idx * 17, p["modo"], es_bn)

    artes = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for idx, arte in pool.map(_generar_vineta, enumerate(paneles)):
            artes[idx] = arte

    for idx, p in enumerate(paneles):
        x1, y1, x2, y2 = p["box"]
        img.paste(artes[idx], (x1, y1))
        d.rectangle([x1, y1, x2, y2], outline=(15, 23, 42), width=4)

        sfx = p["sfx"]
        for ox, oy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
            d.text((x1 + 16 + ox, y1 + 14 + oy), sfx, fill=(255, 255, 255), font=f_sfx)
        d.text((x1 + 16, y1 + 14), sfx, fill=(220, 38, 38), font=f_sfx)

        _dibujar_globo(d, x1, y1, x2, y2, p["dialogo"], f_dia)

    carpeta = carpeta_destino or _dir_salida()
    os.makedirs(carpeta, exist_ok=True)
    ruta = os.path.join(carpeta, f"Manga_Cap{capitulo}_P{num_pagina}_{datetime.datetime.now().strftime('%H%M%S')}.png")
    img.save(ruta, "PNG")
    estampar_firma_imagen(ruta)
    _notificar_galeria(ruta)
    return ruta

def crear_capitulo_completo(tema="Batalla Cibernética", estilo="Shonen", capitulo=1, paginas=2):
    sub_dir = os.path.join(_dir_salida(), f"Capitulo_{capitulo:02d}_{int(time.time())}")
    os.makedirs(sub_dir, exist_ok=True)
    rutas_png = []
    for p in range(1, max(1, min(4, int(paginas))) + 1):
        r = crear_pagina_manga(tema=tema, estilo=estilo, capitulo=capitulo, num_pagina=p, carpeta_destino=sub_dir)
        rutas_png.append(r)

    ruta_pdf = os.path.join(sub_dir, f"Capitulo_{capitulo:02d}_{tema[:20].replace(' ', '_')}.pdf")
    imgs_pdf = []
    try:
        for rp in rutas_png:
            if os.path.exists(rp):
                with Image.open(rp) as im:
                    imgs_pdf.append(im.convert("RGB"))
        if imgs_pdf:
            imgs_pdf[0].save(ruta_pdf, save_all=True, append_images=imgs_pdf[1:])
    except Exception as e:
        registrar_error_silencioso("manga_pdf", e)
        ruta_pdf = ""
    finally:
        for im in imgs_pdf:
            try:
                im.close()
            except Exception:
                pass

    return rutas_png[0], ruta_pdf, sub_dir

def crear_webtoon_vertical(tema="Crónicas de Neón"):
    W, H = 800, 2200
    img = Image.new("RGB", (W, H), (12, 16, 28))
    d = ImageDraw.Draw(img)
    f_dia = _fuente(20)
    semilla = int(time.time())

    escenas = [
        (30, 40, W - 30, 700, f"webtoon vertical panel anime hero looking at cyber city {tema}, vibrant colors", f"Todo comenzó bajo el cielo de {tema}..."),
        (30, 760, W - 30, 1420, f"webtoon action close up glowing energy aura {tema}, dynamic anime style", "¡No permitiré que destruyan nuestro mundo!"),
        (30, 1480, W - 30, 2120, f"webtoon epic anime ultimate attack shockwave {tema}, cinematic lighting", "¡Despierta, poder absoluto!"),
    ]

    def _gen_escena(args):
        idx, (x1, y1, x2, y2, pr, _) = args
        return idx, _obtener_ilustracion(pr, x2 - x1, y2 - y1, semilla + idx * 23, "energia")

    artes_wt = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for idx, arte in pool.map(_gen_escena, enumerate(escenas)):
            artes_wt[idx] = arte

    for i, (x1, y1, x2, y2, _, dia) in enumerate(escenas):
        img.paste(artes_wt[i], (x1, y1))
        d.rectangle([x1, y1, x2, y2], outline=(0, 240, 255), width=4)
        _dibujar_globo(d, x1, y1, x2, y2, dia, f_dia)

    ruta = os.path.join(_dir_salida(), f"Webtoon_{datetime.datetime.now().strftime('%H%M%S')}.png")
    img.save(ruta, "PNG")
    estampar_firma_imagen(ruta)
    _notificar_galeria(ruta)
    return ruta

def crear_ficha_personaje(nombre="Kaelen", poder="Relámpago Cuántico", rango="Rango S"):
    W, H = 840, 1180
    prompt = f"anime character design sheet portrait {nombre}, {poder} aura, futuristic outfit, vibrant cel shading, no text"
    img = _obtener_ilustracion(prompt, W, H, int(time.time()), modo_respaldo="energia")
    d = ImageDraw.Draw(img)
    d.rectangle([20, 20, W - 20, H - 64], outline=(0, 240, 255), width=5)
    d.rounded_rectangle([40, H - 230, W - 40, H - 84], radius=14, fill=(10, 15, 28), outline=(245, 158, 11), width=3)
    d.text((62, H - 212), f"PERSONAJE: {str(nombre).upper()[:24]}  |  {str(rango).upper()}", fill=(0, 240, 255), font=_fuente(24))
    d.text((62, H - 172), f"HABILIDAD: {str(poder)[:38]}", fill=(255, 255, 255), font=_fuente(20))
    d.text((62, H - 132), "DATABOOK OFICIAL • LIRIA AI MANGA STUDIO", fill=(245, 158, 11), font=_fuente(18))

    ruta = os.path.join(_dir_salida(), f"Ficha_{datetime.datetime.now().strftime('%H%M%S')}.png")
    img.save(ruta, "PNG")
    estampar_firma_imagen(ruta)
    _notificar_galeria(ruta)
    return ruta

def crear_portada_manga(titulo="Liria: Ascensión"):
    W, H = 900, 1280
    prompt_portada = (
        f"official shonen manga volume 1 cover illustration for {titulo}, "
        "heroic anime warrior with glowing energy sword, dramatic lighting, vibrant colors, crisp lineart, no text"
    )
    img = _obtener_ilustracion(prompt_portada, W, H, int(time.time()), modo_respaldo="portada")
    d = ImageDraw.Draw(img)

    d.rectangle([24, 24, W - 24, H - 68], outline=(0, 240, 255), width=6)
    d.rectangle([34, 34, W - 34, H - 78], outline=(245, 158, 11), width=2)

    d.rounded_rectangle([54, 52, 340, 108], radius=10, fill=(245, 158, 11))
    d.text((74, 62), "VOLUMEN 01 • EDICIÓN PRO", fill=(12, 18, 34), font=_fuente(20))

    f_tit = _fuente(54)
    lineas_tit = textwrap.wrap(str(titulo).upper(), width=18)[:3]
    for i, ln in enumerate(lineas_tit):
        y_t = 130 + i * 64
        for ox, oy in [(-3, 3), (3, 3), (0, -2)]:
            d.text((58 + ox, y_t + oy), ln, fill=(8, 12, 24), font=f_tit)
        d.text((58, y_t), ln, fill=(255, 255, 255), font=f_tit)

    d.rounded_rectangle([54, H - 145, W - 54, H - 92], radius=10, fill=(10, 14, 26), outline=(0, 240, 255), width=2)
    d.text((74, H - 130), "LIRIA AI MANGA STUDIO • OBRA ORIGINAL", fill=(0, 240, 255), font=_fuente(21))

    carpeta = _dir_salida()
    ruta = os.path.join(carpeta, f"Portada_{datetime.datetime.now().strftime('%H%M%S')}.png")
    img.save(ruta, "PNG")
    estampar_firma_imagen(ruta)
    _notificar_galeria(ruta)
    return ruta
