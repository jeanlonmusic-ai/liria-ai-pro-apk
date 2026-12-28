import os, re, glob
from android_nativo import linterna_android, abrir_app_android
from generador_manga import crear_pagina_manga, crear_portada_manga
from generador_musica import componer_melodia, reproducir_wav
from firma_autor import estampar_firma_imagen, configurar_firma

ULTIMA_IMAGEN_CREADA = None

def ejecutar_accion(texto, historial_chat=""):
    global ULTIMA_IMAGEN_CREADA
    t = texto.lower().strip()
    if t in ["limpiar", "borrar pantalla", "limpiar chat"]: return "__LIMPIAR__"
    if t in ["ayuda", "comandos", "que puedes hacer"]:
        return "COMANDOS LIRIA AI PRO:\n• Negocio: 'panel negocio', 'corte de caja', 'registra venta 15$ camisa', 'ver inventario', 'ver fiados', 'crea flyer oferta Zapato 25$'.\n• Arte: 'crea un manga de [tema]', 'crea una portada de [título]', 'compón una melodía cyberpunk'.\n• Seguridad: 'limpiar virus', 'escudo cliente'."
    if "enciende" in t and ("linterna" in t or "flash" in t): return linterna_android(True)
    if "apaga" in t and ("linterna" in t or "flash" in t): return linterna_android(False)
    if any(p in t for p in ["abre ", "abrir ", "inicia "]):
        res = abrir_app_android(t)
        if res: return res
    if "portada" in t and any(w in t for w in ["crea", "haz", "genera", "manga"]):
        tit = re.sub(r".*portada\s*(?:de|sobre)?\s*", "", texto, flags=re.IGNORECASE).strip() or "Liria: Ascensión"
        ruta = crear_portada_manga(tit)
        ULTIMA_IMAGEN_CREADA = ruta
        return f"IMG_MANGA::{ruta}::Portada '{tit}' creada y firmada."
    if any(w in t for w in ["crea", "haz", "genera", "dibuja"]) and any(w in t for w in ["manga", "comic", "cómic", "pagina"]):
        tema = re.sub(r".*(?:manga|comic|cómic|pagina)\s*(?:de|sobre)?\s*", "", texto, flags=re.IGNORECASE).strip() or "Batalla Cibernética"
        ruta = crear_pagina_manga(tema)
        ULTIMA_IMAGEN_CREADA = ruta
        return f"IMG_MANGA::{ruta}::Página de manga '{tema}' creada."
    if any(w in t for w in ["compón", "compon", "crea", "haz"]) and any(w in t for w in ["melodía", "melodia", "música", "musica", "beat"]):
        estilo = "cyberpunk" if "cyber" in t else "relajante"
        ruta = componer_melodia(estilo)
        reproducir_wav(ruta)
        return f"Melodía ({estilo}) compuesta y reproducida: {os.path.basename(ruta)}."
    if "pon mi firma" in t or "firma la imagen" in t:
        if ULTIMA_IMAGEN_CREADA and os.path.exists(ULTIMA_IMAGEN_CREADA):
            estampar_firma_imagen(ULTIMA_IMAGEN_CREADA)
            return f"IMG_MANGA::{ULTIMA_IMAGEN_CREADA}::Firma de autor estampada."
        return "Crea primero una portada o página de manga."
    return None
