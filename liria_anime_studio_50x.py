import os, re, math, wave, time, random, asyncio, datetime, subprocess, shutil, textwrap, urllib.parse, requests, urllib3
import numpy as np
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageChops
from rutas_sistema import ruta_datos, registrar_error_silencioso

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def _dir_anime():
    base = ruta_datos("Anime_Studio_Liria")
    try:
        if os.path.exists("/sdcard/Download") and os.access("/sdcard/Download", os.W_OK):
            base = "/sdcard/Download/Liria_AI/Anime_Studio_Liria"
    except Exception:
        pass
    os.makedirs(base, exist_ok=True)
    return base

CARPETA_ANIME = _dir_anime()
TMP_ANIME = ruta_datos("tmp_anime_render")
os.makedirs(TMP_ANIME, exist_ok=True)

def _fuente_anime(tam):
    for r in ["/system/fonts/Roboto-Bold.ttf", "/system/fonts/Roboto-Regular.ttf", "/system/fonts/DroidSans-Bold.ttf"]:
        if os.path.exists(r):
            try:
                return ImageFont.truetype(r, tam)
            except Exception:
                pass
    return ImageFont.load_default()

def _aplicar_postproceso_estudio(img):
    brillo = ImageEnhance.Brightness(img).enhance(1.14).filter(ImageFilter.GaussianBlur(radius=10))
    img = ImageChops.screen(img, brillo.point(lambda p: int(p * 0.25)))
    r, g, b = img.split()
    r = ImageChops.offset(r, 2, 0)
    b = ImageChops.offset(b, -2, 0)
    img = Image.merge("RGB", (r, g, b))
    img = ImageEnhance.Contrast(img).enhance(1.16)
    img = ImageEnhance.Color(img).enhance(1.20)
    return img

def _dibujar_ojo_anime_color(draw, cx, cy, rx, ry, color_iris, mirar_izq=False):
    # Esclerótica con sombra superior
    draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(248, 250, 255), outline=(18, 22, 34), width=3)
    draw.pieslice([cx - rx, cy - ry, cx + rx, cy + ry], 185, 355, fill=(195, 208, 232))
    # Pestaña superior gruesa estilo anime
    draw.arc([cx - rx - 4, cy - ry - 4, cx + rx + 4, cy + ry], 190, 350, fill=(12, 14, 24), width=7)
    # Iris degradado
    ox = -4 if mirar_izq else 4
    ir_x, ir_y = int(rx * 0.56), int(ry * 0.82)
    draw.ellipse([cx + ox - ir_x, cy - ir_y + 2, cx + ox + ir_x, cy + ir_y + 2], fill=color_iris, outline=(15, 20, 35), width=2)
    # Pupila
    draw.ellipse([cx + ox - ir_x // 2, cy - ir_y // 2 + 2, cx + ox + ir_x // 2, cy + ir_y // 2 + 2], fill=(10, 12, 20))
    # Brillos especulares de estudio anime
    draw.ellipse([cx + ox - ir_x + 4, cy - ir_y + 5, cx + ox - 1, cy - 3], fill=(255, 255, 255))
    draw.ellipse([cx + ox + 4, cy + 4, cx + ox + 9, cy + 9], fill=(230, 248, 255))
def _dibujar_respaldo_keyframe_anime(prompt_escena, w, h, semilla):
    rng = random.Random(semilla)
    low_p = prompt_escena.lower()
    es_rival = "zed" in low_p or "rival" in low_p or "blue" in low_p
    es_choque = "clash" in low_p or "explosion" in low_p or "shockwaves" in low_p

    img = Image.new("RGB", (w, h), (10, 14, 28))
    draw = ImageDraw.Draw(img)

    # Cielo cinematográfico con degradado suave
    for y in range(0, h, 3):
        ratio = y / max(1, h)
        if es_choque:
            c = (int(28 + 90 * ratio), int(14 + 35 * ratio), int(55 + 80 * (1 - ratio)))
        elif es_rival:
            c = (int(8 + 20 * ratio), int(22 + 55 * ratio), int(52 + 110 * (1 - ratio)))
        else:
            c = (int(14 + 42 * ratio), int(16 + 28 * ratio), int(48 + 95 * (1 - ratio)))
        draw.line([(0, y), (w, y)], fill=c, width=3)

    # Luna/Aura atmosférica difusa (no círculo sólido plano)
    cx, cy = int(w * (0.28 if es_rival else 0.72)), int(h * 0.24)
    halo_col = (255, 175, 65) if es_choque else ((0, 200, 255) if es_rival else (165, 110, 255))
    for rad in range(145, 20, -8):
        alpha = max(18, int(95 * (1 - rad / 145)))
        c_mix = tuple(min(255, int(halo_col[i] * (alpha / 140) + 18)) for i in range(3))
        draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=c_mix)

    # Horizonte urbano cyberpunk en perspectiva
    for bx in range(-20, w + 40, 74):
        bh = rng.randint(int(h * 0.22), int(h * 0.46))
        draw.rectangle([bx, h - bh, bx + 64, h], fill=(9, 13, 24), outline=(28, 54, 92), width=2)
        for wy in range(h - bh + 20, h - 190, 28):
            if rng.random() > 0.45:
                w_col = (0, 230, 255) if es_rival else (255, 195, 75)
                draw.rectangle([bx + 14, wy, bx + 28, wy + 8], fill=w_col)

    if es_choque:
        # Choque épico de dos energías + primer plano dividido
        ox, oy = w // 2, int(h * 0.48)
        for ang in range(0, 360, 6):
            rad = math.radians(ang)
            l_col = (255, 215, 80) if ang % 12 == 0 else (0, 230, 255)
            draw.line([(ox, oy), (ox + int(math.cos(rad) * w), oy + int(math.sin(rad) * h))], fill=l_col, width=3)
        draw.ellipse([ox - 95, oy - 95, ox + 95, oy + 95], fill=(255, 250, 230), outline=(0, 235, 255), width=6)
        # Ojos enfrentados en choque
        _dibujar_ojo_anime_color(draw, int(w * 0.28), int(h * 0.34), 68, 36, (255, 185, 35), mirar_izq=False)
        _dibujar_ojo_anime_color(draw, int(w * 0.72), int(h * 0.60), 68, 36, (0, 210, 255), mirar_izq=True)
    else:
        # Retrato anime en plano medio con cel-shading y cabello dinámico
        px, py = w // 2, int(h * 0.50)
        # Capa/traje con sombras cel-shading
        capa_col = (22, 34, 62) if es_rival else (38, 18, 48)
        borde_col = (0, 225, 255) if es_rival else (255, 95, 135)
        draw.polygon([(px - 210, h - 175), (px + 210, h - 175), (px + 120, py + 55), (px - 120, py + 55)], fill=capa_col, outline=borde_col, width=3)
        # Cuello y rostro con sombra lateral
        draw.rectangle([px - 34, py + 15, px + 34, py + 75], fill=(224, 186, 168))
        draw.polygon([(px - 88, py - 95), (px + 88, py - 95), (px + 74, py - 5), (px, py + 45), (px - 74, py - 5)], fill=(248, 222, 206), outline=(45, 30, 35), width=2)
        draw.polygon([(px + 10, py - 95), (px + 88, py - 95), (px + 74, py - 5), (px, py + 45), (px + 18, py - 10)], fill=(226, 192, 176))
        # Ojos anime detallados
        iris = (0, 210, 255) if es_rival else (255, 185, 45)
        _dibujar_ojo_anime_color(draw, px - 42, py - 28, 26, 18, iris, mirar_izq=es_rival)
        _dibujar_ojo_anime_color(draw, px + 42, py - 28, 26, 18, iris, mirar_izq=es_rival)
        # Cejas y expresión
        draw.line([(px - 68, py - 52), (px - 16, py - 42)], fill=(20, 24, 38), width=4)
        draw.line([(px + 68, py - 52), (px + 16, py - 42)], fill=(20, 24, 38), width=4)
        draw.line([(px - 18, py + 16), (px + 18, py + 14)], fill=(155, 85, 85), width=3)
        # Cabello anime con mechones y brillo superior
        pelo_base = (228, 236, 250) if es_rival else (24, 28, 46)
        pelo_brillo = (255, 255, 255) if es_rival else (85, 115, 185)
        draw.polygon([
            (px - 108, py - 35), (px - 95, py - 155), (px - 35, py - 185),
            (px + 25, py - 190), (px + 92, py - 150), (px + 112, py - 30),
            (px + 65, py - 85), (px + 22, py - 42), (px - 8, py - 82),
            (px - 45, py - 40), (px - 75, py - 85)
        ], fill=pelo_base, outline=(12, 15, 25), width=3)
        draw.arc([px - 75, py - 155, px + 75, py - 95], 200, 340, fill=pelo_brillo, width=5)
        # Destello de energía en la katana/cuchilla
        draw.line([(px - 220, py + 170), (px + 240, py - 160)], fill=(255, 255, 255), width=7)
        draw.line([(px - 220, py + 170), (px + 240, py - 160)], fill=iris, width=3)

    # Partículas luminosas flotantes
    for _ in range(45):
        rx, ry = rng.randint(15, w - 15), rng.randint(80, h - 205)
        r_p = rng.randint(2, 5)
        draw.ellipse([rx - r_p, ry - r_p, rx + r_p, ry + r_p], fill=(175, 240, 255))

    return _aplicar_postproceso_estudio(img)

def _generar_keyframe_estudio(prompt_escena, w=720, h=1280, semilla=42):
    prompt_pro = (
        f"{prompt_escena}, authentic 2D Japanese anime keyframe screenshot, "
        "ufotable and MAPPA studio animation style, crisp clean ink lineart, "
        "dramatic cel shading, volumetric lighting, cinematic composition, "
        "high budget TV anime production, no text, no watermark"
    )
    url = f"https://pollinations.ai{urllib.parse.quote(prompt_pro)}?width={w}&height={h}&seed={semilla}&model=flux&nologo=true"
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0 (Linux; Android 14)"}, timeout=22, verify=False)
        if r.status_code == 200 and "image" in r.headers.get("Content-Type", "") and len(r.content) > 6000:
            base = Image.open(BytesIO(r.content)).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
            return _aplicar_postproceso_estudio(base)
    except Exception as e:
        registrar_error_silencioso("pollinations_anime", e)

    return _dibujar_respaldo_keyframe_anime(prompt_escena, w, h, semilla)
def _sintetizar_sfx_anime(ruta_wav, duracion=4.0):
    sr = 22050
    t = np.linspace(0, duracion, int(sr * duracion), endpoint=False)
    pad = (0.14 * np.sin(2 * np.pi * 146.83 * t) +
           0.10 * np.sin(2 * np.pi * 174.61 * t) +
           0.08 * np.sin(2 * np.pi * 220.00 * t))
    impacto = 0.45 * np.sin(2 * np.pi * np.linspace(110, 35, len(t)) * t) * np.exp(-3.2 * t)
    audio = np.int16(np.clip(pad + impacto, -1.0, 1.0) * 32767)
    with wave.open(ruta_wav, "w") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(audio.tobytes())

async def _generar_voz_anime(texto, voz_id, ruta_mp3, rate="+6%", pitch="+2Hz"):
    import edge_tts
    com = edge_tts.Communicate(texto, voz_id, rate=rate, pitch=pitch)
    await com.save(ruta_mp3)

def _ejecutar_coro(coro):
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(coro)
        loop.close()
    except Exception:
        pass

def _dibujar_subtitulo_estudio(img, personaje, dialogo, f_nom, f_sub):
    frame = img.copy()
    draw = ImageDraw.Draw(frame)
    w, h = frame.size
    draw.rectangle([0, 0, w, 70], fill=(5, 5, 8))
    draw.rectangle([0, h - 195, w, h], fill=(5, 5, 8))
    draw.text((38, h - 182), f"ANIME STUDIO  |  {personaje.upper()}", fill=(56, 189, 248), font=f_nom)

    ancho_chars = 38 if w <= 800 else 68
    lineas = textwrap.wrap(dialogo.strip(), width=ancho_chars)[:3]
    for idx_l, linea in enumerate(lineas):
        y_pos = h - 142 + idx_l * 34
        for dx, dy in [(-2, -2), (2, -2), (-2, 2), (2, 2)]:
            draw.text((38 + dx, y_pos + dy), linea, fill=(0, 0, 0), font=f_sub)
        draw.text((38, y_pos), linea, fill=(255, 255, 255), font=f_sub)
    return frame

def renderizar_escena_anime(tema, escenas_lista, formato="vertical"):
    w, h = (720, 1280) if formato == "vertical" else (1280, 720)
    fps = 24
    f_nom, f_sub = _fuente_anime(22), _fuente_anime(24)
    voces = [
        ("es-VE-SebastianNeural", "+8%", "+3Hz"),
        ("es-MX-JorgeNeural", "+2%", "-6Hz"),
        ("es-VE-PaolaNeural", "+8%", "+2Hz")
    ]
    tiene_ffmpeg = shutil.which("ffmpeg") is not None
    segmentos_mp4 = []
    keyframes_guardados = []
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", tema.lower()).strip("_")[:25] or "anime_liria"
    marca_ts = datetime.datetime.now().strftime("%H%M%S")

    for idx, esc in enumerate(escenas_lista):
        keyframe = _generar_keyframe_estudio(esc["visual"], w=w, h=h, semilla=int(time.time()) + idx * 13)
        kf_con_sub = _dibujar_subtitulo_estudio(keyframe, esc["personaje"], esc["dialogo"], f_nom, f_sub)
        ruta_kf = os.path.join(CARPETA_ANIME, f"Escena_{slug}_{marca_ts}_{idx+1}.png")
        kf_con_sub.save(ruta_kf, "PNG")
        keyframes_guardados.append(ruta_kf)

        voz_mp3 = os.path.join(TMP_ANIME, f"voz_{idx}.mp3")
        bgm_wav = os.path.join(TMP_ANIME, f"bgm_{idx}.wav")
        voz_id, rt, pt = voces[idx % len(voces)]
        _ejecutar_coro(_generar_voz_anime(esc["dialogo"], voz_id, voz_mp3, rt, pt))

        if not tiene_ffmpeg:
            if os.path.exists(voz_mp3):
                shutil.copy2(voz_mp3, os.path.join(CARPETA_ANIME, f"Voz_{slug}_{marca_ts}_{idx+1}.mp3"))
            continue

        duracion = 3.5
        if os.path.exists(voz_mp3) and shutil.which("ffprobe"):
            try:
                out_dur = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", voz_mp3], text=True).strip()
                duracion = max(2.8, float(out_dur) + 0.6)
            except Exception:
                pass
        _sintetizar_sfx_anime(bgm_wav, duracion=duracion)

        total_frames = int(duracion * fps)
        dir_frames = os.path.join(TMP_ANIME, f"frames_{idx}")
        os.makedirs(dir_frames, exist_ok=True)
        for f_old in os.listdir(dir_frames):
            os.remove(os.path.join(dir_frames, f_old))

        for fn in range(total_frames):
            prog = fn / max(1, total_frames - 1)
            zoom = 1.0 + 0.09 * prog
            nw, nh = int(w * zoom), int(h * zoom)
            zoomed = keyframe.resize((nw, nh), Image.Resampling.BILINEAR)
            shake_x = int(math.sin(fn * 2.5) * 10 * (1 - prog * 4)) if fn < total_frames // 4 else 0
            shake_y = int(math.cos(fn * 2.5) * 10 * (1 - prog * 4)) if fn < total_frames // 4 else 0
            left = max(0, min(nw - w, (nw - w) // 2 + shake_x))
            top = max(0, min(nh - h, (nh - h) // 2 + shake_y))
            cuadro = zoomed.crop((left, top, left + w, top + h))
            if fn < 3:
                blanco = Image.new("RGB", (w, h), (255, 255, 255))
                cuadro = Image.blend(cuadro, blanco, 0.55 - fn * 0.18)
            cuadro = _dibujar_subtitulo_estudio(cuadro, esc["personaje"], esc["dialogo"], f_nom, f_sub)
            cuadro.save(os.path.join(dir_frames, f"f_{fn:04d}.jpg"), quality=88)

        seg_mp4 = os.path.join(TMP_ANIME, f"seg_{idx}.mp4")
        if os.path.exists(voz_mp3):
            subprocess.run([
                "ffmpeg", "-y", "-framerate", str(fps), "-i", f"{dir_frames}/f_%04d.jpg",
                "-i", voz_mp3, "-i", bgm_wav,
                "-filter_complex", "[1:a]volume=1.3[v];[2:a]volume=0.35[b];[v][b]amix=inputs=2:duration=first[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-shortest", seg_mp4
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.run([
                "ffmpeg", "-y", "-framerate", str(fps), "-i", f"{dir_frames}/f_%04d.jpg",
                "-i", bgm_wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-shortest", seg_mp4
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if os.path.exists(seg_mp4):
            segmentos_mp4.append(seg_mp4)

    if segmentos_mp4 and tiene_ffmpeg:
        lista_concat = os.path.join(TMP_ANIME, "concat_anime.txt")
        with open(lista_concat, "w") as lf:
            for s in segmentos_mp4:
                lf.write(f"file '{os.path.abspath(s)}'\n")
        final_mp4 = os.path.join(CARPETA_ANIME, f"Anime_{slug}_{marca_ts}.mp4")
        subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lista_concat, "-c", "copy", final_mp4], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if os.path.exists(final_mp4):
            return "mp4", final_mp4

    return "png", (keyframes_guardados[0] if keyframes_guardados else None)

def generar_anime_rapido(tema="Duelo bajo la lluvia de neón", formato="vertical"):
    escenas = [
        {"personaje": "Kuro", "visual": f"anime samurai boy with glowing golden eyes standing on rainy cyberpunk rooftop at night, {tema}", "dialogo": "Llevo demasiado tiempo esperando este momento bajo la tormenta."},
        {"personaje": "Zed", "visual": f"anime rival ninja warrior with blue energy blades smirking in dark neon alley, dynamic angle, {tema}", "dialogo": "¡Veamos si tu velocidad está a la altura de tu leyenda!"},
        {"personaje": "Narrador", "visual": f"epic anime sword clash explosion with golden and blue lightning shockwaves, sakuga animation, {tema}", "dialogo": "¡Dos voluntades chocan en el límite del destino!"}
    ]
    tipo, salida = renderizar_escena_anime(tema, escenas, formato=formato)
    if tipo == "mp4" and salida:
        return f"IMG_MANGA::{salida}::¡Producción de Anime 24 FPS con doblaje y banda sonora terminada!"
    if tipo == "png" and salida:
        return f"IMG_MANGA::{salida}::¡Escenas Anime HD y doblaje creadas! Toca Animar para reproducir."
    return "No pude generar la escena anime en este momento."

def procesar_anime_studio_50x(texto):
    t = texto.strip()
    low = t.lower()

    if any(p in low for p in [
        "crear anime", "crea anime", "crea un anime", "crear un anime",
        "hacer anime", "hacer un anime", "crea episodio anime",
        "anima escena", "produce anime", "producir anime", "genera anime", "generar anime"
    ]):
        tema = re.sub(
            r"^(?:crear|crea|hacer|anima|produce|producir|genera|generar)\s+(?:un\s+)?(?:episodio\s+)?(?:de\s+)?anime\s*(?:sobre|de|llamado)?\s*",
            "", t, flags=re.IGNORECASE
        ).strip() or "Duelo bajo la lluvia de neón"
        formato = "horizontal" if "horizontal" in low or "cine" in low else "vertical"
        return generar_anime_rapido(tema, formato=formato)

    if any(p in low for p in ["poderes de anime", "estudio anime"]):
        return "Estudio Anime 50x activo: arte cel-shading 2D, postprocesado bloom, animación por escenas y doblaje multi-voz."

    return None
