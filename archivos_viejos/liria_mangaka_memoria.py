import os, re, json, time, math, random, textwrap, urllib.parse, requests, urllib3
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance
from firma_autor import estampar_firma_imagen
from rutas_sistema import ruta_datos, registrar_error_silencioso

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

ARCHIVO_BIBLIA = ruta_datos("biblia_manga_liria.json")
API_KEY = os.environ.get("GEMINI_API_KEY", "")

def _dir_mangas():
    base = ruta_datos("Mangas_Liria")
    try:
        if os.path.exists("/sdcard/Download") and os.access("/sdcard/Download", os.W_OK):
            base = "/sdcard/Download/Liria_AI/Mangas_Liria"
    except Exception:
        pass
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
                "rol": "Samurái protagonista",
                "apariencia_en": "intense young anime swordsman warrior with spiky dark hair, glowing eyes, torn scarf, silver katana",
                "personalidad": "Serio, honorable, implacable"
            },
            "Zed": {
                "rol": "Ninja rival",
                "apariencia_en": "clever silver-haired anime ninja rival with cyber visor, dark hooded cloak, twin energy daggers",
                "personalidad": "Astuto, sarcástico, veloz"
            }
        },
        "reglas_mejora": [
            "Mantener siempre la misma vestimenta y rasgos de Kuro y Zed",
            "Incluir planos de acción dinámicos, primeros planos y tramas manga"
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
        r = requests.post(url, json=payload, timeout=30, verify=False)
        if r.status_code == 200:
            texto = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(texto)
    except Exception as e:
        registrar_error_silencioso("consultar_gemini_guion", e)
    return None

def _aplicar_screentone(draw, x1, y1, x2, y2, paso=7, radio=1, color=(155, 162, 175)):
    for yy in range(y1, y2, paso):
        desp = (paso // 2) if ((yy // paso) % 2 == 1) else 0
        for xx in range(x1 + desp, x2, paso):
            draw.ellipse([xx - radio, yy - radio, xx + radio, yy + radio], fill=color)

def _dibujar_respaldo_manga_real(prompt_en, w, h, semilla, idx_vineta=0):
    rng = random.Random(semilla + idx_vineta * 31)
    es_zed = "zed" in prompt_en.lower() or "rival" in prompt_en.lower() or "visor" in prompt_en.lower()

    # Papel manga blanco/marfil con tinta negra de alto contraste
    panel = Image.new("RGB", (w, h), (246, 247, 250))
    dp = ImageDraw.Draw(panel)

    # Cielo entintado + trama screentone
    for y in range(0, int(h * 0.65), 3):
        tono = int(22 + (y / max(1, h)) * 185)
        dp.line([(0, y), (w, y)], fill=(tono, tono, min(255, tono + 8)), width=3)
    _aplicar_screentone(dp, 0, 0, w, int(h * 0.55), paso=8, radio=1, color=(110, 118, 132))

    # Media luna manga con halo entintado
    lx, ly = int(w * (0.78 if idx_vineta % 2 == 0 else 0.22)), int(h * 0.20)
    dp.ellipse([lx - 44, ly - 44, lx + 44, ly + 44], fill=(255, 255, 255), outline=(15, 18, 26), width=3)
    dp.ellipse([lx - 28, ly - 50, lx + 52, ly + 30], fill=(32, 36, 48))

    if idx_vineta == 1:
        # VIÑETA 2: PRIMER PLANO INTENSO DE ROSTRO Y OJO ANIME MANGA
        dp.rectangle([0, 0, w, h], fill=(20, 22, 30))
        # Líneas de tensión radiales
        for ang in range(0, 360, 7):
            rad = math.radians(ang)
            dp.line([(w // 2, h // 2), (w // 2 + int(math.cos(rad) * w), h // 2 + int(math.sin(rad) * h))], fill=(75, 82, 96), width=2)
        # Franja diagonal iluminada del rostro
        dp.polygon([(0, int(h * 0.14)), (w, int(h * 0.06)), (w, int(h * 0.78)), (0, int(h * 0.86))], fill=(248, 249, 252), outline=(10, 12, 18), width=5)
        _aplicar_screentone(dp, 0, int(h * 0.58), w, int(h * 0.82), paso=6, radio=1, color=(175, 182, 195))
        # Ceja afilada + ojo manga hiperdetallado
        ex, ey = int(w * 0.52), int(h * 0.44)
        dp.polygon([(ex - 135, ey - 58), (ex + 115, ey - 22), (ex + 115, ey - 38), (ex - 135, ey - 76)], fill=(12, 14, 20))
        dp.ellipse([ex - 95, ey - 36, ex + 95, ey + 42], fill=(255, 255, 255), outline=(10, 12, 18), width=5)
        dp.arc([ex - 102, ey - 42, ex + 102, ey + 44], 185, 355, fill=(10, 12, 18), width=10)
        # Iris con tramas y reflejos blancos
        dp.ellipse([ex - 42, ey - 32, ex + 42, ey + 38], fill=(22, 26, 36))
        dp.ellipse([ex - 20, ey - 14, ex + 20, ey + 20], fill=(8, 10, 14))
        dp.ellipse([ex - 32, ey - 24, ex - 6, ey - 2], fill=(255, 255, 255))
        dp.ellipse([ex + 12, ey + 10, ex + 26, ey + 24], fill=(255, 255, 255))
        # Mechones de cabello cruzando el rostro
        dp.polygon([(0, int(h * 0.08)), (int(w * 0.28), int(h * 0.08)), (int(w * 0.14), int(h * 0.62))], fill=(14, 16, 22))
        dp.polygon([(int(w * 0.76), int(h * 0.06)), (w, int(h * 0.06)), (int(w * 0.88), int(h * 0.68))], fill=(14, 16, 22))

    elif idx_vineta == 2:
        # VIÑETA 3: CHOQUE DIAGONAL DE ESPADAS CON LÍNEAS CINÉTICAS DE VELOCIDAD
        dp.rectangle([0, 0, w, h], fill=(16, 18, 24))
        ox, oy = int(w * 0.50), int(h * 0.44)
        for ang in range(0, 360, 4):
            rad = math.radians(ang)
            r_in = rng.randint(45, 95)
            dp.line(
                [(ox + int(math.cos(rad) * r_in), oy + int(math.sin(rad) * r_in)),
                 (ox + int(math.cos(rad) * max(w, h)), oy + int(math.sin(rad) * max(w, h)))],
                fill=(245, 248, 255) if ang % 8 == 0 else (130, 138, 152),
                width=3 if ang % 8 == 0 else 1
            )
        # Destello estrella de impacto
        puntas = []
        for i in range(16):
            ang = math.radians(i * (360 / 16))
            rad = 115 if i % 2 == 0 else 42
            puntas.append((ox + int(math.cos(ang) * rad), oy + int(math.sin(ang) * rad)))
        dp.polygon(puntas, fill=(255, 255, 255), outline=(10, 12, 18), width=4)
        # Dos hojas cruzadas en X con brillo metálico
        dp.polygon([(20, h - 90), (w - 40, 45), (w - 18, 72), (45, h - 65)], fill=(255, 255, 255), outline=(10, 12, 18), width=4)
        dp.polygon([(40, 50), (w - 20, h - 90), (w - 45, h - 65), (18, 76)], fill=(225, 230, 240), outline=(10, 12, 18), width=4)

    else:
        # VIÑETAS 1 Y 4: HORIZONTE URBANO DETALLADO + SILUETA MANGA EN PERSPECTIVA
        for bx in range(-10, w + 30, 56):
            bh = rng.randint(int(h * 0.25), int(h * 0.56))
            dp.rectangle([bx, h - bh, bx + 48, h], fill=(18, 22, 30), outline=(240, 244, 250), width=2)
            for wy in range(h - bh + 14, h - 95, 20):
                if rng.random() > 0.42:
                    dp.rectangle([bx + 10, wy, bx + 20, wy + 7], fill=(245, 248, 255))

        px = int(w * (0.36 if idx_vineta == 0 else 0.62))
        py = int(h * 0.52)
        # Capa ondeante con achurado en tinta
        dp.polygon([(px - 125, py + 155), (px + 135, py + 155), (px + 75, py + 8), (px - 75, py + 8)], fill=(14, 16, 22), outline=(245, 248, 255), width=2)
        dp.polygon([(px - 60, py + 12), (px + 65, py + 12), (px + 145, py + 58), (px - 115, py + 42)], fill=(52, 58, 70), outline=(10, 12, 18), width=3)
        # Rostro perfil/tres cuartos con cabello manga en punta
        dp.polygon([(px - 44, py - 68), (px + 44, py - 68), (px + 36, py - 4), (px, py + 24), (px - 36, py - 4)], fill=(250, 251, 254), outline=(12, 14, 20), width=3)
        dp.polygon([(px - 56, py - 35), (px - 48, py - 108), (px - 12, py - 125), (px + 22, py - 122), (px + 54, py - 95), (px + 60, py - 32), (px + 28, py - 58), (px, py - 34), (px - 28, py - 58)], fill=(14, 16, 22) if not es_zed else (225, 230, 240), outline=(10, 12, 18), width=3)
        # Ojos afilados brillantes
        dp.polygon([(px - 28, py - 24), (px - 8, py - 18), (px - 24, py - 12)], fill=(10, 12, 18))
        dp.polygon([(px + 28, py - 24), (px + 8, py - 18), (px + 24, py - 12)], fill=(10, 12, 18))
        # Katana en guardia
        dp.line([(px - 110, py + 95), (px + 135, py - 85)], fill=(255, 255, 255), width=6)
        dp.line([(px - 110, py + 95), (px + 135, py - 85)], fill=(10, 12, 18), width=2)

    # Líneas diagonales de lluvia en tinta
    for _ in range(55):
        rx = rng.randint(5, w - 5)
        ry = rng.randint(5, h - 85)
        dp.line([(rx, ry), (rx - 7, ry + 20)], fill=(215, 222, 235), width=1)

    return panel

def _ilustrar_vineta(prompt_en, w, h, semilla, idx_vineta=0):
    prompt_full = (
        f"{prompt_en}, authentic Japanese black and white manga panel, "
        "shonen jump ink lineart, screentone shading, dramatic speed lines, "
        "high contrast monochrome comic art, no color, no text"
    )
    url = f"https://pollinations.ai{urllib.parse.quote(prompt_full)}?width={w}&height={h}&seed={semilla + idx_vineta}&model=flux&nologo=true"
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0 (Linux; Android 14)"}, timeout=18, verify=False)
        if r.status_code == 200 and "image" in r.headers.get("Content-Type", "") and len(r.content) > 4000:
            im = Image.open(BytesIO(r.content)).convert("L")
            im = ImageEnhance.Contrast(im).enhance(1.45)
            return im.convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
    except Exception as e:
        registrar_error_silencioso("pollinations_vineta", e)

    return _dibujar_respaldo_manga_real(prompt_en, w, h, semilla, idx_vineta=idx_vineta)

def dibujar_pagina_manga_memoria(titulo_cap, vinetas, ruta_destino):
    W, H = 900, 1280
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([18, 18, W - 18, H - 64], outline=(10, 12, 18), width=6)
    d.text((34, 26), titulo_cap.upper()[:42], fill=(10, 12, 18), font=_fuente(23))

    # Distribución dinámica de página manga: 1 panorámica arriba + 2 centrales + 1 cierre ancho abajo
    cajas = [
        (32, 62, W - 32, 430),
        (32, 444, 442, 845),
        (458, 444, W - 32, 845),
        (32, 859, W - 32, H - 78)
    ]
    f_dia = _fuente(17)
    f_sfx = _fuente(27)

    for idx, caja in enumerate(cajas):
        v = vinetas[idx] if idx < len(vinetas) else {"visual": "anime battle", "dialogo": "...", "sfx": "¡ZAS!"}
        x1, y1, x2, y2 = caja
        vw, vh = x2 - x1, y2 - y1
        arte = _ilustrar_vineta(v.get("visual", ""), vw, vh, int(time.time()) + idx * 17, idx_vineta=idx)
        img.paste(arte, (x1, y1))
        d.rectangle([x1, y1, x2, y2], outline=(10, 12, 18), width=4)

        sfx = v.get("sfx", "")
        if sfx:
            for ox, oy in [(-2, 0), (2, 0), (0, -2), (0, 2), (-2, -2), (2, 2)]:
                d.text((x1 + 14 + ox, y1 + 10 + oy), sfx, fill=(255, 255, 255), font=f_sfx)
            d.text((x1 + 14, y1 + 10), sfx, fill=(15, 18, 26), font=f_sfx)

        dialogo = v.get("dialogo", "").strip()
        ancho_wrap = 54 if vw > 550 else 28
        lineas = textwrap.wrap(dialogo, width=ancho_wrap)[:3]
        alto_globo = max(58, 20 + len(lineas) * 22)
        d.rounded_rectangle(
            [x1 + 10, y2 - alto_globo - 8, x2 - 10, y2 - 8],
            radius=14,
            fill=(255, 255, 255),
            outline=(10, 12, 18),
            width=3
        )
        for li, linea in enumerate(lineas):
            d.text((x1 + 20, y2 - alto_globo + 2 + li * 21), linea, fill=(10, 12, 18), font=f_dia)

    img.save(ruta_destino, "PNG")
    try:
        estampar_firma_imagen(ruta_destino)
    except Exception:
        pass
    return ruta_destino

def crear_o_mejorar_capitulo(num_capitulo=1, num_paginas=1, instruccion_mejora=None, tema_custom=None):
    biblia = cargar_biblia()
    if tema_custom:
        biblia["titulo_obra"] = tema_custom[:40]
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
                    {"visual": f"{kuro} standing on rainy neon rooftop, wide shot", "dialogo": "Sé que tienes el pergamino cibernético, Zed.", "sfx": "¡LLUVIA!"},
                    {"visual": f"extreme close up of {kuro} intense eyes in manga ink style", "dialogo": "¡No daré ni un solo paso atrás!", "sfx": "¡MIRADA!"},
                    {"visual": f"{kuro} and {zed} katana clash with lightning shockwaves", "dialogo": "¡El poder del núcleo acaba de despertar!", "sfx": "¡SHING!"},
                    {"visual": f"{zed} leaping backwards on rooftop edge holding glowing scroll", "dialogo": "Continuará en la próxima batalla...", "sfx": "¡ZAS!"}
                ]
            ]
        }

    biblia["capitulos"][cap_key] = {
        "version": (capitulo_previo.get("version", 0) + 1) if capitulo_previo else 1,
        "resumen": resultado["resumen"],
        "paginas": resultado["paginas"]
    }
    guardar_biblia(biblia)

    slug = re.sub(r"[^a-z0-9]+", "_", biblia["titulo_obra"].lower()).strip("_")[:30] or "manga_liria"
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
    t = texto.strip()
    low = t.lower()
    if any(p in low for p in [
        "crear manga", "crea manga", "crea un manga", "crear un manga", "hacer manga",
        "capitulo manga", "capítulo manga", "crea capitulo", "crea capítulo",
        "continua el manga", "continúa el manga", "mejora el capitulo", "mejora el capítulo"
    ]):
        m_num = re.search(r"(?:capitulo|capítulo)\s+(\d+)", low)
        num = int(m_num.group(1)) if m_num else (len(cargar_biblia().get("capitulos", {})) + 1)
        mejora = t if "mejora" in low else None
        tema_custom = re.sub(r"^(?:crear|crea|hacer)\s+(?:un\s+)?manga\s*(?:sobre|de|llamado)?\s*", "", t, flags=re.IGNORECASE).strip()
        if tema_custom.lower() == low:
            tema_custom = None
        ruta_pag, dir_cap = crear_o_mejorar_capitulo(num_capitulo=num, num_paginas=1, instruccion_mejora=mejora, tema_custom=tema_custom)
        if ruta_pag and os.path.exists(ruta_pag):
            return f"IMG_MANGA::{ruta_pag}::Manga Capítulo {num} creado en tinta B&N y guardado en {dir_cap}."
    return None
