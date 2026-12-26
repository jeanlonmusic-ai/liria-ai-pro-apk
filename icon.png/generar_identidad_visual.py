import os
import math
from PIL import Image, ImageDraw, ImageFilter

def crear_degradado_radial(tamano, color_centro, color_borde):
    ancho, alto = tamano
    img = Image.new("RGBA", tamano, color_borde)
    cx, cy = ancho // 2, alto // 2
    max_dist = math.hypot(cx, cy)
    
    draw = ImageDraw.Draw(img)
    for r in range(int(max_dist), 0, -4):
        factor = 1.0 - (r / max_dist)
        color = tuple(
            int(color_borde[i] + (color_centro[i] - color_borde[i]) * factor)
            for i in range(4)
        )
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
    return img

def dibujar_nucleo_liria(draw, cx, cy, escala=1.0):
    # Colores neon Liria (Cian, Violeta, Dorado)
    cian = (0, 245, 255, 255)
    violeta = (185, 70, 255, 255)
    dorado = (255, 200, 60, 255)

    # Anillos orbitales neuronales
    radios = [int(180 * escala), int(145 * escala), int(110 * escala)]
    for idx, r in enumerate(radios):
        color = cian if idx % 2 == 0 else violeta
        grosor = max(2, int(4 * escala))
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=grosor)

    # Nodos de red neuronal alrededor del nucleo
    for angulo in range(0, 360, 45):
        rad = math.radians(angulo)
        nx = cx + int(180 * escala * math.cos(rad))
        ny = cy + int(180 * escala * math.sin(rad))
        nr = max(4, int(8 * escala))
        color_nodo = dorado if angulo % 90 == 0 else cian
        draw.ellipse([nx - nr, ny - nr, nx + nr, ny + nr], fill=color_nodo)

    # Letra "L" futurista central con doble trazo
    grosor_l = max(8, int(22 * escala))
    x_izq = cx - int(45 * escala)
    y_sup = cy - int(65 * escala)
    y_inf = cy + int(65 * escala)
    x_der = cx + int(55 * escala)

    # Trazo exterior violeta
    draw.line([(x_izq, y_sup), (x_izq, y_inf), (x_der, y_inf)], fill=violeta, width=grosor_l + 6, joint="curve")
    # Trazo interior cian brillante
    draw.line([(x_izq, y_sup), (x_izq, y_inf), (x_der, y_inf)], fill=cian, width=grosor_l, joint="curve")

    # Destello estelar en la esquina de la L
    sx, sy = x_der, y_sup + int(20 * escala)
    tam_estrella = int(24 * escala)
    draw.line([(sx - tam_estrella, sy), (sx + tam_estrella, sy)], fill=dorado, width=max(2, int(4 * escala)))
    draw.line([(sx, sy - tam_estrella), (sx, sy + tam_estrella)], fill=dorado, width=max(2, int(4 * escala)))

def generar_assets():
    fondo_oscuro = (10, 12, 24, 255)
    centro_luz = (28, 22, 58, 255)

    # 1. Generar icon.png (512x512)
    icono = crear_degradado_radial((512, 512), centro_luz, fondo_oscuro)
    capa_brillo = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    draw_brillo = ImageDraw.Draw(capa_brillo)
    dibujar_nucleo_liria(draw_brillo, 256, 256, escala=1.15)
    
    # Aplicar resplandor neon
    resplandor = capa_brillo.filter(ImageFilter.GaussianBlur(radius=8))
    icono = Image.alpha_composite(icono, resplandor)
    icono = Image.alpha_composite(icono, capa_brillo)
    icono.save("icon.png", "PNG")
    print("[OK] icon.png (512x512) generado correctamente.")

    # 2. Generar presplash.png (1024x1024)
    splash = crear_degradado_radial((1024, 1024), centro_luz, fondo_oscuro)
    capa_splash = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    draw_splash = ImageDraw.Draw(capa_splash)
    dibujar_nucleo_liria(draw_splash, 512, 512, escala=1.8)
    
    resplandor_splash = capa_splash.filter(ImageFilter.GaussianBlur(radius=14))
    splash = Image.alpha_composite(splash, resplandor_splash)
    splash = Image.alpha_composite(splash, capa_splash)
    splash.save("presplash.png", "PNG")
    print("[OK] presplash.png (1024x1024) generado correctamente.")

if __name__ == "__main__":
    generar_assets()
