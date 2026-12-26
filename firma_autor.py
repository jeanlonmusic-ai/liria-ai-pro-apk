import os, json
from PIL import Image, ImageDraw, ImageFont

ARCHIVO_PERFIL_FIRMA = "perfil_firma.json"

def configurar_firma(autor, marca):
    json.dump({"autor": autor.strip(), "marca": marca.strip()}, open(ARCHIVO_PERFIL_FIRMA, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

def obtener_datos_firma():
    if os.path.exists(ARCHIVO_PERFIL_FIRMA):
        try:
            d = json.load(open(ARCHIVO_PERFIL_FIRMA, "r", encoding="utf-8"))
            if d.get("autor") or d.get("marca"): return d
        except Exception: pass
    return {"autor": "Jean Loundry Terán Malavé", "marca": "Liria AI Studio"}

def estampar_firma_imagen(ruta_imagen):
    if not os.path.exists(ruta_imagen): return False
    datos = obtener_datos_firma()
    texto_firma = f"© {datos['autor']}  |  {datos['marca']}"
    img = Image.open(ruta_imagen).convert("RGBA")
    w, h = img.size
    capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(capa)
    draw.rectangle([(0, h - 56), (w, h)], fill=(10, 14, 24, 195))
    try: fuente = ImageFont.truetype("/system/fonts/Roboto-Bold.ttf", 22)
    except Exception: fuente = ImageFont.load_default()
    draw.text((24, h - 40), texto_firma, fill=(248, 250, 252, 245), font=fuente)
    combinada = Image.alpha_composite(img, capa).convert("RGB")
    combinada.save(ruta_imagen, "PNG")
    return True
