import os
import re
import urllib.parse
from kivy.utils import platform

_tts_engine = None
_tts_listo = False
_tts_cola = []
_tts_listener_ref = None
_voz_callback_activo = None

def _registrar_error_nativo(origen, err):
    try:
        from rutas_sistema import registrar_error_silencioso
        registrar_error_silencioso(origen, err)
    except Exception:
        pass

def _obtener_contexto_android():
    if platform != "android":
        return None, None
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        act = PythonActivity.mActivity
        if act is not None:
            return act, act.getApplicationContext()
    except Exception:
        pass
    try:
        from jnius import autoclass
        PythonService = autoclass("org.kivy.android.PythonService")
        srv = PythonService.mService
        if srv is not None:
            return None, srv.getApplicationContext()
    except Exception:
        pass
    return None, None

def _gestionar_foco_audio(ctx, solicitar=True):
    if ctx is None:
        return
    try:
        from jnius import autoclass
        Context = autoclass("android.content.Context")
        AudioManager = autoclass("android.media.AudioManager")
        am = ctx.getSystemService(Context.AUDIO_SERVICE)
        if am is None:
            return
        if solicitar:
            am.requestAudioFocus(
                None,
                AudioManager.STREAM_MUSIC,
                AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK,
            )
        else:
            am.abandonAudioFocus(None)
    except Exception:
        pass

def _detectar_modo_emocional(texto):
    low = str(texto or "").lower()
    if any(w in low for w in ("alerta", "aviso", "cuidado", "batería", "bateria", "error", "peligro", "calor")):
        return "alerta"
    if any(w in low for w in ("excelente", "listo", "éxito", "exito", "logrado", "genial", "buenos días", "buenos dias")):
        return "entusiasta"
    return "normal"

def _limpiar_texto_voz(texto):
    t = str(texto or "")
    for pref in ("IMG_MANGA::", "IMG_BIZ::", "RECIBO_PNG::"):
        if t.startswith(pref):
            partes = t.split("::", 2)
            t = partes[2] if len(partes) == 3 else ""
            break
    t = re.sub(r"\[/?[a-zA-Z0-9=#_]+\]", "", t)
    t = re.sub(r"https?://\S+", "", t)
    t = re.sub(r"/sdcard/\S+|/storage/\S+", "", t)
    reemplazos = (
        ("Bs.", "bolívares"),
        ("USD", "dólares"),
        ("EUR", "euros"),
        ("$", " dólares "),
        ("€", " euros "),
        ("%", " por ciento"),
        ("°C", " grados"),
        ("BCV", "B C V"),
        ("APK", "A P K"),
        ("RAM", "ram"),
        ("Wi-Fi", "waifai"),
        ("MB", "megas"),
        ("GB", "gigas"),
        ("->", " igual a "),
        ("•", "."),
    )
    for k, v in reemplazos:
        t = t.replace(k, v)
    t = re.sub(r"[^\w\sáéíóúÁÉÍÓÚñÑüÜ.,!?¡¿:;()-]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t[:620]

def _dividir_en_frases_voz(texto_limpio):
    partes = re.split(r"(?<=[.!?])\s+", texto_limpio)
    bloques = []
    actual = ""
    for p in partes:
        p_s = p.strip()
        if not p_s:
            continue
        if len(actual) + len(p_s) <= 235:
            actual = f"{actual} {p_s}".strip()
        else:
            if actual:
                bloques.append(actual)
            actual = p_s[:235]
    if actual:
        bloques.append(actual)
    return bloques[:3]

def ajustar_expresion_voz(modo="normal"):
    if platform != "android" or _tts_engine is None or not _tts_listo:
        return
    try:
        if modo == "alerta":
            _tts_engine.setPitch(0.98)
            _tts_engine.setSpeechRate(0.95)
        elif modo == "entusiasta":
            _tts_engine.setPitch(1.13)
            _tts_engine.setSpeechRate(1.07)
        else:
            _tts_engine.setPitch(1.08)
            _tts_engine.setSpeechRate(1.04)
    except Exception:
        pass

def _seleccionar_mejor_voz_espanol(tts):
    try:
        from jnius import autoclass
        Locale = autoclass("java.util.Locale")
        for pais in ("VE", "US", "ES", "MX"):
            if tts.setLanguage(Locale("es", pais)) >= 0:
                break
        voces = tts.getVoices()
        if voces is not None:
            it = voces.iterator()
            mejor_voz = None
            mejor_puntaje = -1
            while it.hasNext():
                v = it.next()
                loc = v.getLocale()
                if loc is not None and str(loc.getLanguage()).lower() == "es":
                    nombre_v = str(v.getName()).lower()
                    puntaje = 10 if not v.isNetworkConnectionRequired() else 5
                    if any(k in nombre_v for k in ("female", "es-us", "es-es", "network", "neural", "sfg", "tpd")):
                        puntaje += 5
                    if puntaje > mejor_puntaje:
                        mejor_puntaje = puntaje
                        mejor_voz = v
            if mejor_voz is not None:
                tts.setVoice(mejor_voz)
    except Exception as e:
        _registrar_error_nativo("seleccionar_voz", e)

def reiniciar_tts_android():
    global _tts_engine, _tts_listo
    try:
        if _tts_engine is not None:
            _tts_engine.shutdown()
    except Exception:
        pass
    _tts_engine = None
    _tts_listo = False
    inicializar_tts_android()

if platform == "android":
    try:
        from jnius import PythonJavaClass, java_method

        class _TTSInitListener(PythonJavaClass):
            __javainterfaces__ = ["android/speech/tts/TextToSpeech$OnInitListener"]
            __javacontext__ = "app"

            @java_method("(I)V")
            def onInit(self, status):
                global _tts_listo, _tts_engine, _tts_cola
                if status == 0 and _tts_engine is not None:
                    _seleccionar_mejor_voz_espanol(_tts_engine)
                    try:
                        _tts_engine.setPitch(1.08)
                        _tts_engine.setSpeechRate(1.04)
                    except Exception:
                        pass
                    _tts_listo = True
                    pendientes = list(_tts_cola[-2:])
                    _tts_cola.clear()
                    for msg in pendientes:
                        _hablar_ahora(msg)
                else:
                    _registrar_error_nativo("tts_onInit", f"Fallo TTS status={status}")
    except Exception as e:
        _registrar_error_nativo("clase_TTSInitListener", e)

def inicializar_tts_android():
    global _tts_engine, _tts_listener_ref
    if platform != "android" or _tts_engine is not None:
        return
    _, ctx = _obtener_contexto_android()
    if ctx is None:
        return
    try:
        from jnius import autoclass
        from android.runnable import run_on_ui_thread
        TextToSpeech = autoclass("android.speech.tts.TextToSpeech")

        @run_on_ui_thread
        def _crear_tts():
            global _tts_engine, _tts_listener_ref
            try:
                _tts_listener_ref = _TTSInitListener()
                _tts_engine = TextToSpeech(ctx, _tts_listener_ref)
            except Exception as e:
                _registrar_error_nativo("crear_tts", e)

        _crear_tts()
    except Exception as e:
        _registrar_error_nativo("inicializar_tts_android", e)
