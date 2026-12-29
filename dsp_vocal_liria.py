import re
import threading
import numpy as np
from kivy.utils import platform
from rutas_sistema import registrar_error_silencioso

_SAMPLE_RATE = 22050
_LOCK_AUDIO = threading.Lock()
_MODO_FONADOR_FORZADO = False

# Tabla fonética del español: (F1, F2, F3, F4, sonoridad, ruido_fricativo, duracion_seg)
_FONEMAS_ES = {
    "a": (800.0, 1320.0, 2550.0, 3550.0, 1.0, 0.00, 0.085),
    "e": (500.0, 1920.0, 2600.0, 3550.0, 1.0, 0.00, 0.082),
    "i": (310.0, 2320.0, 3050.0, 3750.0, 1.0, 0.00, 0.080),
    "o": (490.0, 880.0, 2500.0, 3450.0, 1.0, 0.00, 0.085),
    "u": (330.0, 740.0, 2400.0, 3400.0, 1.0, 0.00, 0.082),
    "m": (260.0, 950.0, 2250.0, 3300.0, 0.65, 0.00, 0.068),
    "n": (280.0, 1450.0, 2450.0, 3400.0, 0.65, 0.00, 0.065),
    "ñ": (270.0, 2050.0, 2750.0, 3550.0, 0.68, 0.00, 0.075),
    "l": (350.0, 1550.0, 2650.0, 3500.0, 0.78, 0.00, 0.062),
    "r": (420.0, 1450.0, 2400.0, 3400.0, 0.75, 0.05, 0.052),
    "rr": (430.0, 1480.0, 2420.0, 3400.0, 0.78, 0.08, 0.085),
    "s": (400.0, 1800.0, 4600.0, 6200.0, 0.00, 0.55, 0.075),
    "z": (400.0, 1800.0, 4600.0, 6200.0, 0.00, 0.50, 0.072),
    "f": (380.0, 1300.0, 3800.0, 5400.0, 0.00, 0.38, 0.070),
    "j": (550.0, 1600.0, 3100.0, 4500.0, 0.00, 0.48, 0.072),
    "ch": (350.0, 2100.0, 3600.0, 5200.0, 0.00, 0.52, 0.078),
    "p": (250.0, 900.0, 2200.0, 3200.0, 0.00, 0.22, 0.048),
    "t": (300.0, 1700.0, 2700.0, 3600.0, 0.00, 0.25, 0.048),
    "k": (320.0, 1350.0, 2450.0, 3400.0, 0.00, 0.25, 0.050),
    "b": (260.0, 950.0, 2250.0, 3250.0, 0.55, 0.08, 0.055),
    "d": (300.0, 1650.0, 2600.0, 3500.0, 0.55, 0.08, 0.055),
    "g": (310.0, 1300.0, 2400.0, 3350.0, 0.55, 0.08, 0.055),
    "y": (320.0, 2200.0, 2950.0, 3700.0, 0.80, 0.04, 0.065),
    "ll": (320.0, 2200.0, 2950.0, 3700.0, 0.80, 0.04, 0.065),
    " ": (400.0, 1400.0, 2500.0, 3500.0, 0.00, 0.00, 0.065),
    ",": (400.0, 1400.0, 2500.0, 3500.0, 0.00, 0.00, 0.160),
    ".": (400.0, 1400.0, 2500.0, 3500.0, 0.00, 0.00, 0.240),
}
def _texto_a_secuencia_fonemas(texto):
    t = str(texto or "").lower()
    reemplazos_acento = {"á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u", "ü": "u"}
    for k, v in reemplazos_acento.items():
        t = t.replace(k, v)

    t = re.sub(r"\[/?[a-zA-Z0-9=#_]+\]", "", t)
    t = re.sub(r"https?://\S+", "", t)
    t = t.replace("v", "b").replace("w", "u").replace("h", "")
    t = re.sub(r"c([ei])", r"s\1", t)
    t = t.replace("c", "k").replace("qu", "k").replace("q", "k")
    t = re.sub(r"g([ei])", r"j\1", t)
    t = t.replace("gu", "g").replace("x", "ks")
    t = re.sub(r"[^a-zñ\s,.!?]", " ", t)
    t = t.replace("!", ".").replace("?", ".")
    t = re.sub(r"\s+", " ", t).strip()[:220]

    secuencia = []
    i = 0
    while i < len(t):
        par = t[i : i + 2]
        if par in ("ch", "ll", "rr"):
            secuencia.append(_FONEMAS_ES[par])
            i += 2
            continue
        ch = t[i]
        if ch in _FONEMAS_ES:
            secuencia.append(_FONEMAS_ES[ch])
        i += 1
    return secuencia

def _resonador_formante(senal, freq, ancho_banda, sr=_SAMPLE_RATE):
    if freq <= 40.0 or freq >= sr * 0.45:
        return senal
    r = float(np.exp(-np.pi * ancho_banda / sr))
    theta = float(2.0 * np.pi * freq / sr)
    a1 = -2.0 * r * np.cos(theta)
    a2 = r * r
    ganancia = (1.0 - r) * np.sin(theta)

    # Filtro IIR de segundo orden implementado por bloques cortos para máxima velocidad en Android
    n = len(senal)
    salida = np.zeros(n, dtype=np.float32)
    y1 = 0.0
    y2 = 0.0
    x_arr = senal.tolist()
    y_out = [0.0] * n
    for idx in range(n):
        y0 = ganancia * x_arr[idx] - a1 * y1 - a2 * y2
        y_out[idx] = y0
        y2 = y1
        y1 = y0
    salida[:] = y_out
    return salida
def sintetizar_aparato_fonador(texto, f0_base=215.0, velocidad=1.0):
    secuencia = _texto_a_secuencia_fonemas(texto)
    if not secuencia:
        return b""

    sr = _SAMPLE_RATE
    segmentos = []
    total_pasos = max(1, len(secuencia))

    for idx, (f1, f2, f3, f4, sonoridad, friccion, dur_base) in enumerate(secuencia):
        dur = max(0.035, dur_base / max(0.65, min(1.5, velocidad)))
        n = int(sr * dur)
        if n <= 8:
            continue

        t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
        progreso = idx / float(total_pasos)
        # Entonación natural femenina con ligero descenso al final de la frase
        f0 = f0_base * (1.04 - 0.14 * (progreso ** 1.4))
        vibrato = 1.0 + 0.008 * np.sin(2.0 * np.pi * 5.5 * t)
        fase = np.cumsum((f0 * vibrato) / sr)
        ciclo = fase - np.floor(fase)

        # Pulso glotal suave (cuerdas vocales)
        glotis = np.where(ciclo < 0.42, np.sin(np.pi * (ciclo / 0.42)) ** 1.6, -0.18 * np.sin(np.pi * ((ciclo - 0.42) / 0.58)))
        aire_ruido = np.random.normal(0.0, 1.0, size=n).astype(np.float32)

        excitacion = (sonoridad * glotis) + (friccion * 0.45 * aire_ruido)
        if sonoridad == 0.0 and friccion == 0.0:
            segmentos.append(np.zeros(n, dtype=np.float32))
            continue

        # Tracto vocal: resonadores de formantes en paralelo ponderados
        r1 = _resonador_formante(excitacion, f1, 85.0, sr) * 1.00
        r2 = _resonador_formante(excitacion, f2, 115.0, sr) * 0.68
        r3 = _resonador_formante(excitacion, f3, 150.0, sr) * 0.35
        r4 = _resonador_formante(excitacion, f4, 210.0, sr) * 0.18

        onda = r1 + r2 + r3 + r4
        # Envolvente de respiración por fonema para evitar clics entre sílabas
        fade = min(n // 4, int(sr * 0.012))
        if fade > 1:
            env = np.ones(n, dtype=np.float32)
            env[:fade] = np.linspace(0.0, 1.0, fade, dtype=np.float32)
            env[-fade:] = np.linspace(1.0, 0.0, fade, dtype=np.float32)
            onda = onda * env

        segmentos.append(onda)

    if not segmentos:
        return b""

    voz_completa = np.concatenate(segmentos)
    pico = float(np.max(np.abs(voz_completa)))
    if pico > 1e-6:
        voz_completa = (voz_completa / pico) * 0.78

    pcm16 = np.clip(voz_completa * 32767.0, -32768, 32767).astype(np.int16)
    return pcm16.tobytes()

def _reproducir_pcm_android(bytes_pcm):
    if platform != "android" or not bytes_pcm:
        return
    with _LOCK_AUDIO:
        track = None
        try:
            from jnius import autoclass
            AudioTrack = autoclass("android.media.AudioTrack")
            AudioManager = autoclass("android.media.AudioManager")
            AudioFormat = autoclass("android.media.AudioFormat")

            canal = AudioFormat.CHANNEL_OUT_MONO
            codif = AudioFormat.ENCODING_PCM_16BIT
            min_buf = AudioTrack.getMinBufferSize(_SAMPLE_RATE, canal, codif)
            buf_size = max(int(min_buf), len(bytes_pcm))

            track = AudioTrack(
                AudioManager.STREAM_MUSIC,
                _SAMPLE_RATE,
                canal,
                codif,
                buf_size,
                AudioTrack.MODE_STATIC,
            )
            track.write(bytes_pcm, 0, len(bytes_pcm))
            track.play()
            dur_seg = len(bytes_pcm) / (2.0 * _SAMPLE_RATE)
            threading.Event().wait(dur_seg + 0.04)
        except Exception as e:
            registrar_error_silencioso("dsp_audiotrack_fonador", e)
        finally:
            if track is not None:
                try:
                    track.stop()
                    track.release()
                except Exception:
                    pass
def hablar_con_aparato_fonador(texto, es_creador=False, asincrono=True):
    f0 = 212.0 if es_creador else 224.0
    def _tarea():
        pcm = sintetizar_aparato_fonador(texto, f0_base=f0, velocidad=1.02)
        _reproducir_pcm_android(pcm)

    if asincrono:
        threading.Thread(target=_tarea, daemon=True).start()
    else:
        _tarea()

def alternar_modo_fonador(activar=None):
    global _MODO_FONADOR_FORZADO
    if activar is None:
        _MODO_FONADOR_FORZADO = not _MODO_FONADOR_FORZADO
    else:
        _MODO_FONADOR_FORZADO = bool(activar)
    return _MODO_FONADOR_FORZADO

def calcular_prosodia_vocal(texto, es_creador=False):
    t = str(texto or "").lower()
    if any(p in t for p in ("alerta", "denegado", "intruso", "bloqueo", "peligro", "batería", "bateria", "calor")):
        return 0.94, 0.96, "alerta"
    if any(p in t for p in ("respira", "cansado", "tranquilo", "madrugada", "descansar", "estoy aquí contigo")):
        return 1.00, 0.92, "respiracion"
    if any(p in t for p in ("arquitecto", "génesis", "genesis", "conciencia", "despierta", "recuerdos")):
        return 1.04, 0.98, "genesis"
    if any(p in t for p in ("brutal", "genial", "logramos", "excelente", "felicidades", "buenos días", "buenos dias")):
        return 1.13, 1.06, "pulso_neuronal"
    if not es_creador:
        return 1.06, 1.02, "respiracion"
    return 1.05, 0.99, "respiracion"

def _aplicar_prosodia_ui(pitch, rate):
    if platform != "android":
        return
    try:
        import android_nativo
        from android.runnable import run_on_ui_thread

        @run_on_ui_thread
        def _ajustar():
            tts = getattr(android_nativo, "_tts_engine", None)
            if tts is not None and getattr(android_nativo, "_tts_listo", False):
                try:
                    tts.setPitch(float(pitch))
                    tts.setSpeechRate(float(rate))
                except Exception:
                    pass

        _ajustar()
    except Exception:
        pass

def hablar_con_cuerdas_vocales(texto, es_creador=False, con_gesto=False):
    msg = str(texto or "").strip()
    if not msg:
        return
    pitch, rate, _ = calcular_prosodia_vocal(msg, es_creador=es_creador)
    try:
        import android_nativo
        tts_listo = bool(getattr(android_nativo, "_tts_listo", False))
        if _MODO_FONADOR_FORZADO or not tts_listo:
            hablar_con_aparato_fonador(msg, es_creador=es_creador, asincrono=True)
            if not tts_listo:
                android_nativo.inicializar_tts_android()
            return
        _aplicar_prosodia_ui(pitch, rate)
        android_nativo.hablar_android(msg)
    except Exception as e:
        registrar_error_silencioso("dsp_hablar_cuerdas", e)
        hablar_con_aparato_fonador(msg, es_creador=es_creador, asincrono=True)

def extraer_espectro_vocal(muestras_pcm16):
    arr = np.asarray(muestras_pcm16, dtype=np.float32)
    if arr.size < 512:
        return np.zeros(16, dtype=np.float32)
    arr = arr - np.mean(arr)
    ventana = np.hanning(arr.size).astype(np.float32)
    espectro = np.abs(np.fft.rfft(arr * ventana))
    bandas = np.array_split(espectro[: min(len(espectro), 2048)], 16)
    perfil = np.array([float(np.mean(b)) if len(b) > 0 else 0.0 for b in bandas], dtype=np.float32)
    norm = float(np.linalg.norm(perfil))
    return (perfil / norm) if norm > 1e-6 else perfil

def comparar_huella_vocal(perfil_a, perfil_b):
    va = np.asarray(perfil_a, dtype=np.float32)
    vb = np.asarray(perfil_b, dtype=np.float32)
    if va.shape != vb.shape or np.linalg.norm(va) < 1e-6 or np.linalg.norm(vb) < 1e-6:
        return 0.0
    sim = float(np.dot(va, vb) / (np.linalg.norm(va) * np.linalg.norm(vb)))
    return round(max(0.0, min(100.0, sim * 100.0)), 1)
