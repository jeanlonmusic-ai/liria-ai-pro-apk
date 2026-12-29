import os
import re
import time
import wave
import threading
import numpy as np
from kivy.utils import platform
from rutas_sistema import registrar_error_silencioso, ruta_datos

_SAMPLE_RATE = 22050
_LOCK_AUDIO = threading.Lock()
_MODO_FONADOR_FORZADO = False
_PLAYER_ACTIVO = None

# Tabla fonética del español: (F1, F2, F3, F4, sonoridad, ruido_fricativo, duracion_seg)
_FONEMAS_ES = {
    "a": (800.0, 1320.0, 2550.0, 3550.0, 1.0, 0.00, 0.088),
    "e": (500.0, 1920.0, 2600.0, 3550.0, 1.0, 0.00, 0.085),
    "i": (310.0, 2320.0, 3050.0, 3750.0, 1.0, 0.00, 0.082),
    "o": (490.0, 880.0, 2500.0, 3450.0, 1.0, 0.00, 0.088),
    "u": (330.0, 740.0, 2400.0, 3400.0, 1.0, 0.00, 0.085),
    "m": (260.0, 950.0, 2250.0, 3300.0, 0.68, 0.00, 0.068),
    "n": (280.0, 1450.0, 2450.0, 3400.0, 0.68, 0.00, 0.065),
    "ñ": (270.0, 2050.0, 2750.0, 3550.0, 0.70, 0.00, 0.075),
    "l": (350.0, 1550.0, 2650.0, 3500.0, 0.80, 0.00, 0.062),
    "r": (420.0, 1450.0, 2400.0, 3400.0, 0.78, 0.04, 0.050),
    "rr": (430.0, 1480.0, 2420.0, 3400.0, 0.80, 0.07, 0.082),
    "s": (400.0, 1800.0, 4600.0, 6200.0, 0.00, 0.50, 0.072),
    "z": (400.0, 1800.0, 4600.0, 6200.0, 0.00, 0.46, 0.070),
    "f": (380.0, 1300.0, 3800.0, 5400.0, 0.00, 0.35, 0.068),
    "j": (550.0, 1600.0, 3100.0, 4500.0, 0.00, 0.44, 0.070),
    "ch": (350.0, 2100.0, 3600.0, 5200.0, 0.00, 0.48, 0.076),
    "p": (250.0, 900.0, 2200.0, 3200.0, 0.00, 0.20, 0.045),
    "t": (300.0, 1700.0, 2700.0, 3600.0, 0.00, 0.22, 0.045),
    "k": (320.0, 1350.0, 2450.0, 3400.0, 0.00, 0.22, 0.048),
    "b": (260.0, 950.0, 2250.0, 3250.0, 0.60, 0.06, 0.052),
    "d": (300.0, 1650.0, 2600.0, 3500.0, 0.60, 0.06, 0.052),
    "g": (310.0, 1300.0, 2400.0, 3350.0, 0.60, 0.06, 0.052),
    "y": (320.0, 2200.0, 2950.0, 3700.0, 0.82, 0.03, 0.065),
    "ll": (320.0, 2200.0, 2950.0, 3700.0, 0.82, 0.03, 0.065),
    " ": (400.0, 1400.0, 2500.0, 3500.0, 0.00, 0.00, 0.060),
    ",": (400.0, 1400.0, 2500.0, 3500.0, 0.00, 0.00, 0.150),
    ".": (400.0, 1400.0, 2500.0, 3500.0, 0.00, 0.00, 0.220),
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

def _resonador_dinamico(senal, freqs_arr, ancho_banda, sr=_SAMPLE_RATE):
    """Resonador IIR variante en el tiempo para transición suave (coarticulación) de formantes."""
    n = len(senal)
    if n == 0:
        return senal
    r = float(np.exp(-np.pi * ancho_banda / sr))
    a2 = r * r
    thetas = 2.0 * np.pi * np.clip(freqs_arr, 50.0, sr * 0.45) / sr
    a1_arr = (-2.0 * r * np.cos(thetas)).tolist()
    gan_arr = ((1.0 - r) * np.sin(thetas)).tolist()

    x_arr = senal.tolist()
    y_out = [0.0] * n
    y1 = 0.0
    y2 = 0.0
    for idx in range(n):
        y0 = gan_arr[idx] * x_arr[idx] - a1_arr[idx] * y1 - a2 * y2
        y_out[idx] = y0
        y2 = y1
        y1 = y0
    return np.asarray(y_out, dtype=np.float32)
def sintetizar_aparato_fonador(texto, f0_base=218.0, velocidad=1.02):
    secuencia = _texto_a_secuencia_fonemas(texto)
    if not secuencia:
        return b""

    sr = _SAMPLE_RATE
    total_pasos = max(1, len(secuencia))

    # Construir trayectorias continuas de formantes y excitación (coarticulación entre sílabas)
    f1_lista, f2_lista, f3_lista, f4_lista = [], [], [], []
    son_lista, fric_lista = [], []

    for idx, (f1, f2, f3, f4, sonoridad, friccion, dur_base) in enumerate(secuencia):
        dur = max(0.035, dur_base / max(0.65, min(1.5, velocidad)))
        n = int(sr * dur)
        if n <= 8:
            continue

        # Transición suave (35% inicial) desde el fonema anterior hacia el objetivo actual
        prev = secuencia[idx - 1] if idx > 0 else secuencia[idx]
        n_trans = min(n // 2, int(sr * 0.025))
        n_fijo = n - n_trans

        def _curva(v_ini, v_fin):
            if n_trans > 1:
                c1 = np.linspace(v_ini, v_fin, n_trans, endpoint=False, dtype=np.float32)
                c2 = np.full(n_fijo, v_fin, dtype=np.float32)
                return np.concatenate([c1, c2])
            return np.full(n, v_fin, dtype=np.float32)

        f1_lista.append(_curva(prev[0], f1))
        f2_lista.append(_curva(prev[1], f2))
        f3_lista.append(_curva(prev[2], f3))
        f4_lista.append(_curva(prev[3], f4))
        son_lista.append(_curva(prev[4], sonoridad))
        fric_lista.append(_curva(prev[5], friccion))

    if not f1_lista:
        return b""

    f1_arr = np.concatenate(f1_lista)
    f2_arr = np.concatenate(f2_lista)
    f3_arr = np.concatenate(f3_lista)
    f4_arr = np.concatenate(f4_lista)
    son_arr = np.concatenate(son_lista)
    fric_arr = np.concatenate(fric_lista)

    n_total = len(f1_arr)
    t = np.linspace(0.0, n_total / float(sr), n_total, endpoint=False, dtype=np.float32)
    progreso = np.linspace(0.0, 1.0, n_total, dtype=np.float32)

    # Entonación femenina con cadencia natural y micro-vibrato orgánico
    f0 = f0_base * (1.05 - 0.14 * (progreso ** 1.35)) * (1.0 + 0.007 * np.sin(2.0 * np.pi * 5.2 * t))
    fase = np.cumsum(f0 / sr)
    ciclo = fase - np.floor(fase)

    glotis = np.where(
        ciclo < 0.42,
        np.sin(np.pi * (ciclo / 0.42)) ** 1.65,
        -0.16 * np.sin(np.pi * ((ciclo - 0.42) / 0.58)),
    )
    aire_ruido = np.random.normal(0.0, 1.0, size=n_total).astype(np.float32)
    excitacion = (son_arr * glotis) + (fric_arr * 0.42 * aire_ruido)

    r1 = _resonador_dinamico(excitacion, f1_arr, 82.0, sr) * 1.00
    r2 = _resonador_dinamico(excitacion, f2_arr, 112.0, sr) * 0.68
    r3 = _resonador_dinamico(excitacion, f3_arr, 148.0, sr) * 0.34
    r4 = _resonador_dinamico(excitacion, f4_arr, 205.0, sr) * 0.16

    voz_completa = r1 + r2 + r3 + r4
    # Filtro suave de radiación labial (realza claridad de la voz)
    voz_completa = np.diff(voz_completa, prepend=voz_completa[0]) * 0.65 + voz_completa * 0.35

    pico = float(np.max(np.abs(voz_completa)))
    if pico > 1e-6:
        voz_completa = (voz_completa / pico) * 0.85

    pcm16 = np.clip(voz_completa * 32767.0, -32768, 32767).astype(np.int16)
    return pcm16.tobytes()

def _reproducir_pcm_android(bytes_pcm):
    global _PLAYER_ACTIVO
    if platform != "android" or not bytes_pcm:
        return
    with _LOCK_AUDIO:
        ruta_wav = ruta_datos("liria_fonador_tmp.wav")
        try:
            with wave.open(ruta_wav, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(_SAMPLE_RATE)
                wf.writeframes(bytes_pcm)

            from jnius import autoclass
            MediaPlayer = autoclass("android.media.MediaPlayer")
            AudioManager = autoclass("android.media.AudioManager")

            if _PLAYER_ACTIVO is not None:
                try:
                    _PLAYER_ACTIVO.stop()
                    _PLAYER_ACTIVO.release()
                except Exception:
                    pass
                _PLAYER_ACTIVO = None

            mp = MediaPlayer()
            mp.setAudioStreamType(AudioManager.STREAM_MUSIC)
            mp.setDataSource(os.path.abspath(ruta_wav))
            mp.prepare()
            mp.setVolume(1.0, 1.0)
            mp.start()
            _PLAYER_ACTIVO = mp

            dur_seg = len(bytes_pcm) / (2.0 * _SAMPLE_RATE)
            time.sleep(dur_seg + 0.15)
        except Exception as e:
            registrar_error_silencioso("dsp_mediaplayer_fonador", e)
def hablar_con_aparato_fonador(texto, es_creador=False, asincrono=True):
    f0 = 214.0 if es_creador else 224.0
    def _tarea():
        pcm = sintetizar_aparato_fonador(texto, f0_base=f0, velocidad=1.03)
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
