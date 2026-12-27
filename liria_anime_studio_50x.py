import os, re, math, wave, time, random, asyncio, datetime, subprocess, shutil, textwrap, urllib.parse, requests, urllib3
import numpy as np
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageChops
from rutas_sistema import ruta_datos, registrar_error_silencioso

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def _dir_anime():
    base = "/sdcard/Download/Liria_AI/Anime_Studio_Liria" if os.path.exists("/sdcard/Download") else ruta_datos("Anime_Studio_Liria")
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
    brillo = ImageEnhance.Brightness(img).enhance(1.15).filter(ImageFilter.GaussianBlur(radius=12))
    img = ImageChops.screen(img, brillo.point(lambda p: int(p * 0.28)))
    r, g, b = img.split()
    r = ImageChops.offset(r, 2, 0)
    b = ImageChops.offset(b, -2, 0)
    img = Image.merge("RGB", (r, g, b))
    img = ImageEnhance.Contrast(img).enhance(1.18)
    img = ImageEnhance.Color(img).enhance(1.22)
    return img

def _dibujar_respaldo_keyframe_anime(prompt_escena, w, h, semilla):
    rng = random.Random(semilla)
    es_zed = "zed" in prompt_escena.lower() or "blue energy" in prompt_escena.lower()
    es_choque = "clash" in prompt_escena.lower() or "explosion" in prompt_escena.lower()

    img = Image.new("RGB", (w, h), (12, 16, 30))
    draw = ImageDraw.Draw(img)

    # Cielo nocturno anime con degradado atmosférico
    for y in range(0, h, 4):
        ratio = y / max(1, h)
        c = (
            int(14 + (55 if es_choque else 28) * ratio),
            int(18 + (35 if es_zed else 24) * ratio),
            int(44 + (85 if es_zed else 65) * (1 - ratio))
        )
        draw.line([(0, y), (w, y)], fill=c, width=4)

    # Luna llena anime con halo luminoso
    cx, cy = w // 2, int(h * 0.30)
    color_halo = (255, 190, 50) if es_choque else ((0, 195, 255) if es_zed else (90, 175, 255))
    for rad in range(175, 65, -14):
        draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=color_halo)
    draw.ellipse([cx - 64, cy - 64, cx + 64, cy + 64], fill=(242, 250, 255))

    # Rascacielos y luces de neón de fondo
    for bx in range(0, w, 68):
        bh = rng.randint(int(h * 0.25), int(h * 0.52))
        draw.rectangle([bx, h - bh, bx + 60, h], fill=(8, 11, 20), outline=(28, 48, 78), width=2)
        for wy in range(h - bh + 18, h - 200, 26):
            if rng.random() > 0.4:
                draw.rectangle([bx + 12, wy, bx + 24, wy + 10], fill=(0, 225, 255) if es_zed else (255, 200, 60))

    # Líneas de energía sakuga si hay choque de espadas
    if es_choque:
        ox, oy = w // 2, int(h * 0.48)
        for ang in range(0, 360, 10):
            rad = math.radians(ang)
            draw.line(
                [(ox + int(math.cos(rad) * 80), oy + int(math.sin(rad) * 80)),
                 (ox + int(math.cos(rad) * max(w, h)), oy + int(math.sin(rad) * max(w, h)))],
                fill=(255, 235, 150) if ang % 20 == 0 else (0, 235, 255),
                width=3
            )

    # Personaje estilo anime en primer plano
    px, py = w // 2, int(h * 0.52)
    # Capa / hombros
    draw.polygon([(px - 170, h - 180), (px + 170, h - 180), (px + 95, py + 25), (px - 95, py + 25)], fill=(12, 15, 24), outline=(0, 220, 255) if es_zed else (235, 60, 80), width=3)
    if not es_zed:
        # Bufanda carmesí ondeando al viento
        draw.polygon([(px - 95, py + 28), (px + 95, py + 28), (px + 210, py + 85), (px - 150, py + 65)], fill=(215, 32, 55))
    # Rostro anime estilizado
    draw.polygon([(px - 68, py - 85), (px + 68, py - 85), (px + 56, py - 10), (px, py + 32), (px - 56, py - 10)], fill=(242, 218, 202))
    # Cabello anime con mechones afilados
    color_pelo = (18, 22, 34) if not es_zed else (235, 240, 250)
    draw.polygon([(px - 82, py - 55), (px - 60, py - 145), (px - 15, py - 110), (px + 12, py - 155), (px + 55, py - 115), (px + 84, py - 55), (px + 42, py - 78), (px, py - 42), (px - 42, py - 78)], fill=color_pelo)
    # Ojos anime expresivos con brillo
    color_ojo = (255, 200, 35) if not es_zed else (0, 215, 255)
    draw.polygon([(px - 48, py - 42), (px - 14, py - 34), (px - 42, py - 22)], fill=color_ojo)
    draw.polygon([(px + 48, py - 42), (px + 14, py - 34), (px + 42, py - 22)], fill=color_ojo)
    # Katana / hojas de energía
    draw.line([(px - 180, py + 150), (px + 220, py - 150)], fill=(245, 252, 255), width=8)
    draw.line([(px - 180, py + 150), (px + 220, py - 150)], fill=color_ojo, width=3)

    # Partículas de lluvia y chispas de neón
    for _ in range(65):
        rx, ry = rng.randint(0, w), rng.randint(75, h - 195)
        draw.line([(rx, ry), (rx - 8, ry + 22)], fill=(140, 235, 255), width=2)

    return _aplicar_postproceso_estudio(img)
def _generar_keyframe_estudio(prompt_escena, w=720, h=1280, semilla=42):
    prompt_pro = (
        f"{prompt_escena}, authentic 2D Japanese anime keyframe screenshot, "
        "ufotable and MAPPA studio animation style, crisp clean ink lineart, "
        "dramatic cel shading, volumetric lighting, cinematic composition, "
        "high budget TV anime production, no text, no watermark, no 3d render"
    )
    url = f"https://pollinations.ai{urllib.parse.quote(prompt_pro)}?width={w}&height={h}&seed={semilla}&model=flux&nologo=true"
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0 (Linux; Android 14)"}, timeout=25, verify=False)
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
    draw.text((38, h - 182), personaje.upper(), fill=(56, 189, 248), font=f_nom)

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
    f_nom, f_sub = _fuente_anime(24), _fuente_anime(25)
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
        keyframe = _generar_keyframe_estudio(esc["visual"], w=w, h=h, semilla=int(time.time()) + idx * 7)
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

def procesar_anime_studio_50x(texto):
    t = texto.strip()
    low = t.lower()

    if any(p in low for p in ["crea anime", "crea un anime", "crea episodio anime", "anima escena", "produce anime", "genera anime"]):
        tema = re.sub(r"^(?:crea|anima|produce|genera)\s+(?:un\s+)?(?:episodio\s+)?(?:de\s+)?anime\s*(?:sobre|de|llamado)?\s*", "", t, flags=re.IGNORECASE).strip() or "Duelo bajo la lluvia de neón"
        formato = "horizontal" if "horizontal" in low or "cine" in low else "vertical"
        escenas = [
            {"personaje": "Kuro", "visual": f"anime samurai boy with glowing golden eyes standing on rainy cyberpunk rooftop at night, {tema}", "dialogo": "Llevo demasiado tiempo esperando este momento bajo la tormenta."},
            {"personaje": "Zed", "visual": f"anime rival ninja warrior with blue energy blades smirking in dark neon alley, dynamic angle, {tema}", "dialogo": "¡Veamos si tu velocidad está a la altura de tu leyenda!"},
            {"personaje": "Narrador", "visual": f"epic anime sword clash explosion with golden and blue lightning shockwaves, sakuga animation, {tema}", "dialogo": "¡Dos voluntades chocan en el límite del destino!"}
        ]
        tipo, salida = renderizar_escena_anime(tema, escenas, formato=formato)
        if tipo == "mp4" and salida:
            if shutil.which("termux-open"):
                subprocess.Popen(["termux-open", salida], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return f"¡Producción de anime 24 FPS con doblaje y banda sonora terminada! Guardada en {salida}"
        if tipo == "png" and salida:
            return f"IMG_MANGA::{salida}::¡Escenas anime HD y pistas de doblaje creadas en Descargas/Liria_AI/Anime_Studio_Liria!"
        return "No pude generar la escena anime en este momento."

    if any(p in low for p in ["poderes de anime", "estudio anime"]):
        return "Estudio Anime 50x activo: arte cel-shading 2D, postprocesado bloom/aberración cromática, animación 24 FPS con zoom y camera shake, doblaje multi-voz y banda sonora."

    return None

