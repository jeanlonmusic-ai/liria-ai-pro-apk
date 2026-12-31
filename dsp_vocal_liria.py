# -*- coding: utf-8 -*-
import os
import re
import math
import wave
import array
import random
import threading

try:
    from rutas_sistema import obtener_ruta_escribible
except Exception:
    def obtener_ruta_escribible(nombre):
        return os.path.abspath(nombre)

FREC_MUESTREO = 22050

FORMANTES_VOCALES = {
    'a': [(820.0, 1.0), (1350.0, 0.72), (2850.0, 0.35)],
    'e': [(520.0, 1.0), (2050.0, 0.68), (2800.0, 0.38)],
    'i': [(320.0, 1.0), (2450.0, 0.65), (3200.0, 0.40)],
    'o': [(500.0, 1.0), (920.0, 0.70), (2750.0, 0.30)],
    'u': [(340.0, 1.0), (780.0, 0.65), (2650.0, 0.28)],
}

CONSONANTES_CONFIG = {
    's': ('fricativa', 0.065, 5800.0),
    'z': ('fricativa', 0.060, 5200.0),
    'f': ('fricativa', 0.055, 4500.0),
    'j': ('fricativa', 0.060, 3200.0),
    'r': ('vibrante', 0.055, 1600.0),
    'l': ('liquida', 0.050, 1400.0),
    'm': ('nasal', 0.055, 320.0),
    'n': ('nasal', 0.050, 350.0),
    'ñ': ('nasal', 0.060, 380.0),
    'p': ('oclusiva', 0.040, 900.0),
    't': ('oclusiva', 0.040, 1800.0),
    'k': ('oclusiva', 0.045, 1300.0),
    'c': ('oclusiva', 0.040, 1400.0),
    'q': ('oclusiva', 0.040, 1300.0),
    'b': ('sonora', 0.045, 750.0),
    'v': ('sonora', 0.045, 750.0),
    'd': ('sonora', 0.045, 1200.0),
    'g': ('sonora', 0.045, 1000.0),
}

def limpiar_texto_dsp(texto):
    if not texto:
        return ""
    txt = str(texto).lower()
    txt = txt.replace('á', 'a').replace('é', 'e').replace('í', 'i').replace('ó', 'o').replace('ú', 'u')
    txt = txt.replace('ü', 'u').replace('y', 'i').replace('ll', 'i').replace('ch', 's').replace('rr', 'r')
    txt = re.sub(r'[^a-zñ0-9\s.,!?]', ' ', txt)
    txt = re.sub(r'\s+', ' ', txt).strip()
    return txt[:260]

def generar_vocal(vocal, duracion=0.082, f0_base=215.0, inflexion=0.0):
    n = int(FREC_MUESTREO * duracion)
    if n <= 0:
        return [0.0]
    formantes = FORMANTES_VOCALES.get(vocal, FORMANTES_VOCALES['a'])
    ataque = max(1, min(int(0.012 * FREC_MUESTREO), n // 3))
    caida = max(1, min(int(0.018 * FREC_MUESTREO), n // 3))
    fase = 0.0
    dos_pi = 2.0 * math.pi
    salida = [0.0] * n

    for idx in range(n):
        t = idx / float(FREC_MUESTREO)
        progreso = idx / float(n)
        f0 = f0_base * (1.0 + inflexion * progreso)
        fase += dos_pi * f0 / float(FREC_MUESTREO)
        pulso = math.sin(fase) + 0.45 * math.sin(2.0 * fase) + 0.22 * math.sin(3.0 * fase)

        val = 0.0
        for freq, amp in formantes:
            val += amp * math.sin(dos_pi * freq * t) * (0.6 + 0.4 * pulso)

        if idx < ataque:
            env = idx / float(ataque)
        elif idx >= n - caida:
            env = (n - idx) / float(caida)
        else:
            env = 1.0

        salida[idx] = val * env * 0.45
    return salida

def generar_consonante(tipo, duracion, freq_centro):
    n = int(FREC_MUESTREO * duracion)
    if n <= 0:
        return [0.0]
    dos_pi = 2.0 * math.pi
    rng = random.Random(42)
    salida = [0.0] * n
    silencio = int(n * 0.65)

    for idx in range(n):
        t = idx / float(FREC_MUESTREO)
        if tipo == 'fricativa':
            ruido = rng.uniform(-0.4, 0.4)
            portadora = math.sin(dos_pi * freq_centro * t)
            onda = ruido * (0.5 + 0.5 * portadora) * 0.35
        elif tipo == 'vibrante':
            modulador = 0.5 + 0.5 * math.sin(dos_pi * 28.0 * t)
            onda = math.sin(dos_pi * 210.0 * t) * modulador * 0.32
        elif tipo in ('nasal', 'liquida'):
            onda = (math.sin(dos_pi * 205.0 * t) + 0.4 * math.sin(dos_pi * freq_centro * t)) * 0.30
        elif tipo == 'oclusiva':
            if idx < silencio:
                onda = 0.0
            else:
                te = (idx - silencio) / float(FREC_MUESTREO)
                onda = math.sin(dos_pi * freq_centro * te) * math.exp(-te * 90.0) * 0.35
        else:
            onda = math.sin(dos_pi * 195.0 * t) * 0.28

        env = 0.5 * (1.0 - math.cos(dos_pi * idx / float(max(n - 1, 1))))
        salida[idx] = onda * env
    return salida

def sintetizar_texto_a_wav(texto, ruta_salida=None):
    limpio = limpiar_texto_dsp(texto)
    if not limpio:
        return None

    if ruta_salida is None:
        ruta_salida = obtener_ruta_escribible("liria_voz_dsp.wav")

    muestras = []
    f0_actual = 218.0
    largo = max(len(limpio), 1)
    es_pregunta = ('?' in limpio)

    for idx, ch in enumerate(limpio):
        progreso = idx / float(largo)
        inflexion = 0.08 if es_pregunta else (-0.06 * progreso)

        if ch in FORMANTES_VOCALES:
            muestras.extend(generar_vocal(ch, duracion=0.082, f0_base=f0_actual, inflexion=inflexion))
        elif ch in CONSONANTES_CONFIG:
            tipo, dur, fc = CONSONANTES_CONFIG[ch]
            muestras.extend(generar_consonante(tipo, dur, fc))
        elif ch == ' ':
            muestras.extend([0.0] * int(FREC_MUESTREO * 0.045))
        elif ch in ',;':
            muestras.extend([0.0] * int(FREC_MUESTREO * 0.14))
        elif ch in '.!?':
            muestras.extend([0.0] * int(FREC_MUESTREO * 0.22))

    if not muestras:
        return None

    pico = max(abs(m) for m in muestras)
    escala = (0.85 * 32767.0 / pico) if pico > 0 else 0.0

    pcm = array.array('h')
    for m in muestras:
        val = int(max(-32768, min(32767, m * escala)))
        pcm.append(val)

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
