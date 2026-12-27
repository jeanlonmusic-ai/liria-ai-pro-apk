import os, re, json, time, math, random, textwrap, urllib.parse, requests, urllib3
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
from firma_autor import estampar_firma_imagen
from rutas_sistema import ruta_datos, registrar_error_silencioso

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

ARCHIVO_BIBLIA = ruta_datos("biblia_manga_liria.json")
API_KEY = os.environ.get("GEMINI_API_KEY", "")

def _dir_mangas():
    base = "/sdcard/Download/Liria_AI/Mangas_Liria" if os.path.exists("/sdcard/Download") else ruta_datos("Mangas_Liria")
    os.makedirs(base, exist_ok=True)
    return base

CARPETA_DESCARGAS = _dir_mangas()

def _fuente(tam):
    for r in ["/system/fonts/Roboto-Bold.ttf", "/system/fonts/Roboto-Regular.ttf", "/system/fonts/DroidSans-Bold.ttf"]:
        if os.path.exists(r):
            try:
                return ImageFont.truetype(r, tam)
            except Exception:
                pass
    return ImageFont.load_default()

def cargar_biblia():
    if os.path.exists(ARCHIVO_BIBLIA):
        try:
            with open(ARCHIVO_BIBLIA, "r", encoding="utf-8") as f:
                d = json.load(f)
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
    try:
        with open(ARCHIVO_BIBLIA, "w", encoding="utf-8") as f:
            json.dump(biblia, f, indent=2, ensure_ascii=False)
    except Exception as e:
        registrar_error_silencioso("guardar_biblia", e)

def consultar_gemini_guion(prompt_usuario):
    if not API_KEY:
        return None
    url = f"https://googleapis.com{API_KEY}"
    payload = {
        "contents": [{"parts": [{"text": prompt_usuario}]}],
        "generationConfig": {"responseMimeType": "application/json"}
    }
    try:
        r = requests.post(url, json=payload, timeout=35, verify=False)
        if r.status_code == 200:
            texto = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(texto)
    except Exception as e:
        registrar_error_silencioso("consultar_gemini_guion", e)
    return None

def _dibujar_respaldo_anime(prompt_en, w, h, semilla):
    rng = random.Random(semilla)
    es_zed = "zed" in prompt_en.lower() or "mouse" in prompt_en.lower()
    es_accion = any(k in prompt_en.lower() for k in ["katana", "dagger", "lightning", "battle", "leaping", "sparks"])

    panel = Image.new("RGB", (w, h), (18, 24, 38) if es_zed else (24, 28, 44))
    dp = ImageDraw.Draw(panel)

    # Cielo nocturno degradado + luna/neón
    for y in range(0, h, 4):
        t = y / max(1, h)
        c = (int(16 + 25 * t), int(22 + 35 * t), int(42 + 55 * t))
        dp.line([(0, y), (w, y)], fill=c, width=4)

    cx, cy = int(w * (0.72 if not es_zed else 0.28)), int(h * 0.24)
    dp.ellipse([cx - 52, cy - 52, cx + 52, cy + 52], fill=(0, 210, 255) if es_zed else (255, 200, 70))
    dp.ellipse([cx - 42, cy - 42, cx + 42, cy + 42], fill=(220, 248, 255))

    # Siluetas de edificios de ciudad neón
    for bx in range(0, w, 58):
        bh = rng.randint(int(h * 0.28), int(h * 0.58))
        dp.rectangle([bx, h - bh, bx + 52, h], fill=(10, 14, 24), outline=(35, 55, 85), width=1)
        for wy in range(h - bh + 12, h - 100, 22):
            if rng.random() > 0.45:
                dp.rectangle([bx + 10, wy, bx + 20, wy + 8], fill=(0, 220, 255) if es_zed else (250, 180, 40))

    # Líneas cinéticas de velocidad manga
    if es_accion:
        ox, oy = w // 2, int(h * 0.46)
        for ang in range(0, 360, 12):
            rad = math.radians(ang)
            x1 = ox + int(math.cos(rad) * 75)
            y1 = oy + int(math.sin(rad) * 75)
            x2 = ox + int(math.cos(rad) * max(w, h))
            y2 = oy + int(math.sin(rad) * max(w, h))
            dp.line([(x1, y1), (x2, y2)], fill=(235, 245, 255), width=2)

    # Personaje centrado (Kuro gato samurái o Zed ratón ninja)
    px, py = w // 2, int(h * 0.50)
    if not es_zed:
        # Capa/bufanda carmesí y cuerpo Kuro
        dp.polygon([(px - 75, py + 140), (px + 75, py + 140), (px + 48, py + 10), (px - 48, py + 10)], fill=(15, 18, 28))
        dp.polygon([(px - 52, py + 18), (px + 55, py + 18), (px + 95, py + 62), (px - 80, py + 45)], fill=(210, 30, 50))
        # Cabeza y orejas de gato
        dp.ellipse([px - 48, py - 72, px + 48, py + 22], fill=(14, 16, 24), outline=(70, 85, 115), width=2)
        dp.polygon([(px - 46, py - 45), (px - 55, py - 102), (px - 14, py - 68)], fill=(14, 16, 24))
        dp.polygon([(px + 46, py - 45), (px + 55, py - 102), (px + 14, py - 68)], fill=(14, 16, 24))
        # Ojos dorados brillantes
        dp.polygon([(px - 32, py - 26), (px - 10, py - 20), (px - 28, py - 14)], fill=(255, 210, 40))
        dp.polygon([(px + 32, py - 26), (px + 10, py - 20), (px + 28, py - 14)], fill=(255, 210, 40))
        # Katana plateada con destello
        dp.line([(px - 95, py + 95), (px + 125, py - 85)], fill=(240, 248, 255), width=6)
        dp.line([(px - 95, py + 95), (px + 125, py - 85)], fill=(0, 240, 255), width=2)
    else:
        # Capucha oscura Zed
        dp.polygon([(px - 80, py + 140), (px + 80, py + 140), (px + 52, py - 15), (px - 52, py - 15)], fill=(28, 34, 52))
        dp.ellipse([px - 46, py - 74, px + 46, py + 20], fill=(240, 244, 250))
        # Orejas redondas de ratón ninja
        dp.ellipse([px - 66, py - 94, px - 22, py - 50], fill=(230, 236, 245), outline=(40, 50, 75), width=3)
        dp.ellipse([px + 22, py - 94, px + 66, py - 50], fill=(230, 236, 245), outline=(40, 50, 75), width=3)
        # Visor cibernético azul neón
        dp.rounded_rectangle([px - 38, py - 32, px + 38, py - 12], radius=6, fill=(0, 210, 255), outline=(10, 20, 40), width=2)
        # Dagas de energía duales
        dp.line([(px - 110, py + 45), (px - 45, py - 25)], fill=(0, 240, 255), width=5)
        dp.line([(px + 110, py + 45), (px + 45, py - 25)], fill=(0, 240, 255), width=5)

    # Gotas de lluvia
    for _ in range(45):
        rx = rng.randint(5, w - 5)
        ry = rng.randint(5, h - 95)
        dp.line([(rx, ry), (rx - 6, ry + 18)], fill=(165, 210, 245), width=1)

    return panel
def _ilustrar_vineta(prompt_en, w, h, semilla):
    prompt_full = f"{prompt_en}, anime manga illustration, dramatic lighting, crisp lineart, vibrant contrast"
    url = f"https://pollinations.ai{urllib.parse.quote(prompt_full)}?width={w}&height={h}&seed={semilla}&model=flux&nologo=true"
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0 (Linux; Android 14)"}, timeout=18, verify=False)
        if r.status_code == 200 and "image" in r.headers.get("Content-Type", "") and len(r.content) > 4000:
            return Image.open(BytesIO(r.content)).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
    except Exception as e:
        registrar_error_silencioso("pollinations_vineta", e)

    return _dibujar_respaldo_anime(prompt_en, w, h, semilla)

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
    f_dia = _fuente(17)
    f_sfx = _fuente(26)

    for idx, caja in enumerate(cajas):
        v = vinetas[idx] if idx < len(vinetas) else {"visual": "anime battle", "dialogo": "...", "sfx": "¡ZAS!"}
        x1, y1, x2, y2 = caja
        vw, vh = x2 - x1, y2 - y1
        arte = _ilustrar_vineta(v.get("visual", ""), vw, vh, int(time.time()) + idx * 13)
        img.paste(arte, (x1, y1))
        d.rectangle([x1, y1, x2, y2], outline=(15, 23, 42), width=4)

        # Onomatopeya con contorno blanco para que siempre se lea
        sfx = v.get("sfx", "")
        if sfx:
            for ox, oy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
                d.text((x1 + 14 + ox, y1 + 12 + oy), sfx, fill=(255, 255, 255), font=f_sfx)
            d.text((x1 + 14, y1 + 12), sfx, fill=(220, 38, 38), font=f_sfx)

        # Globo de diálogo con ajuste automático de líneas (sin cortarse)
        dialogo = v.get("dialogo", "").strip()
        lineas = textwrap.wrap(dialogo, width=32)[:3]
        alto_globo = max(68, 22 + len(lineas) * 23)
        d.rounded_rectangle(
            [x1 + 8, y2 - alto_globo - 8, x2 - 8, y2 - 8],
            radius=12,
            fill=(255, 255, 255),
            outline=(15, 23, 42),
            width=3
        )
        for li, linea in enumerate(lineas):
            d.text((x1 + 18, y2 - alto_globo + 2 + li * 22), linea, fill=(15, 23, 42), font=f_dia)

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
