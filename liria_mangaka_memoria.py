import os, re, json, time, datetime, urllib.parse, requests
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
from firma_autor import estampar_firma_imagen

ARCHIVO_BIBLIA = "biblia_manga_liria.json"
API_KEY = os.environ.get("GEMINI_API_KEY", "")

def _dir_mangas():
    base = "/sdcard/Download/Liria_AI/Mangas_Liria" if os.path.exists("/sdcard/Download") else "salidas_liria/Mangas_Liria"
    os.makedirs(base, exist_ok=True)
    return base

CARPETA_DESCARGAS = _dir_mangas()

def _fuente(tam):
    for r in ["/system/fonts/Roboto-Bold.ttf", "/system/fonts/Roboto-Regular.ttf"]:
        if os.path.exists(r):
            try:
                return ImageFont.truetype(r, tam)
            except Exception:
                pass
    return ImageFont.load_default()

def cargar_biblia():
    if os.path.exists(ARCHIVO_BIBLIA):
        try:
            d = json.load(open(ARCHIVO_BIBLIA, "r", encoding="utf-8"))
            if "personajes" in d and "Kuro" in d["personajes"] and "capitulos" in d:
                return d
        except Exception:
            pass
    return {
        "titulo_obra": "El Duelo Eterno",
        "mundo": "Ciudad neón futurista bajo lluvia constante, tejados cibernéticos y callejones oscuros",
        "personajes": {
            "Kuro": {
                "rol": "Gato samurái protagonista",
                "apariencia_en": "black anime cat samurai warrior with glowing golden eyes, torn crimson scarf, silver katana",
                "personalidad": "Serio, honorable, implacable"
            },
            "Zed": {
                "rol": "Ratón ninja rival",
                "apariencia_en": "clever white ninja mouse warrior with glowing blue cyber goggles, dark hooded cloak, twin energy daggers",
                "personalidad": "Astuto, sarcástico, veloz"
            }
        },
        "reglas_mejora": [
            "Mantener siempre la misma vestimenta y rasgos de Kuro y Zed",
            "Incluir planos de acción dinámicos y efectos de luz en cada choque"
        ],
        "capitulos": {}
    }

def guardar_biblia(biblia):
    with open(ARCHIVO_BIBLIA, "w", encoding="utf-8") as f:
        json.dump(biblia, f, indent=2, ensure_ascii=False)
def consultar_gemini_guion(prompt_usuario):
    if not API_KEY:
        return None
    url = f"https://googleapis.com{API_KEY}"
    payload = {
        "contents": [{"parts": [{"text": prompt_usuario}]}],
        "generationConfig": {"responseMimeType": "application/json"}
    }
    try:
        r = requests.post(url, json=payload, timeout=45)
        if r.status_code == 200:
            texto = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(texto)
    except Exception:
        pass
    return None

def _ilustrar_vineta(prompt_en, w, h, semilla):
    url = f"https://pollinations.ai{urllib.parse.quote(prompt_en + ', manga monochrome ink art, screentone, dynamic action')}?width={w}&height={h}&seed={semilla}&model=flux&nologo=true"
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0 (Linux; Android 14)"}, timeout=25)
        if r.status_code == 200 and "image" in r.headers.get("Content-Type", "") and len(r.content) > 4000:
            return Image.open(BytesIO(r.content)).convert("L").convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
    except Exception:
        pass
    panel = Image.new("RGB", (w, h), (236, 240, 245))
    dp = ImageDraw.Draw(panel)
    for i in range(0, w, 24):
        dp.line([(i, 0), (w - i, h)], fill=(203, 213, 225), width=2)
    return panel

def dibujar_pagina_manga_memoria(titulo_cap, vinetas, ruta_destino):
    W, H = 900, 1280
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([20, 20, W - 20, H - 68], outline=(15, 23, 42), width=6)
    d.text((36, 28), titulo_cap.upper()[:42], fill=(15, 23, 42), font=_fuente(24))

    cajas = [
        (36, 66, 442, 620),
        (458, 66, W - 36, 620),
        (36, 636, 442, H - 84),
        (458, 636, W - 36, H - 84)
    ]
    f_dia = _fuente(19)
    f_sfx = _fuente(26)

    for idx, caja in enumerate(cajas):
        v = vinetas[idx] if idx < len(vinetas) else {"visual": "anime battle", "dialogo": "...", "sfx": "¡ZAS!"}
        x1, y1, x2, y2 = caja
        vw, vh = x2 - x1, y2 - y1
        arte = _ilustrar_vineta(v.get("visual", ""), vw, vh, int(time.time()) + idx * 13)
        img.paste(arte, (x1, y1))
        d.rectangle([x1, y1, x2, y2], outline=(15, 23, 42), width=4)
        d.text((x1 + 14, y1 + 12), v.get("sfx", ""), fill=(220, 38, 38), font=f_sfx)
        d.rectangle([x1 + 8, y2 - 82, x2 - 8, y2 - 8], fill=(255, 255, 255), outline=(15, 23, 42), width=2)
        d.text((x1 + 16, y2 - 72), v.get("dialogo", "")[:44], fill=(15, 23, 42), font=f_dia)

    img.save(ruta_destino, "PNG")
    estampar_firma_imagen(ruta_destino)
    return ruta_destino
def crear_o_mejorar_capitulo(num_capitulo=1, num_paginas=1, instruccion_mejora=None):
    biblia = cargar_biblia()
    cap_key = str(num_capitulo)
    capitulo_previo = biblia["capitulos"].get(cap_key)

    if instruccion_mejora:
        biblia["reglas_mejora"].append(instruccion_mejora)
        guardar_biblia(biblia)

    resumen_personajes = "\n".join(
        [f"- {nombre} ({datos['rol']}): {datos['apariencia_en']} | Personalidad: {datos['personalidad']}"
         for nombre, datos in biblia["personajes"].items()]
    )
    historia_previa = "\n".join(
        [f"Capítulo {k}: {v.get('resumen', '')}" for k, v in biblia["capitulos"].items() if k != cap_key]
    ) or "Es el inicio de la historia."

    modo = "REHACER Y MEJORAR CAPÍTULO EXISTENTE" if capitulo_previo else "CREAR CAPÍTULO NUEVO"
    contexto_previo = json.dumps(capitulo_previo, ensure_ascii=False) if capitulo_previo else "Ninguno"

    prompt = f"""
Eres Liria, autora de manga. TAREA: {modo} (Capítulo {num_capitulo} de '{biblia['titulo_obra']}').
MUNDO: {biblia['mundo']}
PERSONAJES:
{resumen_personajes}
HISTORIA PREVIA:
{historia_previa}
CAPÍTULO ANTERIOR:
{contexto_previo}
MEJORA SOLICITADA:
{instruccion_mejora or "Haz una historia emocionante y coherente."}
Devuelve SOLO JSON: {{"resumen": "...", "paginas": [[{{"visual": "...", "dialogo": "...", "sfx": "..."}}]]}} con {num_paginas} página(s) y 4 viñetas por página.
"""
    resultado = consultar_gemini_guion(prompt)

    if not resultado or "paginas" not in resultado:
        kuro = biblia["personajes"]["Kuro"]["apariencia_en"]
        zed = biblia["personajes"]["Zed"]["apariencia_en"]
        resultado = {
            "resumen": "Kuro y Zed se enfrentan en los tejados de neón; Zed revela un mapa secreto.",
            "paginas": [
                [
                    {"visual": f"{kuro} standing on rainy neon rooftop, looking at horizon", "dialogo": "Sé que tienes el pergamino cibernético, Zed.", "sfx": "¡LLUVIA!"},
                    {"visual": f"{zed} holding glowing blue data scroll on tower edge, smirking", "dialogo": "Si lo quieres, Kuro, tendrás que alcanzarme.", "sfx": "¡JEJE!"},
                    {"visual": f"{kuro} drawing silver katana with golden lightning sparks", "dialogo": "¡Esta vez no escaparás!", "sfx": "¡SHING!"},
                    {"visual": f"{zed} leaping backwards while throwing energy daggers", "dialogo": "¡Veamos qué tan rápido eres!", "sfx": "¡ZAS!"}
                ]
            ]
        }

    biblia["capitulos"][cap_key] = {
        "version": (capitulo_previo.get("version", 0) + 1) if capitulo_previo else 1,
        "resumen": resultado["resumen"],
        "paginas": resultado["paginas"]
    }
    guardar_biblia(biblia)

    slug = re.sub(r"[^a-z0-9]+", "_", biblia["titulo_obra"].lower()).strip("_")[:30]
    dir_cap = os.path.join(CARPETA_DESCARGAS, slug, f"capitulo_{num_capitulo}")
    os.makedirs(dir_cap, exist_ok=True)

    rutas_creadas = []
    lineas_guion = [f"CAPÍTULO {num_capitulo}: {biblia['titulo_obra']}"]
    for idx, pag in enumerate(resultado["paginas"], start=1):
        destino = os.path.join(dir_cap, f"pagina_{idx}.png")
        dibujar_pagina_manga_memoria(f"{biblia['titulo_obra']} • Cap.{num_capitulo} Pág.{idx}", pag, destino)
        rutas_creadas.append(destino)
        for v_i, v in enumerate(pag, start=1):
            lineas_guion.append(f"Viñeta {v_i}: {v.get('dialogo', '')} ({v.get('sfx', '')})")

    with open(os.path.join(dir_cap, f"guion_capitulo_{num_capitulo}.txt"), "w", encoding="utf-8") as gf:
        gf.write("\n".join(lineas_guion))

    return rutas_creadas[0] if rutas_creadas else None, dir_cap

def procesar_mangaka_memoria(texto):
    low = texto.strip().lower()
    if any(p in low for p in ["capitulo manga", "capítulo manga", "crea capitulo", "crea capítulo", "continua el manga", "continúa el manga", "mejora el capitulo", "mejora el capítulo"]):
        m_num = re.search(r"(?:capitulo|capítulo)\s+(\d+)", low)
        num = int(m_num.group(1)) if m_num else (len(cargar_biblia().get("capitulos", {})) + 1)
        mejora = texto if "mejora" in low else None
        ruta_pag, dir_cap = crear_o_mejorar_capitulo(num_capitulo=num, num_paginas=1, instruccion_mejora=mejora)
        if ruta_pag and os.path.exists(ruta_pag):
            return f"IMG_MANGA::{ruta_pag}::Capítulo {num} creado con memoria de personajes y guion guardado en {dir_cap}."
    return None
