import os
import io
import json
import time
import ssl
import urllib.parse
import urllib.request
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from kivy.utils import platform
from rutas_sistema import ruta_datos, registrar_error_silencioso

def _obtener_carpeta_salida():
    for base in ("/sdcard/Download/Liria_AI/Arte_Manga_Liria", ruta_datos("Arte_Manga_Liria")):
        try:
            os.makedirs(base, exist_ok=True)
            test_f = os.path.join(base, ".ok")
            with open(test_f, "w", encoding="utf-8") as f:
                f.write("1")
            os.remove(test_f)
            return base
        except Exception:
            continue
    fb = ruta_datos("arte")
    os.makedirs(fb, exist_ok=True)
    return fb

def _notificar_galeria_android(ruta_archivo):
    if platform != "android" or not ruta_archivo or not os.path.exists(ruta_archivo):
        return
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        MediaScannerConnection = autoclass("android.media.MediaScannerConnection")
        contexto = PythonActivity.mActivity.getApplicationContext()
        MediaScannerConnection.scanFile(contexto, [os.path.abspath(ruta_archivo)], ["image/png"], None)
    except Exception:
        pass

def _registrar_obra_generada(ruta, prompt, estilo, motor):
    ruta_hist = ruta_datos("historial_arte_liria.json")
    hist = []
    if os.path.exists(ruta_hist):
        try:
            with open(ruta_hist, "r", encoding="utf-8") as f:
                hist = json.load(f)
            if not isinstance(hist, list):
                hist = []
        except Exception:
            hist = []
    hist.append({
        "ruta": ruta,
        "prompt": str(prompt or "")[:120],
        "estilo": estilo,
        "motor": motor,
        "ts": int(time.time()),
    })
    try:
        with open(ruta_hist, "w", encoding="utf-8") as f:
            json.dump(hist[-25:], f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def obtener_ultima_obra_generada():
    ruta_hist = ruta_datos("historial_arte_liria.json")
    if os.path.exists(ruta_hist):
        try:
            with open(ruta_hist, "r", encoding="utf-8") as f:
                hist = json.load(f)
            for item in reversed(hist):
                r = item.get("ruta", "")
                if r and os.path.exists(r):
                    return r
        except Exception:
            pass
    carpeta = _obtener_carpeta_salida()
    imgs = sorted(
        [os.path.join(carpeta, fn) for fn in os.listdir(carpeta) if fn.lower().endswith((".png", ".jpg"))],
        key=lambda p: os.path.getmtime(p),
    )
    return imgs[-1] if imgs else None

def _obtener_api_key():
    try:
        rk = ruta_datos("pollinations_key.txt")
        if os.path.exists(rk):
            with open(rk, "r", encoding="utf-8") as f:
                return f.read().strip()
    except Exception:
        pass
    return os.environ.get("POLLINATIONS_API_KEY", "").strip()

def _dimensiones_formato(formato):
    f = str(formato or "vertical").lower()
    if f in ("cuadrado", "square", "1:1"):
        return 1024, 1024
    if f in ("horizontal", "landscape", "16:9"):
        return 1024, 576
    return 768, 1024

def _descargar_ia_real(prompt, ruta_final, estilo, ancho=768, alto=1024):
    est = str(estilo or "anime").lower()
    if "manga" in est:
        prefijo = "black and white manga page, dramatic screentone, crisp ink lineart, dynamic panel composition, masterpiece, "
    elif "anime" in est:
        prefijo = "anime key visual masterpiece, vibrant cel shading, crisp lineart, studio ufotable quality, cinematic lighting, "
    else:
        prefijo = "ultra realistic 8k photography, cinematic lighting, sharp focus, highly detailed, "

    full_prompt = urllib.parse.quote((prefijo + str(prompt or "anime hero"))[:280])
    seed = int(time.time() * 10) % 999999
    urls = [
        f"https://pollinations.ai{full_prompt}?width={ancho}&height={alto}&seed={seed}&model=flux&nologo=true",
        f"https://pollinations.ai{full_prompt}?width={ancho}&height={alto}&seed={seed}&model=flux&nologo=true",
    ]
    headers = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) LiriaAI/2.0"}
    api_key = _obtener_api_key()
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    ctx = ssl._create_unverified_context()
    for url in urls:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=22, context=ctx) as resp:
                datos = resp.read()
            if len(datos) > 6000:
                with Image.open(io.BytesIO(datos)) as im_check:
                    im_rgb = im_check.convert("RGB")
                    if "manga" in est:
                        im_rgb = ImageOps.autocontrast(im_rgb.convert("L")).convert("RGB")
                    im_rgb.save(ruta_final, format="PNG", optimize=True)
                return True
        except Exception as e:
            registrar_error_silencioso("generador_img_online", e)
    return False
def _dibujar_arte_offline(prompt, ruta_final, estilo, W=768, H=1024):
    est = str(estilo or "anime").lower()
    es_manga = "manga" in est
    img = Image.new("RGB", (W, H), (14, 16, 26))
    draw = ImageDraw.Draw(img)

    for y in range(H):
        t = y / float(max(1, H))
        if es_manga:
            v = int(235 * (1 - t * 0.65))
            draw.line([(0, y), (W, y)], fill=(v, v, min(255, v + 8)))
        else:
            r = int(16 * (1 - t) + (165 if "anime" in est else 35) * t)
            g = int(22 * (1 - t) + (65 if "anime" in est else 105) * t)
            b = int(52 * (1 - t) + (175 if "anime" in est else 195) * t)
            draw.line([(0, y), (W, y)], fill=(r, g, b))

    cx, cy = W // 2, int(H * 0.43)
    radio = min(W, H) // 4
    halo_col = (40, 40, 50) if es_manga else (0, 225, 255)
    sol_col = (245, 245, 250) if es_manga else (255, 215, 130)
    draw.ellipse([cx - radio - 16, cy - radio - 16, cx + radio + 16, cy + radio + 16], outline=halo_col, width=6)
    draw.ellipse([cx - radio, cy - radio, cx + radio, cy + radio], fill=sol_col)

    if "anime" in est or es_manga:
        piel = (250, 248, 252) if es_manga else (255, 232, 214)
        pelo = (22, 22, 30) if es_manga else (35, 25, 68)
        ojo = (30, 30, 40) if es_manga else (15, 155, 245)
        draw.ellipse([cx - 110, cy - 120, cx + 110, cy + 120], fill=piel, outline=(25, 20, 40), width=4)
        draw.polygon([
            (cx - 128, cy - 20), (cx - 72, cy - 168), (cx, cy - 142),
            (cx + 76, cy - 164), (cx + 128, cy - 15), (cx + 92, cy + 82), (cx - 92, cy + 82)
        ], fill=pelo)
        for dx in (-45, 45):
            draw.ellipse([cx + dx - 22, cy - 18, cx + dx + 22, cy + 22], fill=ojo)
            draw.ellipse([cx + dx - 10, cy - 12, cx + dx + 4, cy + 2], fill=(255, 255, 255))
        draw.arc([cx - 22, cy + 38, cx + 22, cy + 62], 10, 170, fill=(40, 40, 40) if es_manga else (200, 60, 80), width=4)

    draw.rectangle([28, H - 120, W - 28, H - 30], fill=(12, 16, 28), outline=(0, 220, 245), width=3)
    etiqueta = f"LIRIA AI STUDIO • {str(prompt or 'Obra Original')[:44].upper()}"
    draw.text((48, H - 88), etiqueta, fill=(240, 248, 255), font=ImageFont.load_default())

    img = img.filter(ImageFilter.SMOOTH)
    img.save(ruta_final, format="PNG", optimize=True)

def estampar_firma_obra(ruta_imagen=None, autor="jeanlonmusic-ai • Liria Studio"):
    target = ruta_imagen or obtener_ultima_obra_generada()
    if not target or not os.path.exists(target):
        return False, "No encontré una obra reciente para firmar."
    try:
        with Image.open(target) as im:
            img = im.convert("RGB")
        W, H = img.size
        draw = ImageDraw.Draw(img)
        texto = f"© {autor}"
        draw.rectangle([W - 260, H - 34, W - 12, H - 10], fill=(10, 14, 24), outline=(0, 240, 255), width=1)
        draw.text((W - 250, H - 28), texto[:36], fill=(0, 240, 255), font=ImageFont.load_default())
        img.save(target, format="PNG", optimize=True)
        _notificar_galeria_android(target)
        return True, f"Firma oficial '{autor}' estampada en {os.path.basename(target)}."
    except Exception as e:
        registrar_error_silencioso("estampar_firma_obra", e)
        return False, f"Error al firmar imagen: {e}"

def generar_imagen_liria(prompt, estilo="anime", formato="vertical"):
    carpeta = _obtener_carpeta_salida()
    est_limpio = "".join(c for c in str(estilo or "anime").lower() if c.isalnum()) or "anime"
    W, H = _dimensiones_formato(formato)
    nombre = f"Liria_{est_limpio}_{int(time.time())}.png"
    ruta = os.path.join(carpeta, nombre)

    if _descargar_ia_real(prompt, ruta, est_limpio, W, H):
        motor = "IA Generativa Online (Alta Definición)"
    else:
        _dibujar_arte_offline(prompt, ruta, est_limpio, W, H)
        motor = "Motor Gráfico Autónomo Local (Sin Internet)"

    _notificar_galeria_android(ruta)
    _registrar_obra_generada(ruta, prompt, est_limpio, motor)
    return ruta, motor
