import threading
import numpy as np
from kivy.utils import platform
from rutas_sistema import registrar_error_silencioso

_SAMPLE_RATE = 22050
_LOCK_AUDIO = threading.Lock()


def _generar_onda_pcm(tipo="pulso_neuronal", es_creador=False):
    sr = _SAMPLE_RATE
    if tipo == "respiracion":
        dur = 0.24
        t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
        ruido = np.random.normal(0.0, 1.0, size=t.shape).astype(np.float32)
        env = np.sin(np.pi * (t / dur)) ** 1.8
        suave = np.convolve(ruido, np.ones(22, dtype=np.float32) / 22.0, mode="same")
        onda = suave * env * 0.11
    elif tipo == "alerta":
        dur = 0.34
        t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
        f1 = 510.0 + 240.0 * np.sin(2.0 * np.pi * 8.0 * t)
        env = np.exp(-3.0 * t) * np.sin(np.pi * (t / dur))
        onda = np.sin(2.0 * np.pi * f1 * t) * env * 0.32
    elif tipo == "genesis":
        dur = 0.50
        t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
        base = 174.61 if es_creador else 220.0
        arm1 = np.sin(2.0 * np.pi * base * t)
        arm2 = 0.50 * np.sin(2.0 * np.pi * (base * 1.5) * t)
        arm3 = 0.30 * np.sin(2.0 * np.pi * (base * 2.0) * t)
        env = np.sin(np.pi * (t / dur)) ** 0.90
        onda = (arm1 + arm2 + arm3) * env * 0.26
    else:
        dur = 0.20
        t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
        freq = 320.0 + 160.0 * (t / dur)
        env = np.sin(np.pi * (t / dur)) ** 1.3
        onda = (np.sin(2.0 * np.pi * freq * t) + 0.30 * np.sin(4.0 * np.pi * freq * t)) * env * 0.20

    pcm16 = np.clip(onda * 32767.0, -32768, 32767).astype(np.int16)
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
            threading.Event().wait(dur_seg + 0.03)
        except Exception as e:
            registrar_error_silencioso("dsp_audiotrack", e)
        finally:
            if track is not None:
                try:
                    track.stop()
                    track.release()
                except Exception:
                    pass


def emitir_gesto_vocal(tipo="pulso_neuronal", es_creador=False, asincrono=True):
    def _tarea():
        pcm = _generar_onda_pcm(tipo=tipo, es_creador=es_creador)
        _reproducir_pcm_android(pcm)

    if asincrono:
        threading.Thread(target=_tarea, daemon=True).start()
    else:
        _tarea()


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
        _aplicar_prosodia_ui(pitch, rate)
        android_nativo.hablar_android(msg)
    except Exception as e:
        registrar_error_silencioso("dsp_hablar_cuerdas", e)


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
