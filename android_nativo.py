import os
import re
from kivy.utils import platform

_tts_engine = None
_tts_listo = False
_tts_cola = []
_tts_listener_ref = None
_voz_callback_activo = None

def _registrar_error_nativo(origen, err):
    try:
        from rutas_sistema import registrar_error_interno
        registrar_error_interno(origen, str(err))
    except Exception:
        pass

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
    t = re.sub(r"[^\w\sáéíóúÁÉÍÓÚñÑüÜ.,!?¡¿:;()-]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t[:260]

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
                    try:
                        from jnius import autoclass
                        Locale = autoclass("java.util.Locale")
                        res = _tts_engine.setLanguage(Locale("es", "VE"))
                        if res < 0:
                            res = _tts_engine.setLanguage(Locale("es", "ES"))
                        if res < 0:
                            _tts_engine.setLanguage(Locale("es", "US"))
                        _tts_engine.setPitch(1.12)
                        _tts_engine.setSpeechRate(1.02)
                    except Exception as e:
                        _registrar_error_nativo("tts_idioma", e)
                    _tts_listo = True
                    pendientes = list(_tts_cola[-2:])
                    _tts_cola.clear()
                    for msg in pendientes:
                        _hablar_ahora(msg)
                else:
                    _registrar_error_nativo("tts_onInit", f"Fallo al iniciar TTS status={status}")
    except Exception as e:
        _registrar_error_nativo("clase_TTSInitListener", e)
def inicializar_tts_android():
    global _tts_engine, _tts_listo, _tts_listener_ref
    if platform != "android":
        return
    if _tts_engine is not None:
        return
    try:
        from jnius import autoclass
        from android.runnable import run_on_ui_thread

        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        TextToSpeech = autoclass("android.speech.tts.TextToSpeech")

        @run_on_ui_thread
        def _crear_tts():
            global _tts_engine, _tts_listener_ref
            try:
                _tts_listener_ref = _TTSInitListener()
                actividad = PythonActivity.mActivity
                _tts_engine = TextToSpeech(actividad.getApplicationContext(), _tts_listener_ref)
            except Exception as e:
                _registrar_error_nativo("crear_tts", e)

        _crear_tts()
    except Exception as e:
        _registrar_error_nativo("inicializar_tts_android", e)

def _hablar_ahora(texto_limpio):
    if not texto_limpio or _tts_engine is None:
        return
    try:
        from jnius import autoclass
        from android.runnable import run_on_ui_thread
        TextToSpeech = autoclass("android.speech.tts.TextToSpeech")
        Bundle = autoclass("android.os.Bundle")

        @run_on_ui_thread
        def _ejecutar_speak():
            try:
                params = Bundle()
                _tts_engine.speak(texto_limpio, TextToSpeech.QUEUE_FLUSH, params, "liria_utterance")
            except Exception:
                try:
                    _tts_engine.speak(texto_limpio, TextToSpeech.QUEUE_FLUSH, None)
                except Exception as e2:
                    _registrar_error_nativo("tts_speak", e2)

        _ejecutar_speak()
    except Exception as e:
        _registrar_error_nativo("_hablar_ahora", e)

def hablar_android(texto):
    if platform != "android":
        return
    limpio = _limpiar_texto_voz(texto)
    if not limpio:
        return
    try:
        if _tts_engine is None:
            _tts_cola.append(limpio)
            inicializar_tts_android()
        elif not _tts_listo:
            _tts_cola.append(limpio)
        else:
            _hablar_ahora(limpio)
    except Exception as e:
        _registrar_error_nativo("hablar_android", e)

def detener_voz_android():
    global _tts_cola
    _tts_cola.clear()
    if platform == "android" and _tts_engine is not None and _tts_listo:
        try:
            from android.runnable import run_on_ui_thread
            @run_on_ui_thread
            def _stop():
                try:
                    _tts_engine.stop()
                except Exception:
                    pass
            _stop()
        except Exception:
            pass

def linterna_android(encender=True):
    if platform == "android":
        try:
            from plyer import flash
            flash.on() if encender else flash.off()
            return "Linterna encendida." if encender else "Linterna apagada."
        except Exception as e:
            _registrar_error_nativo("linterna_android", e)
            return f"No pude activar el flash: {e}"
    return "Linterna disponible solo en Android."
def escuchar_voz_android(callback_texto):
    global _voz_callback_activo
    if platform != "android":
        callback_texto("hola liria")
        return
    try:
        from jnius import autoclass
        from android import activity
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        RecognizerIntent = autoclass("android.speech.RecognizerIntent")

        if _voz_callback_activo is not None:
            try:
                activity.unbind(on_activity_result=_voz_callback_activo)
            except Exception:
                pass
            _voz_callback_activo = None

        intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "es-VE")
        intent.putExtra(RecognizerIntent.EXTRA_PROMPT, "Habla con Liria AI...")

        def al_recibir_voz(request_code, result_code, data):
            global _voz_callback_activo
            if request_code != 9001:
                return
            try:
                activity.unbind(on_activity_result=al_recibir_voz)
            except Exception:
                pass
            _voz_callback_activo = None
            if result_code == -1 and data is not None:
                resultados = data.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS)
                if resultados and resultados.size() > 0:
                    callback_texto(str(resultados.get(0)))

        _voz_callback_activo = al_recibir_voz
        activity.bind(on_activity_result=al_recibir_voz)
        PythonActivity.mActivity.startActivityForResult(intent, 9001)
    except Exception as e:
        _voz_callback_activo = None
        _registrar_error_nativo("escuchar_voz_android", e)

def compartir_archivo_android(ruta_archivo):
    if platform != "android" or not ruta_archivo or not os.path.exists(ruta_archivo):
        return False
    try:
        from plyer import share
        share.share(filepath=ruta_archivo, title="Compartir creación de Liria AI")
        return True
    except Exception:
        pass

    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        MediaStoreImages = autoclass("android.provider.MediaStore$Images$Media")
        Uri = autoclass("android.net.Uri")
        actividad = PythonActivity.mActivity

        url_media = MediaStoreImages.insertImage(
            actividad.getContentResolver(),
            os.path.abspath(ruta_archivo),
            os.path.basename(ruta_archivo),
            "Creado con Liria AI 1000x PRO"
        )
        uri = Uri.parse(url_media) if url_media else None
        if uri is not None:
            intent = Intent(Intent.ACTION_SEND)
            intent.setType("image/*")
            intent.putExtra(Intent.EXTRA_STREAM, uri)
            intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            chooser = Intent.createChooser(intent, "Compartir creación de Liria AI")
            actividad.startActivity(chooser)
            return True
    except Exception as e:
        _registrar_error_nativo("compartir_mediastore", e)

    try:
        from jnius import autoclass
        StrictMode = autoclass("android.os.StrictMode")
        StrictMode.disableDeathOnFileUriExposure()
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        File = autoclass("java.io.File")
        intent = Intent(Intent.ACTION_SEND)
        intent.setType("image/*")
        uri = Uri.fromFile(File(ruta_archivo))
        intent.putExtra(Intent.EXTRA_STREAM, uri)
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        chooser = Intent.createChooser(intent, "Compartir creación de Liria AI")
        PythonActivity.mActivity.startActivity(chooser)
        return True
    except Exception as e:
        _registrar_error_nativo("compartir_archivo_android", e)
    return False

def abrir_app_android(nombre_app):
    paquetes = {
        "whatsapp": "com.whatsapp",
        "whatsapp business": "com.whatsapp.w4b",
        "youtube": "com.google.android.youtube",
        "chrome": "com.android.chrome",
        "ibis paint": "jp.ne.ibis.ibispaintx.app",
        "ibis": "jp.ne.ibis.ibispaintx.app",
        "instagram": "com.instagram.android",
        "tiktok": "com.zhiliaoapp.musically",
        "telegram": "org.telegram.messenger",
        "spotify": "com.spotify.music",
        "galeria": "com.google.android.apps.photos",
    }
    pkg = next((v for k, v in paquetes.items() if k in nombre_app.lower()), None)
    if not pkg:
        return None
    if platform == "android":
        try:
            from jnius import autoclass
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            actividad = PythonActivity.mActivity
            intent = actividad.getPackageManager().getLaunchIntentForPackage(pkg)
            if intent:
                actividad.startActivity(intent)
                return f"Abriendo {nombre_app}..."
            return f"La app {nombre_app} no parece estar instalada o requiere permiso de visibilidad."
        except Exception as e:
            _registrar_error_nativo("abrir_app_android", e)
            return f"Error al abrir app: {e}"
    return f"Simulando apertura de {nombre_app}."
