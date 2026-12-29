import os
import re
import urllib.parse
from kivy.utils import platform

_tts_engine = None
_tts_listo = False
_tts_cola = []
_tts_listener_ref = None
_voz_callback_activo = None
_sr_engine = None
_sr_listener_ref = None
_ultimo_estado_tts = "No inicializado"

_S = chr(47)
_P = chr(46)
_H = f"https:{_S}{_S}"

def _u(partes_dom, *rutas):
    dom = _P.join(partes_dom)
    return _H + _S.join([dom, *[str(r) for r in rutas if r != ""]])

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
            vol_actual = am.getStreamVolume(AudioManager.STREAM_MUSIC)
            vol_max = am.getStreamMaxVolume(AudioManager.STREAM_MUSIC)
            if vol_actual == 0 and vol_max > 0:
                am.setStreamVolume(AudioManager.STREAM_MUSIC, max(1, int(vol_max * 0.65)), 0)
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
        idioma_ok = False
        for pais in ("VE", "US", "ES", "MX", "CO"):
            if tts.setLanguage(Locale("es", pais)) >= 0:
                idioma_ok = True
                break
        if not idioma_ok:
            tts.setLanguage(Locale("es"))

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
                    puntaje = 15 if not v.isNetworkConnectionRequired() else 3
                    if any(k in nombre_v for k in ("female", "es-us", "es-es", "sfg", "tpd")):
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
                global _tts_listo, _tts_engine, _tts_cola, _ultimo_estado_tts
                _ultimo_estado_tts = f"onInit status={status}"
                if status == 0 and _tts_engine is not None:
                    _seleccionar_mejor_voz_espanol(_tts_engine)
                    try:
                        from jnius import autoclass
                        AudioAttributesBuilder = autoclass("android.media.AudioAttributes$Builder")
                        AudioAttributes = autoclass("android.media.AudioAttributes")
                        attrs = (
                            AudioAttributesBuilder()
                            .setUsage(AudioAttributes.USAGE_MEDIA)
                            .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                            .build()
                        )
                        _tts_engine.setAudioAttributes(attrs)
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
    global _tts_engine, _tts_listener_ref, _ultimo_estado_tts
    if platform != "android" or _tts_engine is not None:
        return
    act, ctx = _obtener_contexto_android()
    ref = act if act is not None else ctx
    if ref is None:
        _ultimo_estado_tts = "Sin contexto Android"
        return
    try:
        from jnius import autoclass
        from android.runnable import run_on_ui_thread
        TextToSpeech = autoclass("android.speech.tts.TextToSpeech")

        @run_on_ui_thread
        def _crear_tts():
            global _tts_engine, _tts_listener_ref, _ultimo_estado_tts
            try:
                _tts_listener_ref = _TTSInitListener()
                _tts_engine = TextToSpeech(ref, _tts_listener_ref, "com.google.android.tts")
                _ultimo_estado_tts = "Motor Google TTS solicitado"
            except Exception:
                try:
                    _tts_engine = TextToSpeech(ref, _tts_listener_ref)
                    _ultimo_estado_tts = "Motor TTS por defecto solicitado"
                except Exception as e:
                    _ultimo_estado_tts = f"Error creando TTS: {e}"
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

        _, ctx = _obtener_contexto_android()
        modo = _detectar_modo_emocional(texto_limpio)
        frases = _dividir_en_frases_voz(texto_limpio)

        @run_on_ui_thread
        def _ejecutar_speak():
            try:
                _gestionar_foco_audio(ctx, solicitar=True)
                ajustar_expresion_voz(modo)
                params = Bundle()
                params.putFloat("volume", 1.0)
                for idx, frase in enumerate(frases):
                    cola_modo = TextToSpeech.QUEUE_FLUSH if idx == 0 else TextToSpeech.QUEUE_ADD
                    _tts_engine.speak(frase, cola_modo, params, f"liria_utt_{idx}")
                    if idx < len(frases) - 1:
                        _tts_engine.playSilentUtterance(220, TextToSpeech.QUEUE_ADD, f"liria_pausa_{idx}")
            except Exception as e2:
                _registrar_error_nativo("tts_speak", e2)
                reiniciar_tts_android()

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

def diagnosticar_audio_android():
    return (
        f"DIAGNÓSTICO DE VOZ LIRIA:\n"
        f"• Motor TTS instanciado: {'Sí' if _tts_engine is not None else 'No'}\n"
        f"• Motor TTS listo: {'Sí' if _tts_listo else 'No'}\n"
        f"• Último estado: {_ultimo_estado_tts}\n"
        f"• Mensajes en cola: {len(_tts_cola)}"
    )
def detener_voz_android():
    global _tts_cola
    _tts_cola.clear()
    _, ctx = _obtener_contexto_android()
    _gestionar_foco_audio(ctx, solicitar=False)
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

def vibrar_android(ms=120):
    if platform != "android":
        return
    try:
        from plyer import vibrator
        vibrator.vibrate(time=max(0.05, ms / 1000.0))
    except Exception:
        pass

def notificar_android(titulo, mensaje):
    if platform != "android":
        return False
    try:
        from plyer import notification
        notification.notify(
            title=str(titulo or "Liria AI 1000x PRO")[:60],
            message=str(mensaje or "")[:220],
            app_name="Liria AI",
            timeout=10,
        )
        vibrar_android(140)
        return True
    except Exception as e:
        _registrar_error_nativo("notificar_android", e)
        return False

def linterna_android(encender=True):
    if platform == "android":
        try:
            from plyer import flash
            flash.on() if encender else flash.off()
            vibrar_android(80)
            return "Linterna encendida." if encender else "Linterna apagada."
        except Exception as e:
            _registrar_error_nativo("linterna_android", e)
            return f"No pude controlar el flash: {e}"
    return "Linterna disponible solo en Android."

if platform == "android":
    try:
        from jnius import PythonJavaClass, java_method

        class _LiriaRecognitionListener(PythonJavaClass):
            __javainterfaces__ = ["android/speech/RecognitionListener"]
            __javacontext__ = "app"

            def __init__(self, callback):
                super().__init__()
                self.callback = callback

            @java_method("(Landroid/os/Bundle;)V")
            def onReadyForSpeech(self, params):
                pass

            @java_method("()V")
            def onBeginningOfSpeech(self):
                pass

            @java_method("(F)V")
            def onRmsChanged(self, rmsdB):
                pass

            @java_method("([B)V")
            def onBufferReceived(self, buffer):
                pass

            @java_method("()V")
            def onEndOfSpeech(self):
                pass

            @java_method("(I)V")
            def onError(self, error):
                _registrar_error_nativo("speech_recognizer_err", f"Error SR code={error}")

            @java_method("(Landroid/os/Bundle;)V")
            def onResults(self, results):
                try:
                    if results is not None:
                        matches = results.getStringArrayList("results_recognition")
                        if matches and matches.size() > 0 and self.callback:
                            self.callback(str(matches.get(0)))
                except Exception as e:
                    _registrar_error_nativo("sr_onResults", e)

            @java_method("(Landroid/os/Bundle;)V")
            def onPartialResults(self, partialResults):
                pass

            @java_method("(ILandroid/os/Bundle;)V")
            def onEvent(self, eventType, params):
                pass
    except Exception as e:
        _registrar_error_nativo("clase_RecognitionListener", e)
def _escuchar_con_intent_respaldo(callback_texto):
    global _voz_callback_activo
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
        _registrar_error_nativo("escuchar_intent_respaldo", e)

def escuchar_voz_android(callback_texto):
    global _sr_engine, _sr_listener_ref
    if platform != "android":
        callback_texto("hola liria")
        return

    detener_voz_android()
    act, ctx = _obtener_contexto_android()
    ref = act if act is not None else ctx
    if ref is None:
        return

    try:
        from jnius import autoclass
        from android.runnable import run_on_ui_thread
        SpeechRecognizer = autoclass("android.speech.SpeechRecognizer")
        Intent = autoclass("android.content.Intent")
        RecognizerIntent = autoclass("android.speech.RecognizerIntent")

        if not SpeechRecognizer.isRecognitionAvailable(ref):
            _escuchar_con_intent_respaldo(callback_texto)
            return

        @run_on_ui_thread
        def _iniciar_sr():
            global _sr_engine, _sr_listener_ref
            try:
                if _sr_engine is not None:
                    try:
                        _sr_engine.destroy()
                    except Exception:
                        pass
                _sr_engine = SpeechRecognizer.createSpeechRecognizer(ref)
                _sr_listener_ref = _LiriaRecognitionListener(callback_texto)
                _sr_engine.setRecognitionListener(_sr_listener_ref)

                intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
                intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "es-VE")
                intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, True)
                intent.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1)
                _sr_engine.startListening(intent)
            except Exception as e2:
                _registrar_error_nativo("sr_startListening", e2)
                _escuchar_con_intent_respaldo(callback_texto)

        _iniciar_sr()
    except Exception as e:
        _registrar_error_nativo("escuchar_voz_android", e)
        _escuchar_con_intent_respaldo(callback_texto)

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
            "Creado con Liria AI 1000x PRO",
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
    return False
def _buscar_paquete_instalado(nombre_buscado):
    act, ctx = _obtener_contexto_android()
    ref = act if act is not None else ctx
    if ref is None:
        return None
    try:
        pm = ref.getPackageManager()
        apps = pm.getInstalledApplications(0)
        objetivo = nombre_buscado.lower().strip()
        for i in range(apps.size()):
            app_info = apps.get(i)
            etiqueta = str(pm.getApplicationLabel(app_info) or "").lower().strip()
            paquete = str(app_info.packageName or "").lower()
            if objetivo == etiqueta or objetivo in etiqueta or objetivo in paquete:
                if pm.getLaunchIntentForPackage(app_info.packageName) is not None:
                    return str(app_info.packageName)
    except Exception as e:
        _registrar_error_nativo("buscar_paquete_instalado", e)
    return None

def abrir_app_android(comando_o_nombre):
    limpio = re.sub(r"^(?:abre|abrir|inicia|ejecuta|entra\s+a|abre\s+la\s+app)\s+", "", str(comando_o_nombre or "").strip(), flags=re.IGNORECASE).strip()
    if not limpio:
        return None

    paquetes_fijos = {
        "whatsapp business": "com.whatsapp.w4b",
        "whatsapp": "com.whatsapp",
        "youtube": "com.google.android.youtube",
        "chrome": "com.android.chrome",
        "navegador": "com.android.chrome",
        "ibis paint": "jp.ne.ibis.ibispaintx.app",
        "ibis": "jp.ne.ibis.ibispaintx.app",
        "instagram": "com.instagram.android",
        "tiktok": "com.zhiliaoapp.musically",
        "telegram": "org.telegram.messenger",
        "spotify": "com.spotify.music",
        "galeria": "com.google.android.apps.photos",
        "galería": "com.google.android.apps.photos",
        "fotos": "com.google.android.apps.photos",
        "facebook": "com.facebook.katana",
        "calculadora": "com.google.android.calculator",
        "ajustes": "com.android.settings",
        "configuracion": "com.android.settings",
        "configuración": "com.android.settings",
    }

    low = limpio.lower()
    pkg = next((v for k, v in paquetes_fijos.items() if k in low), None)
    if not pkg and platform == "android":
        pkg = _buscar_paquete_instalado(low)

    if not pkg:
        return None

    if platform == "android":
        try:
            act, ctx = _obtener_contexto_android()
            ref = act if act is not None else ctx
            intent = ref.getPackageManager().getLaunchIntentForPackage(pkg)
            if intent is not None:
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                ref.startActivity(intent)
                vibrar_android(70)
                return f"Abriendo {limpio}..."
            return f"La aplicación {limpio} no está instalada en el dispositivo."
        except Exception as e:
            _registrar_error_nativo("abrir_app_android", e)
            return f"No pude abrir {limpio}: {e}"
    return f"Abriendo {limpio}..."

def abrir_url_android(url):
    u = str(url or "").strip()
    if not u:
        return "Indica qué página deseas abrir."
    if not u.startswith(("http://", "https://")):
        u = _H + u
    if platform == "android":
        try:
            from jnius import autoclass
            Intent = autoclass("android.content.Intent")
            Uri = autoclass("android.net.Uri")
            act, ctx = _obtener_contexto_android()
            ref = act if act is not None else ctx
            intent = Intent(Intent.ACTION_VIEW, Uri.parse(u))
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            ref.startActivity(intent)
            return f"Abriendo {u} en tu navegador..."
        except Exception as e:
            _registrar_error_nativo("abrir_url_android", e)
            return f"No pude abrir el enlace: {e}"
    return f"Abriendo {u}..."

def enviar_whatsapp_android(telefono, mensaje=""):
    num = re.sub(r"[^\d]", "", str(telefono or ""))
    if num.startswith("0") and len(num) == 11:
        num = "58" + num[1:]
    if len(num) < 10:
        return "Indica un número de teléfono válido (ejemplo: 04141234567)."
    url_wa = _u(["wa", "me"], num) + "?text=" + urllib.parse.quote(str(mensaje or ""))
    return abrir_url_android(url_wa)

def llamar_telefono_android(numero):
    num = re.sub(r"[^\d+]", "", str(numero or ""))
    if len(num) < 4:
        return "Indica el número al que quieres llamar."
    if platform == "android":
        try:
            from jnius import autoclass
            Intent = autoclass("android.content.Intent")
            Uri = autoclass("android.net.Uri")
            act, ctx = _obtener_contexto_android()
            ref = act if act is not None else ctx
            intent = Intent(Intent.ACTION_DIAL, Uri.parse("tel:" + num))
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            ref.startActivity(intent)
            return f"Preparando llamada al {num}..."
        except Exception as e:
            _registrar_error_nativo("llamar_telefono_android", e)
            return f"No pude abrir el marcador: {e}"
    return f"Marcando al {num}..."

def crear_alarma_android(hora, minuto=0, etiqueta="Liria AI"):
    if platform == "android":
        try:
            from jnius import autoclass
            Intent = autoclass("android.content.Intent")
            AlarmClock = autoclass("android.provider.AlarmClock")
            act, ctx = _obtener_contexto_android()
            ref = act if act is not None else ctx
            intent = Intent(AlarmClock.ACTION_SET_ALARM)
            intent.putExtra(AlarmClock.EXTRA_HOUR, int(hora))
            intent.putExtra(AlarmClock.EXTRA_MINUTES, int(minuto))
            intent.putExtra(AlarmClock.EXTRA_MESSAGE, str(etiqueta or "Liria AI"))
            intent.putExtra(AlarmClock.EXTRA_SKIP_UI, False)
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            ref.startActivity(intent)
            return f"Alarma configurada a las {int(hora):02d}:{int(minuto):02d}."
        except Exception as e:
            _registrar_error_nativo("crear_alarma_android", e)
            return f"No pude programar la alarma: {e}"
    return f"Alarma programada a las {int(hora):02d}:{int(minuto):02d}."

def procesar_accion_android(texto):
    t = str(texto or "").strip()
    low = t.lower()

    if low in ("activar fonador", "modo fonador", "voz fonador", "aparato fonador"):
        from dsp_vocal_liria import alternar_modo_fonador, hablar_con_aparato_fonador
        alternar_modo_fonador(True)
        hablar_con_aparato_fonador("Aparato fonador propio de Liria activado.", es_creador=True)
        return "Aparato fonador propio activado: ahora sintetizo cada fonema con mi tracto vocal en NumPy."

    if low in ("desactivar fonador", "voz humana", "modo voz humana"):
        from dsp_vocal_liria import alternar_modo_fonador
        alternar_modo_fonador(False)
        hablar_android("Modo de voz humana restaurado.")
        return "Modo híbrido restaurado: usando voz humana principal."

    if low in ("probar audio", "estado audio", "diagnostico audio", "diagnóstico audio"):
        reiniciar_tts_android()
        hablar_android("Prueba de voz de Liria AI activa.")
        return diagnosticar_audio_android()

    if any(p in low for p in ("enciende la linterna", "encender linterna", "prende la linterna", "activa la linterna")):
        return linterna_android(True)
    if any(p in low for p in ("apaga la linterna", "apagar linterna", "desactiva la linterna")):
        return linterna_android(False)

    m_wa = re.search(r"(?:envia|envía|manda)\s+(?:un\s+)?whatsapp\s+al?\s+([\d\s+-]{7,18})(?:\s+(?:diciendo|que\s+diga|con\s+el\s+mensaje)\s+(.+))?$", t, flags=re.IGNORECASE)
    if m_wa:
        return enviar_whatsapp_android(m_wa.group(1), m_wa.group(2) or "")

    m_llamar = re.search(r"^(?:llama|llamar|marca)\s+(?:al?\s+)?([\d\s+-]{4,18})$", low)
    if m_llamar:
        return llamar_telefono_android(m_llamar.group(1))

    m_alarma = re.search(r"(?:pon|poner|crea|crear|configura)\s+(?:una\s+)?alarma\s+(?:a\s+las\s+)?(\d{1,2})(?::(\d{2}))?", low)
    if m_alarma:
        h = int(m_alarma.group(1))
        m = int(m_alarma.group(2) or 0)
        if 0 <= h <= 23 and 0 <= m <= 59:
            return crear_alarma_android(h, m, "Liria AI")

    if low.startswith(("abre web ", "abrir web ", "navega a ", "ir a ")):
        url = re.sub(r"^(?:abre\s+web|abrir\s+web|navega\s+a|ir\s+a)\s+", "", t, flags=re.IGNORECASE).strip()
        if "." in url:
            return abrir_url_android(url)

    if low.startswith(("abre ", "abrir ", "inicia ", "ejecuta ", "entra a ")):
        res_app = abrir_app_android(t)
        if res_app:
            return res_app

    return None
