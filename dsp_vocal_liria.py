# -*- coding: utf-8 -*-
import os
import re
import math
import wave
import struct
import threading
import numpy as np

try:
    from rutas_sistema import obtener_ruta_escribible
except Exception:
    def obtener_ruta_escribible(nombre):
        return os.path.abspath(nombre)


FREC_MUESTREO = 22050

FORMANTES_VOCALES = {
    'a': [(820, 1.0), (1350, 0.72), (2850, 0.35)],
    'e': [(520, 1.0), (2050, 0.68), (2800, 0.38)],
    'i': [(320, 1.0), (2450, 0.65), (3200, 0.40)],
    'o': [(500, 1.0), (920, 0.70), (2750, 0.30)],
    'u': [(340, 1.0), (780, 0.65), (2650, 0.28)],
}

CONSONANTES_CONFIG = {
    's': ('fricativa', 0.065, 5800),
    'z': ('fricativa', 0.060, 5200),
    'f': ('fricativa', 0.055, 4500),
    'j': ('fricativa', 0.060, 3200),
    'r': ('vibrante', 0.055, 1600),
    'l': ('liquida', 0.050, 1400),
    'm': ('nasal', 0.055, 320),
    'n': ('nasal', 0.050, 350),
    'ñ': ('nasal', 0.060, 380),
    'p': ('oclusiva', 0.040, 900),
    't': ('oclusiva', 0.040, 1800),
    'k': ('oclusiva', 0.045, 1300),
    'c': ('oclusiva', 0.040, 1400),
    'q': ('oclusiva', 0.040, 1300),
    'b': ('sonora', 0.045, 750),
    'v': ('sonora', 0.045, 750),
    'd': ('sonora', 0.045, 1200),
    'g': ('sonora', 0.045, 1000),
}


def limpiar_texto_dsp(texto):
    if not texto:
        return ""
    txt = str(texto).lower()
    txt = txt.replace('á', 'a').replace('é', 'e').replace('í', 'i').replace('ó', 'o').replace('ú', 'u')
    txt = txt.replace('ü', 'u').replace('y', 'i').replace('ll', 'i').replace('ch', 's').replace('rr', 'r')
    txt = re.sub(r'[^a-zñ0-9\s.,!?]', ' ', txt)
    txt = re.sub(r'\s+', ' ', txt).strip()
    return txt[:280]


def generar_vocal(vocal, duracion=0.085, f0_base=215.0, inflexion=0.0):
    n = int(FREC_MUESTREO * duracion)
    if n <= 0:
        return np.zeros(1, dtype=np.float32)
    t = np.linspace(0, duracion, n, endpoint=False)
    f0 = f0_base * (1.0 + inflexion * (t / max(duracion, 1e-4)))
    fase = 2.0 * np.pi * np.cumsum(f0) / FREC_MUESTREO

    pulso = np.sin(fase) + 0.45 * np.sin(2 * fase) + 0.22 * np.sin(3 * fase)
    formantes = FORMANTES_VOCALES.get(vocal, FORMANTES_VOCALES['a'])
    senal = np.zeros_like(t)
    for freq, amp in formantes:
        senal += amp * np.sin(2.0 * np.pi * freq * t) * (0.6 + 0.4 * pulso)

    ataque = min(int(0.012 * FREC_MUESTREO), n // 3)
    caida = min(int(0.018 * FREC_MUESTREO), n // 3)
    env = np.ones(n, dtype=np.float32)
    if ataque > 0:
        env[:ataque] = np.linspace(0.0, 1.0, ataque)
    if caida > 0:
        env[-caida:] = np.linspace(1.0, 0.0, caida)
    return (senal * env * 0.45).astype(np.float32)


def generar_consonante(tipo, duracion, freq_centro):
    n = int(FREC_MUESTREO * duracion)
    if n <= 0:
        return np.zeros(1, dtype=np.float32)
    t = np.linspace(0, duracion, n, endpoint=False)
    rng = np.random.default_rng(42)

    if tipo == 'fricativa':
        ruido = rng.normal(0, 0.25, n)
        portadora = np.sin(2.0 * np.pi * freq_centro * t)
        onda = ruido * (0.5 + 0.5 * portadora) * 0.35
    elif tipo == 'vibrante':
        modulador = 0.5 + 0.5 * np.sin(2.0 * np.pi * 28.0 * t)
        onda = np.sin(2.0 * np.pi * 210.0 * t) * modulador * 0.32
    elif tipo == 'nasal' or tipo == 'liquida':
        onda = (np.sin(2.0 * np.pi * 205.0 * t) + 0.4 * np.sin(2.0 * np.pi * freq_centro * t)) * 0.30
    elif tipo == 'oclusiva':
        silencio = int(n * 0.65)
        estallido = n - silencio
        onda = np.zeros(n, dtype=np.float32)
        if estallido > 0:
            te = np.linspace(0, duracion * 0.35, estallido, endpoint=False)
            onda[silencio:] = np.sin(2.0 * np.pi * freq_centro * te) * np.exp(-te * 90) * 0.35
    else:
        onda = np.sin(2.0 * np.pi * 195.0 * t) * 0.28

    env = np.hanning(n) if n > 4 else np.ones(n)
    return (onda * env).astype(np.float32)


def sintetizar_texto_a_wav(texto, ruta_salida=None):
    limpio = limpiar_texto_dsp(texto)
    if not limpio:
        return None

    if ruta_salida is None:
        ruta_salida = obtener_ruta_escribible("liria_voz_dsp.wav")

    fragmentos = []
    f0_actual = 218.0
    largo = len(limpio)

    for idx, ch in enumerate(limpio):
        progreso = idx / max(largo, 1)
        inflexion = 0.08 if '?' in limpio else (-0.06 * progreso)

        if ch in FORMANTES_VOCALES:
            fragmentos.append(generar_vocal(ch, duracion=0.082, f0_base=f0_actual, inflexion=inflexion))
        elif ch in CONSONANTES_CONFIG:
            tipo, dur, fc = CONSONANTES_CONFIG[ch]
            fragmentos.append(generar_consonante(tipo, dur, fc))
        elif ch == ' ':
            fragmentos.append(np.zeros(int(FREC_MUESTREO * 0.045), dtype=np.float32))
        elif ch in ',;':
            fragmentos.append(np.zeros(int(FREC_MUESTREO * 0.14), dtype=np.float32))
        elif ch in '.!?':
            fragmentos.append(np.zeros(int(FREC_MUESTREO * 0.22), dtype=np.float32))

    if not fragmentos:
        return None

    audio = np.concatenate(fragmentos)
    pico = np.max(np.abs(audio))
    if pico > 0:
        audio = (audio / pico) * 0.85

    pcm = np.int16(np.clip(audio * 32767, -32768, 32767))

    os.makedirs(os.path.dirname(os.path.abspath(ruta_salida)), exist_ok=True)
    with wave.open(ruta_salida, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(FREC_MUESTREO)
        wf.writeframes(pcm.tobytes())

    return ruta_salida


def reproducir_wav_seguro(ruta_wav):
    if not ruta_wav or not os.path.exists(ruta_wav):
        return False
    try:
        import android_nativo
        if android_nativo.EN_ANDROID:
            if android_nativo.reproducir_audio_archivo(ruta_wav):
                return True
    except Exception as e:
        print(f"[DSP_VOCAL] Fallo puente nativo: {e}")

    try:
        from kivy.core.audio import SoundLoader
        sonido = SoundLoader.load(ruta_wav)
        if sonido:
            sonido.volume = 1.0
            sonido.play()
            return True
    except Exception as e:
        print(f"[DSP_VOCAL] Fallo SoundLoader: {e}")
    return False


def hablar_dsp(texto):
    def _tarea():
        try:
            ruta = sintetizar_texto_a_wav(texto)
            if ruta:
                reproducir_wav_seguro(ruta)
        except Exception as e:
            print(f"[DSP_VOCAL] Error en síntesis/reproducción: {e}")

    threading.Thread(target=_tarea, daemon=True).start()
    return True
