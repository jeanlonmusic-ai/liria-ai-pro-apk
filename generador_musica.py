import os
import wave
import random
import datetime
import numpy as np
from kivy.utils import platform
from rutas_sistema import ruta_datos, registrar_error_silencioso

_REPRODUCTOR_ACTIVO = None
_ULTIMA_PISTA_WAV = None

def _obtener_carpeta_musica():
    for base in ("/sdcard/Download/Liria_AI/Musica_Liria", ruta_datos("Musica_Liria")):
        try:
            os.makedirs(base, exist_ok=True)
            test_f = os.path.join(base, ".ok")
            with open(test_f, "w", encoding="utf-8") as f:
                f.write("1")
            os.remove(test_f)
            return base
        except Exception:
            continue
    fb = ruta_datos("musica")
    os.makedirs(fb, exist_ok=True)
    return fb

def _notificar_galeria_audio(ruta_archivo):
    if platform != "android" or not ruta_archivo or not os.path.exists(ruta_archivo):
        return
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        MediaScannerConnection = autoclass("android.media.MediaScannerConnection")
        ctx = PythonActivity.mActivity.getApplicationContext()
        MediaScannerConnection.scanFile(ctx, [os.path.abspath(ruta_archivo)], ["audio/wav"], None)
    except Exception:
        pass

def _aplicar_eco_espacial(izq, der, sr, retardo_ms=140, mezcla=0.25):
    retardo = int(sr * (retardo_ms / 1000.0))
    if retardo <= 0 or retardo >= len(izq):
        return izq, der
    izq_out = np.copy(izq)
    der_out = np.copy(der)
    izq_out[retardo:] += mezcla * der[:-retardo]
    der_out[retardo:] += mezcla * izq[:-retardo]
    return izq_out, der_out

def componer_melodia(estilo="cyberpunk", duracion=12):
    global _ULTIMA_PISTA_WAV
    sr = 22050
    dur = max(4, min(35, int(duracion)))
    est = str(estilo or "cyberpunk").strip().lower()
    rng = random.Random()

    if any(k in est for k in ("cyber", "synth", "electronica", "electrónica")):
        escala = [110.0, 130.81, 146.83, 164.81, 196.0, 220.0, 261.63, 329.63]
        bpm = 128
        modo = "cyber"
    elif any(k in est for k in ("epico", "épico", "anime", "batalla")):
        escala = [146.83, 164.81, 174.61, 220.0, 261.63, 293.66, 349.23, 440.0]
        bpm = 136
        modo = "epico"
    elif any(k in est for k in ("trap", "urbano", "beat", "hip")):
        escala = [98.0, 116.54, 130.81, 146.83, 174.61, 196.0, 233.08]
        bpm = 96
        modo = "urbano"
    else:
        escala = [261.63, 293.66, 329.63, 392.0, 440.0, 523.25, 587.33]
        bpm = 82
        modo = "relax"

    paso_samples = int(sr * (60.0 / bpm) / 2.0)
    total_samples = sr * dur
    canal_l = np.zeros(total_samples, dtype=np.float32)
    canal_r = np.zeros(total_samples, dtype=np.float32)

    t_paso = np.arange(paso_samples, dtype=np.float32) / sr
    ataque = np.minimum(1.0, t_paso / 0.02)
    caida = np.exp(-t_paso * (4.2 if modo in ("cyber", "epico", "urbano") else 2.5))
    envolvente = ataque * caida

    nota_bajo = escala[0]
    for idx_paso, inicio in enumerate(range(0, total_samples, paso_samples)):
        fin = min(total_samples, inicio + paso_samples)
        n = fin - inicio
        env = envolvente[:n]
        t = t_paso[:n]

        if idx_paso % 4 == 0:
            nota_bajo = rng.choice(escala[:3])
        freq_mel = rng.choice(escala[2:])
        freq_arm = freq_mel * (1.5 if modo == "epico" else 1.004)

        if modo in ("cyber", "epico"):
            mel_l = 0.50 * np.sin(2.0 * np.pi * freq_mel * t) + 0.22 * np.tanh(2.4 * np.sin(2.0 * np.pi * freq_mel * t))
            mel_r = 0.50 * np.sin(2.0 * np.pi * freq_arm * t) + 0.22 * np.tanh(2.4 * np.sin(2.0 * np.pi * freq_arm * t))
            bajo = 0.48 * np.sin(2.0 * np.pi * (nota_bajo * 0.5) * t) * np.exp(-t * 2.8)
            bombo = 0.52 * np.sin(2.0 * np.pi * (95.0 * np.exp(-t * 18.0)) * t) * np.exp(-t * 14.0) if (idx_paso % 2 == 0) else 0.0
            canal_l[inicio:fin] = (mel_l * env) + bajo + bombo
            canal_r[inicio:fin] = (mel_r * env) + bajo + bombo
        elif modo == "urbano":
            sub_808 = 0.65 * np.sin(2.0 * np.pi * (nota_bajo * 0.5 * np.exp(-t * 1.4)) * t) * np.exp(-t * 2.2) if (idx_paso % 4 in (0, 3)) else 0.0
            pluck = 0.45 * np.sin(2.0 * np.pi * freq_mel * t) * np.exp(-t * 7.5)
            hihat = 0.14 * np.random.uniform(-1.0, 1.0, n).astype(np.float32) * np.exp(-t * 35.0)
            canal_l[inicio:fin] = sub_808 + pluck + hihat
            canal_r[inicio:fin] = sub_808 + (pluck * 0.85) + (hihat * 1.1)
        else:
            mel_l = 0.58 * np.sin(2.0 * np.pi * freq_mel * t) + 0.18 * np.sin(2.0 * np.pi * (freq_mel * 1.5) * t)
            mel_r = 0.58 * np.sin(2.0 * np.pi * (freq_mel * 1.003) * t) + 0.18 * np.sin(2.0 * np.pi * (freq_mel * 2.0) * t)
            pad = 0.28 * np.sin(2.0 * np.pi * nota_bajo * t)
            canal_l[inicio:fin] = (mel_l * env) + pad
            canal_r[inicio:fin] = (mel_r * env) + pad

    canal_l, canal_r = _aplicar_eco_espacial(canal_l, canal_r, sr)

    fade_out = min(int(sr * 0.5), total_samples // 6)
    if fade_out > 0:
        rampa = np.linspace(1.0, 0.0, fade_out, dtype=np.float32)
        canal_l[-fade_out:] *= rampa
        canal_r[-fade_out:] *= rampa

    estereo = np.column_stack((canal_l, canal_r))
    pico = float(np.max(np.abs(estereo))) or 1.0
    pcm = np.int16((estereo / pico) * 26500.0)

    carpeta = _obtener_carpeta_musica()
    etiqueta_est = "".join(c for c in est if c.isalnum()) or "cyberpunk"
    ruta = os.path.join(carpeta, f"Melodia_{etiqueta_est}_{datetime.datetime.now().strftime('%H%M%S')}.wav")

    with wave.open(ruta, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

    _ULTIMA_PISTA_WAV = ruta
    _notificar_galeria_audio(ruta)
    return ruta
def detener_musica():
    global _REPRODUCTOR_ACTIVO
    if _REPRODUCTOR_ACTIVO is not None:
        try:
            _REPRODUCTOR_ACTIVO.stop()
            if hasattr(_REPRODUCTOR_ACTIVO, "release"):
                _REPRODUCTOR_ACTIVO.release()
        except Exception:
            pass
        _REPRODUCTOR_ACTIVO = None
        return True
    return False

def reproducir_wav(ruta=None):
    global _REPRODUCTOR_ACTIVO, _ULTIMA_PISTA_WAV
    target = ruta or _ULTIMA_PISTA_WAV
    if not target or not os.path.exists(target):
        return False
    _ULTIMA_PISTA_WAV = target
    detener_musica()

    try:
        from kivy.core.audio import SoundLoader
        s = SoundLoader.load(target)
        if s:
            _REPRODUCTOR_ACTIVO = s
            s.play()
            return True
    except Exception as e:
        registrar_error_silencioso("SoundLoader_wav", e)

    if platform == "android":
        try:
            from jnius import autoclass
            MediaPlayer = autoclass("android.media.MediaPlayer")
            mp = MediaPlayer()
            mp.setDataSource(os.path.abspath(target))
            mp.prepare()
            mp.start()
            _REPRODUCTOR_ACTIVO = mp
            return True
        except Exception as e:
            registrar_error_silencioso("MediaPlayer_wav", e)

    return False

def procesar_musica_liria(texto):
    low = str(texto or "").strip().lower()
    if any(p in low for p in ("detener musica", "detener música", "para la musica", "para la música", "silenciar musica")):
        ok = detener_musica()
        return "Reproducción musical detenida." if ok else "No había ninguna pista sonando en este momento."
    if any(p in low for p in ("repetir melodia", "repetir melodía", "reproducir ultima pista", "pon la musica otra vez")):
        ok = reproducir_wav()
        return f"Reproduciendo pista: {os.path.basename(_ULTIMA_PISTA_WAV)}" if ok else "Aún no has compuesto una pista en esta sesión."
    return None
