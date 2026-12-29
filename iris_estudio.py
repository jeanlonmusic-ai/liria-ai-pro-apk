import os
import re
import glob
import random
import numpy as np
from PIL import Image, ImageOps, ImageStat
from rutas_sistema import registrar_error_silencioso

def _buscar_ultima_imagen_dispositivo():
    rutas_posibles = [
        "/sdcard/DCIM/Camera/*.jpg",
        "/sdcard/DCIM/Camera/*.jpeg",
        "/sdcard/DCIM/Camera/*.png",
        "/sdcard/Pictures/Screenshots/*.png",
        "/sdcard/Pictures/Screenshots/*.jpg",
        "/sdcard/Download/*.jpg",
        "/sdcard/Download/*.png",
        "/sdcard/Download/Liria_AI/*.png",
        "/sdcard/Download/Liria_AI/*.jpg",
    ]
    candidatas = []
    for patron in rutas_posibles:
        try:
            candidatas.extend(glob.glob(patron))
        except Exception:
            pass
    if not candidatas:
        return None
    candidatas.sort(key=lambda p: os.path.getmtime(p), reverse=True)
    return candidatas[0]

def analizar_imagen_con_iris(ruta_img=None):
    ruta = ruta_img if (ruta_img and os.path.exists(ruta_img)) else _buscar_ultima_imagen_dispositivo()
    if not ruta:
        return (
            "Iris: No encontré imágenes recientes en tu cámara, capturas o Descargas. "
            "Toma una foto o guarda una imagen y dime 'Iris analiza la última foto'."
        )

    try:
        with Image.open(ruta) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            ancho, alto = im.size
            peq = im.resize((128, 128))
            stat = ImageStat.Stat(peq)
            r_med, g_med, b_med = [round(v, 1) for v in stat.mean]
            arr = np.asarray(peq, dtype=np.float32)

        brillo = float(np.mean(arr))
        contraste = float(np.std(arr))
        orientacion = "Horizontal (Panorámica)" if ancho > alto else ("Vertical (Retrato / Manga)" if alto > ancho else "Cuadrada")

        if r_med > g_med + 22 and r_med > b_med + 22:
            tono = "Cálido / Rojizo-Dorado (ideal para escenas de acción, atardecer o energía)"
        elif b_med > r_med + 20 and b_med > g_med + 10:
            tono = "Frío / Azul-Cyberpunk (atmósfera nocturna, tecnológica o melancólica)"
        elif g_med > r_med + 18 and g_med > b_med + 18:
            tono = "Natural / Verde-Esmeralda (entorno orgánico o fresco)"
        elif contraste > 75 and brillo < 110:
            tono = "Alto contraste / Estilo Manga Blanco y Negro dramático"
        else:
            tono = "Equilibrado / Luz natural neutra"

        luz = "Nocturna / Oscura" if brillo < 65 else ("Muy brillante / Alta exposición" if brillo > 195 else "Iluminación equilibrada")
        nombre_arch = os.path.basename(ruta)

        return (
            f"ESCANEO VISUAL DE IRIS COMPLETADO:\n"
            f"• Archivo analizado: {nombre_arch} ({ancho}x{alto} px — {orientacion})\n"
            f"• Atmósfera y Color: {tono}\n"
            f"• Luminosidad: {luz} (Nivel {brillo:.0f}/255 | Contraste {contraste:.0f})\n"
            f"• Sugerencia de Iris: {'Lista para entintado o portada anime.' if contraste > 55 else 'Recomiendo subir contraste para darle fuerza visual.'}"
        )
    except Exception as e:
        registrar_error_silencioso("analizar_imagen_con_iris", e)
        return f"Iris tuvo un problema leyendo la imagen: {e}"


def generar_concepto_manga_anime(tema=""):
    t = str(tema or "").strip() or "guerrero cibernético en Ciudad Guayana futurista"
    estilos = [
        "Seinen Cyberpunk de alto contraste con tramas de tinta fina y luces neón cian",
        "Shonen épico dinámico con líneas de velocidad, perspectiva dramática y aura eléctrica",
        "Anime cinematográfico nocturno con reflejos de lluvia y encuadre panorámico",
    ]
    planos = [
        "Plano contrapicado con mirada decidida hacia el horizonte",
        "Primer plano dividido mostrando el ojo cibernético iluminado",
        "Escena doble página con silueta sobre rascacielos tecnológicos",
    ]
    estilo_sel = random.choice(estilos)
    plano_sel = random.choice(planos)

    return (
        f"ESTUDIO CREATIVO IRIS & LIRIA (MANGA / ANIME):\n"
        f"• Concepto: {t.capitalize()}\n"
        f"• Dirección de Arte: {estilo_sel}\n"
        f"• Encuadre Sugerido: {plano_sel}\n"
        f"• Guion Rápido Viñeta 1-3:\n"
        f"  1. [Silencio] El viento mueve la capa mientras las luces del núcleo parpadean.\n"
        f"  2. [Impacto] Destello en los ojos de Iris: «Sistema sincronizado al 100%».\n"
        f"  3. [Clímax] Despliegue total de energía sobre el escenario.\n"
        f"• Tip: Dime 'abre ibis paint' para pasar directo al lienzo."
    )

def _abrir_ibis_paint_o_galeria(destino="ibis"):
    try:
        from android_nativo import abrir_app_android
        if destino == "galeria":
            return abrir_app_android("galeria") or "Abre tu galería desde el menú de Android."
        return abrir_app_android("ibis paint") or "No encontré ibis Paint X instalado; puedes abrir tu app de dibujo favorita."
    except Exception as e:
        return f"No pude abrir la app de estudio: {e}"


def procesar_iris_estudio(texto, perfil=None):
    t = str(texto or "").strip()
    low = t.lower()

    if any(p in low for p in ("analiza la foto", "analiza la imagen", "analiza la ultima foto", "analiza la última foto", "iris analiza", "escaneo visual", "que ves iris", "qué ves iris")):
        return analizar_imagen_con_iris()

    if any(p in low for p in ("activar iris", "llama a iris", "hola iris", "estado iris")):
        return (
            "Iris en línea y sincronizada con Liria: mis sensores ópticos están listos. "
            "Puedo analizar tu última foto o captura, diseñar escenas Manga/Anime o abrir ibis Paint X."
        )

    m_manga = re.search(
        r"(?:crea|diseña|disena|genera|idea)\s+(?:un\s+|una\s+)?(?:manga|anime|escena\s+anime|personaje\s+manga|guion\s+de\s+anime)\s*(?:de|sobre)?\s*(.*)$",
        t,
        flags=re.IGNORECASE,
    )
    if m_manga:
        return generar_concepto_manga_anime(m_manga.group(1))

    if any(p in low for p in ("estudio manga", "estudio anime", "modo dibujo")):
        return _abrir_ibis_paint_o_galeria("ibis")

    return None


