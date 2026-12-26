import os, re, math, wave, time, random, asyncio, datetime, subprocess, shutil, urllib.parse, requests
import numpy as np
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageChops

def _dir_anime():
    base = "/sdcard/Download/Liria_AI/Anime_Studio_Liria" if os.path.exists("/sdcard/Download") else "salidas_liria/Anime_Studio_Liria"
    os.makedirs(base, exist_ok=True)
    return base

CARPETA_ANIME = _dir_anime()
TMP_ANIME = "tmp_liria/anime_render"
os.makedirs(TMP_ANIME, exist_ok=True)

def _fuente_anime(tam):
    for r in ["/system/fonts/Roboto-Bold.ttf", "/system/fonts/Roboto-Regular.ttf"]:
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
def _generar_keyframe_estudio(prompt_escena, w=720, h=1280, semilla=42):
    prompt_pro = (
        f"{prompt_escena}, authentic 2D Japanese anime keyframe screenshot, "
        "ufotable and MAPPA studio animation style, crisp clean ink lineart, "
        "dramatic cel shading, volumetric lighting, cinematic composition, "
        "high budget TV anime production, no text, no watermark, no 3d render"
    )
    url = f"https://pollinations.ai{urllib.parse.quote(prompt_pro)}?width={w}&height={h}&seed={semilla}&model=flux&nologo=true"
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0 (Linux; Android 14)"}, timeout=45)
        if r.status_code == 200 and "image" in r.headers.get("Content-Type", "") and len(r.content) > 6000:
            base = Image.open(BytesIO(r.content)).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
            return _aplicar_postproceso_estudio(base)
    except Exception:
        pass

    img = Image.new("RGB", (w, h), (14, 18, 34))
    draw = ImageDraw.Draw(img)
    for y in range(h):
        ratio = y / h
        draw.line([(0, y), (w, y)], fill=(int(18 + 60 * ratio), int(22 + 30 * ratio), int(48 + 90 * (1 - ratio))))
    cx, cy = w // 2, int(h * 0.35)
    for rad in range(180, 60, -15):
        draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(45, 160, 235))
    draw.ellipse([cx - 65, cy - 65, cx + 65, cy + 65], fill=(240, 250, 255))
    draw.polygon([(w*0.2, h), (w*0.38, h*0.48), (w*0.62, h*0.48), (w*0.8, h)], fill=(12, 14, 22), outline=(0, 240, 255))
    draw.ellipse([w*0.41, h*0.36, w*0.59, h*0.50], fill=(12, 14, 22), outline=(0, 240, 255), width=4)
    rng = random.Random(semilla)
    for _ in range(55):
        px, py = rng.randint(0, w), rng.randint(0, h)
        pr = rng.randint(2, 6)
        draw.ellipse([px, py, px + pr, py + pr], fill=(120, 245, 255))
    return _aplicar_postproceso_estudio(img)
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
    draw.rectangle([0, 0, w, 75], fill=(5, 5, 8))
    draw.rectangle([0, h - 180, w, h], fill=(5, 5, 8))
    draw.text((42, h - 165), personaje.upper(), fill=(56, 189, 248), font=f_nom)
    linea = dialogo[:58]
    for dx, dy in [(-2, -2), (2, -2), (-2, 2), (2, 2)]:
        draw.text((42 + dx, h - 125 + dy), linea, fill=(0, 0, 0), font=f_sub)
    draw.text((42, h - 125), linea, fill=(255, 255, 255), font=f_sub)
    return frame
def renderizar_escena_anime(tema, escenas_lista, formato="vertical"):
    w, h = (720, 1280) if formato == "vertical" else (1280, 720)
    fps = 24
    f_nom, f_sub = _fuente_anime(24), _fuente_anime(26)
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
