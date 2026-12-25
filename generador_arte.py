import os, math, time, urllib.parse, urllib.request
from PIL import Image, ImageDraw, ImageFilter

CARPETA_SALIDA = "salidas_liria/Arte_Manga_Liria"
os.makedirs(CARPETA_SALIDA, exist_ok=True)

def _descargar_ia_real(prompt, ruta_final, estilo):
    try:
        prefijo = "anime manga masterpiece, crisp lineart, cel shading, studio quality, " if "anime" in estilo or "manga" in estilo else "ultra realistic 8k photography, cinematic lighting, "
        full_prompt = urllib.parse.quote(prefijo + prompt[:260])
        seed = int(time.time()) % 99999
        url = f"https://pollinations.ai{full_prompt}?width=768&height=1024&seed={seed}&model=flux&nologo=true"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 LiriaAI/2.0"})
        with urllib.request.urlopen(req, timeout=18) as resp:
            datos = resp.read()
            if len(datos) > 8000:
                with open(ruta_final, "wb") as f:
                    f.write(datos)
                return True
    except Exception:
        pass
    return False

def _dibujar_arte_offline(prompt, ruta_final, estilo):
    W, H = 768, 1024
    img = Image.new("RGB", (W, H), (18, 22, 38))
    draw = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        r = int(20 * (1 - t) + (180 if "anime" in estilo else 45) * t)
        g = int(25 * (1 - t) + (80 if "anime" in estilo else 110) * t)
        b = int(55 * (1 - t) + (160 if "anime" in estilo else 190) * t)
        draw.line([(0, y), (W, y)], fill=(r, g, b))
    cx, cy = W // 2, int(H * 0.44)
    draw.ellipse([cx - 210, cy - 210, cx + 210, cy + 210], fill=(255, 220, 140))
    if "anime" in estilo or "manga" in estilo:
        draw.ellipse([cx - 110, cy - 120, cx + 110, cy + 120], fill=(255, 232, 214), outline=(30, 25, 45), width=4)
        draw.polygon([(cx - 125, cy - 20), (cx - 70, cy - 165), (cx, cy - 140), (cx + 75, cy - 160), (cx + 125, cy - 15), (cx + 90, cy + 80), (cx - 90, cy + 80)], fill=(35, 25, 65))
        for dx in (-45, 45):
            draw.ellipse([cx + dx - 22, cy - 18, cx + dx + 22, cy + 22], fill=(20, 140, 240))
            draw.ellipse([cx + dx - 10, cy - 12, cx + dx + 4, cy + 2], fill=(255, 255, 255))
        draw.arc([cx - 22, cy + 38, cx + 22, cy + 62], 10, 170, fill=(200, 60, 80), width=4)
    img = img.filter(ImageFilter.SMOOTH)
    img.save(ruta_final, quality=95)

def generar_imagen_liria(prompt, estilo="anime"):
    nombre = f"Liria_{estilo}_{int(time.time())}.png"
    ruta = os.path.join(CARPETA_SALIDA, nombre)
    if _descargar_ia_real(prompt, ruta, estilo):
        return ruta, "IA Generativa Online (Alta Definición)"
    _dibujar_arte_offline(prompt, ruta, estilo)
    return ruta, "Motor Gráfico Autónomo Local (Sin Internet)"
