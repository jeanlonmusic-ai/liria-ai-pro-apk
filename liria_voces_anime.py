import os, re, glob, asyncio, datetime, subprocess, shutil

def _dir_voces():
    base = "/sdcard/Download/Liria_AI/Estudio_Voces_Liria" if os.path.exists("/sdcard/Download") else "salidas_liria/Estudio_Voces_Liria"
    os.makedirs(base, exist_ok=True)
    return base

CARPETA_PRODUCCION = _dir_voces()
os.makedirs("tmp_liria", exist_ok=True)

ARQUETIPOS_ANIME = {
    "heroe": ("es-VE-SebastianNeural", "+10%", "+4Hz"),
    "villano": ("es-MX-JorgeNeural", "-8%", "-12Hz"),
    "narrador": ("es-CO-GonzaloNeural", "-4%", "-5Hz"),
    "chica anime": ("es-VE-PaolaNeural", "+12%", "+8Hz"),
    "serena": ("es-CO-SalomeNeural", "-3%", "-2Hz")
}

async def _generar_pista(texto, voz, ruta, rate, pitch):
    import edge_tts
    com = edge_tts.Communicate(texto, voz, rate=rate, pitch=pitch)
    await com.save(ruta)

def _ejecutar_coro(coro):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(coro)
    finally:
        loop.close()

def _reproducir_audio(ruta):
    if shutil.which("termux-open"):
        subprocess.Popen(["termux-open", ruta], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return
    try:
        from kivy.core.audio import SoundLoader
        s = SoundLoader.load(ruta)
        if s:
            s.play()
    except Exception:
        pass
def procesar_voces_anime(texto):
    t = texto.strip()
    low = t.lower()

    m_arq = re.match(r"^(?:crea|haz|genera)\s+voz\s+(?:de\s+)?(heroe|héroe|villano|narrador|chica anime|serena)\s+(?:diciendo|que diga|:)\s*(.+)$", low)
    if m_arq:
        tipo = m_arq.group(1).replace("é", "e")
        frase = t.split(":", 1)[1].strip() if ":" in t else re.sub(r"^.*?(?:diciendo|que diga)\s+", "", t, flags=re.IGNORECASE).strip()
        voz_id, rate, pitch = ARQUETIPOS_ANIME.get(tipo, ("es-VE-PaolaNeural", "+5%", "+0Hz"))
        out_mp3 = os.path.join(CARPETA_PRODUCCION, f"Voz_{tipo.replace(' ', '_')}_{datetime.datetime.now().strftime('%H%M%S')}.mp3")
        try:
            _ejecutar_coro(_generar_pista(frase, voz_id, out_mp3, rate, pitch))
        except Exception:
            from android_nativo import hablar_android
            hablar_android(frase)
            return f"Voz '{tipo.title()}' reproducida en vivo."
        if os.path.exists(out_mp3):
            _reproducir_audio(out_mp3)
            return f"Pista vocal '{tipo.title()}' creada y guardada en Descargas/Liria_AI/Estudio_Voces_Liria."
        return "No pude sintetizar la pista en este momento."

    if any(p in low for p in ["dobla el ultimo manga", "dobla el último manga", "narra el manga", "doblaje del capitulo"]):
        rutas_busq = [
            "/sdcard/Download/Liria_AI/Mangas_Liria/**/guion_capitulo_*.txt",
            "salidas_liria/Mangas_Liria/**/guion_capitulo_*.txt"
        ]
        guiones = []
        for rb in rutas_busq:
            guiones.extend(glob.glob(rb, recursive=True))
        guiones = sorted(guiones, key=os.path.getmtime)
        if not guiones:
            return "No encontré archivos de guion en Mangas_Liria."
        with open(guiones[-1], "r", encoding="utf-8") as f:
            lineas_raw = [l.strip() for l in f.readlines() if "Viñeta" in l]
        if not lineas_raw:
            return "El guion no contiene diálogos de viñetas."
        pistas = []
        voces_turnos = [("es-VE-SebastianNeural", "+8%", "+3Hz"), ("es-MX-JorgeNeural", "+4%", "-6Hz"), ("es-VE-PaolaNeural", "+8%", "+2Hz")]
        for i, l in enumerate(lineas_raw[:12]):
            dialogo = re.sub(r"^Viñeta\s*\d+:\s*", "", l).split("(")[0].strip()
            if not dialogo:
                continue
            v_id, rt, pt = voces_turnos[i % len(voces_turnos)]
            tmp = f"tmp_liria/manga_v_{i}.mp3"
            try:
                _ejecutar_coro(_generar_pista(dialogo, v_id, tmp, rt, pt))
                if os.path.exists(tmp):
                    pistas.append(tmp)
            except Exception:
                pass

        if pistas:
            final_mp3 = os.path.join(CARPETA_PRODUCCION, f"Manga_Doblado_{datetime.datetime.now().strftime('%H%M%S')}.mp3")
            if shutil.which("ffmpeg"):
                lista = "tmp_liria/manga_dub.txt"
                with open(lista, "w") as lf:
                    for p in pistas:
                        lf.write(f"file '{os.path.abspath(p)}'\n")
                subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-c", "copy", final_mp3], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                with open(final_mp3, "wb") as out_f:
                    for p in pistas:
                        with open(p, "rb") as in_f:
                            out_f.write(in_f.read())
            for p in pistas:
                try:
                    os.remove(p)
                except Exception:
                    pass
            if os.path.exists(final_mp3):
                _reproducir_audio(final_mp3)
                return f"Capítulo de manga doblado con {len(pistas)} diálogos en Descargas/Liria_AI/Estudio_Voces_Liria."
        return "No pude generar el doblaje del manga."

    if any(p in low for p in ["ponle musica de fondo al audio", "mezcla voz con musica", "mezcla voz con música"]):
        voces = sorted(glob.glob(os.path.join(CARPETA_PRODUCCION, "*.mp3")), key=os.path.getmtime)
        musicas = sorted(
            glob.glob("/sdcard/Download/Liria_AI/Musica_Liria/*.wav") +
            glob.glob("salidas_liria/Musica_Liria/*.wav"),
            key=os.path.getmtime
        )
        if not voces or not musicas:
            return "Necesitas tener al menos una pista de voz y una melodía creada."
        if not shutil.which("ffmpeg"):
            _reproducir_audio(voces[-1])
            return "En modo APK directo reproduje tu pista vocal (la mezcla multipista requiere ffmpeg en Termux)."
        mezcla_out = os.path.join(CARPETA_PRODUCCION, f"Escena_Con_Musica_{datetime.datetime.now().strftime('%H%M%S')}.mp3")
        subprocess.run([
            "ffmpeg", "-y", "-i", voces[-1], "-stream_loop", "-1", "-i", musicas[-1],
            "-filter_complex", "[1:a]volume=0.22[bg];[0:a][bg]amix=inputs=2:duration=first:dropout_transition=2",
            mezcla_out
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if os.path.exists(mezcla_out):
            _reproducir_audio(mezcla_out)
            return "Mezcla cinematográfica completada (voz + música de fondo) en Descargas/Liria_AI/Estudio_Voces_Liria."

    return None
