import os, math, wave, struct, random, datetime

CARPETA_MUSICA = "salidas_liria/Musica_Liria"
os.makedirs(CARPETA_MUSICA, exist_ok=True)

def componer_melodia(estilo="cyberpunk", duracion=8):
    sr = 22050
    notas = [220.0, 261.63, 329.63, 392.0, 440.0, 523.25] if "cyber" in estilo.lower() else [261.63, 293.66, 329.63, 392.0, 440.0]
    ruta = os.path.join(CARPETA_MUSICA, f"Melodia_{estilo}_{datetime.datetime.now().strftime('%H%M%S')}.wav")
    with wave.open(ruta, "w") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        frames = bytearray()
        total_samples = sr * duracion
        step = sr // 2
        freq = random.choice(notas)
        for i in range(total_samples):
            if i % step == 0: freq = random.choice(notas)
            env = min(1.0, (i % step) / 800.0) * min(1.0, (step - (i % step)) / 800.0)
            val = int(16000 * env * math.sin(2.0 * math.pi * freq * i / sr))
            frames.extend(struct.pack("<h", val))
        wf.writeframes(frames)
    return ruta

def reproducir_wav(ruta):
    try:
        from kivy.core.audio import SoundLoader
        s = SoundLoader.load(ruta)
        if s: s.play()
    except Exception: pass
