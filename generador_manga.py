import os, datetime
from PIL import Image, ImageDraw, ImageFont
from firma_autor import estampar_firma_imagen

CARPETA_SALIDA = "salidas_liria/Mangas_Liria"
os.makedirs(CARPETA_SALIDA, exist_ok=True)

def crear_pagina_manga(tema="Batalla Cibernética", estilo="Shonen"):
    W, H = 900, 1280
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([24, 24, W - 24, H - 70], outline=(15, 23, 42), width=6)
    d.rectangle([45, 45, W - 45, 430], fill=(241, 245, 249), outline=(15, 23, 42), width=4)
    d.rectangle([45, 455, 435, 840], fill=(15, 23, 42), outline=(15, 23, 42), width=4)
    d.rectangle([455, 455, W - 45, 840], fill=(226, 232, 240), outline=(15, 23, 42), width=4)
    d.rectangle([45, 865, W - 45, H - 90], fill=(248, 250, 252), outline=(15, 23, 42), width=4)
    try: f_tit = ImageFont.truetype("/system/fonts/Roboto-Bold.ttf", 34)
    except Exception: f_tit = ImageFont.load_default()
    d.text((70, 75), f"MANGA: {tema.upper()[:28]}", fill=(15, 23, 42), font=f_tit)
    d.text((70, 500), "¡EL PODER DEL NÚCLEO SE ACTIVA!", fill=(0, 240, 255), font=f_tit)
    d.text((70, 910), f"Capítulo 1 • Estilo {estilo} • Liria Art Engine", fill=(30, 41, 59), font=f_tit)
    ruta = os.path.join(CARPETA_SALIDA, f"Manga_{datetime.datetime.now().strftime('%H%M%S')}.png")
    img.save(ruta, "PNG")
    estampar_firma_imagen(ruta)
    return ruta

def crear_portada_manga(titulo="Liria: Ascensión"):
    W, H = 900, 1280
    img = Image.new("RGB", (W, H), (12, 18, 34))
    d = ImageDraw.Draw(img)
    d.rectangle([30, 30, W - 30, H - 70], outline=(0, 240, 255), width=8)
    try: f_big = ImageFont.truetype("/system/fonts/Roboto-Bold.ttf", 54)
    except Exception: f_big = ImageFont.load_default()
    d.text((70, 120), "VOLUMEN 01", fill=(245, 158, 11), font=f_big)
    d.text((70, 210), titulo.upper()[:22], fill=(255, 255, 255), font=f_big)
    ruta = os.path.join(CARPETA_SALIDA, f"Portada_{datetime.datetime.now().strftime('%H%M%S')}.png")
    img.save(ruta, "PNG")
    estampar_firma_imagen(ruta)
    return ruta
