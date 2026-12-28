import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONDO = (8, 13, 24, 255)
PANEL = (13, 23, 42, 255)
CIAN = (0, 240, 255, 255)
CIAN_GLOW = (0, 240, 255, 160)
CIAN_LINEA = (0, 180, 225, 130)
ESMERALDA = (16, 185, 129, 255)
VIOLETA = (139, 92, 246, 255)
DORADO = (245, 158, 11, 255)
BLANCO = (245, 250, 255, 255)

def _dibujar_reticula_sutil(draw, ancho, alto, paso=80):
    color_grid = (22, 38, 68, 75)
    for x in range(0, ancho, paso):
        draw.line([(x, 0), (x, alto)], fill=color_grid, width=2)
    for y in range(0, alto, paso):
        draw.line([(0, y), (ancho, y)], fill=color_grid, width=2)

def _dibujar_nucleo_neon(base_img, cx, cy, radio, dibujar_fondo_circulo=True):
    # Capa de resplandor neón difuminado
    capa_glow = Image.new("RGBA", base_img.size, (0, 0, 0, 0))
    dg = ImageDraw.Draw(capa_glow, "RGBA")
    dg.ellipse((cx - radio, cy - radio, cx + radio, cy + radio), outline=CIAN_GLOW, width=24)
    r_es = int(radio * 0.66)
    dg.ellipse((cx - r_es, cy - r_es, cx + r_es, cy + r_es), outline=(16, 185, 129, 130), width=12)
    capa_glow = capa_glow.filter(ImageFilter.GaussianBlur(radius=18))
    base_img.alpha_composite(capa_glow)

    draw = ImageDraw.Draw(base_img, "RGBA")
    if dibujar_fondo_circulo:
        draw.ellipse((cx - radio, cy - radio, cx + radio, cy + radio), fill=PANEL, outline=CIAN, width=14)
    else:
        draw.ellipse((cx - radio, cy - radio, cx + radio, cy + radio), outline=CIAN, width=14)

    r_mid = int(radio * 0.80)
    draw.ellipse((cx - r_mid, cy - r_mid, cx + r_mid, cy + r_mid), outline=VIOLETA, width=5)
    draw.ellipse((cx - r_es, cy - r_es, cx + r_es, cy + r_es), outline=ESMERALDA, width=6)

    # 8 nodos sinápticos orbitales
    puntos = []
    for ang_deg in range(0, 360, 45):
        rad = math.radians(ang_deg)
        px = cx + int(r_mid * math.cos(rad))
        py = cy + int(r_mid * math.sin(rad))
        puntos.append((px, py))

    total = len(puntos)
    for i in range(total):
        draw.line([puntos[i], puntos[(i + 3) % total]], fill=CIAN_LINEA, width=3)

    colores_nodos = (CIAN, ESMERALDA, VIOLETA, DORADO)
    for idx, (px, py) in enumerate(puntos):
        c_n = colores_nodos[idx % len(colores_nodos)]
        draw.ellipse((px - 14, py - 14, px + 14, py + 14), fill=c_n, outline=BLANCO, width=3)

    return draw

def _escribir_centrado(draw, cx, cy, texto, color=BLANCO, tamano=48):
    try:
        fuente = ImageFont.load_default(size=tamano)
    except Exception:
        fuente = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), texto, font=fuente)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    draw.text((cx - w // 2, cy - h // 2), texto, fill=color, font=fuente)

def crear_identidad():
    # 1. icon.png en HD (1024x1024 -> 512x512)
    icono_hd = Image.new("RGBA", (1024, 1024), FONDO)
    draw_i = ImageDraw.Draw(icono_hd, "RGBA")
    _dibujar_reticula_sutil(draw_i, 1024, 1024, paso=96)
    draw_i = _dibujar_nucleo_neon(icono_hd, 512, 512, 385, dibujar_fondo_circulo=True)
    _escribir_centrado(draw_i, 512, 474, "LIRIA", color=BLANCO, tamano=98)
    _escribir_centrado(draw_i, 512, 574, "AI 1000x", color=CIAN, tamano=46)
    icono_hd.resize((512, 512), Image.Resampling.LANCZOS).save("icon.png")

    # 2. Capas adaptativas Android 14 (icon_bg.png y icon_fg.png)
    bg_hd = Image.new("RGBA", (1024, 1024), FONDO)
    _dibujar_reticula_sutil(ImageDraw.Draw(bg_hd, "RGBA"), 1024, 1024, paso=96)
    bg_hd.resize((512, 512), Image.Resampling.LANCZOS).save("icon_bg.png")

    fg_hd = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    draw_fg = _dibujar_nucleo_neon(fg_hd, 512, 512, 310, dibujar_fondo_circulo=True)
    _escribir_centrado(draw_fg, 512, 480, "LIRIA", color=BLANCO, tamano=82)
    _escribir_centrado(draw_fg, 512, 560, "PRO", color=ESMERALDA, tamano=42)
    fg_hd.resize((512, 512), Image.Resampling.LANCZOS).save("icon_fg.png")

    # 3. presplash.png en HD (1080x1920 -> 720x1280)
    splash_hd = Image.new("RGBA", (1080, 1920), FONDO)
    _dibujar_reticula_sutil(ImageDraw.Draw(splash_hd, "RGBA"), 1080, 1920, paso=90)
    draw_s = _dibujar_nucleo_neon(splash_hd, 540, 780, 275, dibujar_fondo_circulo=True)
    _escribir_centrado(draw_s, 540, 752, "LIRIA", color=BLANCO, tamano=78)
    _escribir_centrado(draw_s, 540, 832, "PRO", color=ESMERALDA, tamano=44)
    _escribir_centrado(draw_s, 540, 1185, "LIRIA AI 1000x PRO", color=CIAN, tamano=50)
    _escribir_centrado(draw_s, 540, 1265, "NUCLEO AUTONOMO ACTIVO", color=BLANCO, tamano=26)
    splash_hd.resize((720, 1280), Image.Resampling.LANCZOS).save("presplash.png")
    print("Identidad visual neón HD y capas adaptativas generadas con éxito.")

if __name__ == "__main__":
    crear_identidad()
