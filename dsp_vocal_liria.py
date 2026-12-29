import math
import threading
import numpy as np
from kivy.utils import platform
from rutas_sistema import registrar_error_silencioso

_SAMPLE_RATE = 22050
_LOCK_AUDIO = threading.Lock()


def _generar_onda_pcm(tipo="pulso_neuronal", es_creador=False):
    sr = _SAMPLE_RATE
    if tipo == "respiracion":
        dur = 0.28
        t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
        ruido = np.random.normal(0.0, 1.0, size=t.shape).astype(np.float32)
        env = np.sin(np.pi * (t / dur)) ** 1.6
        suave = np.convolve(ruido, np.ones(18, dtype=np.float32) / 18.0, mode="same")
        onda = suave * env * 0.14
    elif tipo == "alerta":
        dur = 0.36
        t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
        f1 = 520.0 + 280.0 * np.sin(2.0 * np.pi * 9.0 * t)
        env = np.exp(-3.2 * t) * np.sin(np.pi * (t / dur))
        onda = np.sin(2.0 * np.pi * f1 * t) * env * 0.38
    elif tipo == "genesis":
        dur = 0.55
        t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
        base = 146.83 if es_creador else 220.0
        arm1 = np.sin(2.0 * np.pi * base * t)
        arm2 = 0.55 * np.sin(2.0 * np.pi * (base * 1.5) * t)
        arm3 = 0.35 * np.sin(2.0 * np.pi * (base * 2.0) * t)
        env = np.sin(np.pi * (t / dur)) ** 0.85
        onda = (arm1 + arm2 + arm3) * env * 0.32
    else:
        dur = 0.22
        t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
        freq = 310.0 + 190.0 * (t / dur)
        env = np.sin(np.pi * (t / dur)) ** 1.2
        onda = (np.sin(2.0 * np.pi * freq * t) + 0.35 * np.sin(4.0 * np.pi * freq * t)) * env * 0.24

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
            threading.Event().wait(dur_seg + 0.04)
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
