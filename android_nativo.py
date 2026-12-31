# -*- coding: utf-8 -*-
import os
import re
import time
import threading
from kivy.utils import platform

EN_ANDROID = (platform == 'android')

if EN_ANDROID:
    try:
        from jnius import autoclass, PythonJavaClass, java_method, cast
        from android.runnable import run_on_ui_thread

        PythonActivity = autoclass('org.kivy.android.PythonActivity')
        Context = autoclass('android.content.Context')
        Intent = autoclass('android.content.Intent')
        Uri = autoclass('android.net.Uri')
        Bundle = autoclass('android.os.Bundle')
        TextToSpeech = autoclass('android.speech.tts.TextToSpeech')
        SpeechRecognizer = autoclass('android.speech.SpeechRecognizer')
        RecognizerIntent = autoclass('android.speech.RecognizerIntent')
        Locale = autoclass('java.util.Locale')
        AudioManager = autoclass('android.media.AudioManager')
        BatteryManager = autoclass('android.os.BatteryManager')
        IntentFilter = autoclass('android.content.IntentFilter')
        Vibrator = autoclass('android.os.Vibrator')
        VibrationEffect = autoclass('android.os.VibrationEffect')
        BuildVersion = autoclass('android.os.Build$VERSION')
        ClipboardManager = autoclass('android.content.ClipboardManager')
        ClipData = autoclass('android.content.ClipData')
    except Exception as e:
        print(f"[ANDROID_NATIVO] Error cargando clases Java: {e}")
        EN_ANDROID = False
else:
    def run_on_ui_thread(func):
        def wrapper(*args, **kwargs):
            return func(*args, **kwargs)
        return wrapper

def limpiar_texto_para_voz(texto):
    if not texto:
        return ""
    txt = str(texto)
    txt = re.sub(r'\[/?[a-zA-Z0-9=#_]+\]', '', txt)
    txt = re.sub(r'```[\s\(\S\)]*?```', ' bloque de código ', txt)
    txt = re.sub(r'`[^`]+`', '', txt)
    txt = re.sub(r'https?://\S+', ' enlace web ', txt)
    txt = re.sub(r'[*#_~>|•\-]+', ' ', txt)
    reemplazos = {
        r'\bIA\b': 'Inteligencia Artificial',
        r'\bAPK\b': 'aplicación Android',
        r'\bUI\b': 'interfaz',
        r'\bBCV\b': 'Banco Central de Venezuela',
        r'\bUSD\b': 'dólares',
        r'\bBs\.?\b': 'bolívares',
    }
    for patron, sust in reemplazos.items():
        txt = re.sub(patron, sust, txt, flags=re.IGNORECASE)
    txt = re.sub(r'\s+', ' ', txt).strip()
    return txt

if EN_ANDROID:
    class TTSInitListener(PythonJavaClass):
        __javainterfaces__ = ['android/speech/tts/TextToSpeech$OnInitListener']
        __javacontext__ = 'app'

        def __init__(self, callback):
            super().__init__()
            self.callback = callback

        @java_method('(I)V')
        def onInit(self, status):
            if self.callback:
                self.callback(status)

    class SpeechRecognitionListener(PythonJavaClass):
        __javainterfaces__ = ['android/speech/RecognitionListener']
        __javacontext__ = 'app'

        def __init__(self, on_texto_cb):
            super().__init__()
            self.on_texto_cb = on_texto_cb

        @java_method('(Landroid/os/Bundle;)V')
        def onResults(self, results):
            try:
                matches = results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                if matches and matches.size() > 0 and self.on_texto_cb:
                    texto = str(matches.get(0))
                    self.on_texto_cb(texto)
            except Exception:
                pass

        @java_method('(I)V')
        def onError(self, error):
            if self.on_texto_cb:
                self.on_texto_cb("")

        @java_method('(Landroid/os/Bundle;)V')
        def onReadyForSpeech(self, params): pass
        @java_method('()V')
        def onBeginningOfSpeech(self): pass
        @java_method('(F)V')
        def onRmsChanged(self, rmsdB): pass
        @java_method('([B)V')
        def onBufferReceived(self, buffer): pass
        @java_method('()V')
        def onEndOfSpeech(self): pass
        @java_method('(Landroid/os/Bundle;)V')
        def onPartialResults(self, partialResults): pass
        @java_method('(ILandroid/os/Bundle;)V')
        def onEvent(self, eventType, params): pass
class MotorVozNativo:
    def __init__(self):
        self.tts = None
        self.listo = False
        self.inicializando = False
        self.listener = None
        self.cola_pendiente = []
        self.recognizer = None
        self.rec_listener = None
        self._lock = threading.Lock()

    def iniciar(self):
        if not EN_ANDROID:
            return False
        with self._lock:
            if self.listo and self.tts is not None:
                return True
            if self.inicializando:
                return True
            self.inicializando = True
        self._crear_tts_ui()
        return True

    @run_on_ui_thread
    def _crear_tts_ui(self):
        try:
            actividad = PythonActivity.mActivity
            if actividad is None:
                self.inicializando = False
                return
            ctx = cast('android.content.Context', actividad)
            self.listener = TTSInitListener(self._al_iniciar_tts)
            self.tts = TextToSpeech(ctx, self.listener)
        except Exception as e:
            print(f"[TTS] Error creando instancia: {e}")
            self.inicializando = False
            self.listo = False

    def _al_iniciar_tts(self, status):
        self.inicializando = False
        if status == 0 and self.tts is not None:
            try:
                for args in [("es", "VE"), ("es", "US"), ("es", "MX"), ("es", "ES"), ("es",)]:
                    if self.tts.setLanguage(Locale(*args)) >= 0:
                        break
                else:
                    self.tts.setLanguage(Locale.getDefault())
                self.tts.setPitch(1.06)
                self.tts.setSpeechRate(1.0)
                self.listo = True
                if self.cola_pendiente:
                    pendientes = list(self.cola_pendiente)
                    self.cola_pendiente.clear()
                    for msg in pendientes:
                        self._hablar_ui(msg, False)
            except Exception:
                self.listo = False
        else:
            self.listo = False

    def asegurar_volumen_multimedia(self):
        if not EN_ANDROID:
            return
        try:
            actividad = PythonActivity.mActivity
            if actividad is None:
                return
            audio_mgr = actividad.getSystemService(Context.AUDIO_SERVICE)
            if audio_mgr:
                vol_actual = audio_mgr.getStreamVolume(AudioManager.STREAM_MUSIC)
                vol_max = audio_mgr.getStreamMaxVolume(AudioManager.STREAM_MUSIC)
                if vol_actual < max(1, int(vol_max * 0.5)) and vol_max > 0:
                    audio_mgr.setStreamVolume(AudioManager.STREAM_MUSIC, max(1, int(vol_max * 0.85)), 0)
        except Exception:
            pass

    def decir(self, texto, interrumpir=True):
        limpio = limpiar_texto_para_voz(texto)
        if not limpio:
            return False
        if not EN_ANDROID:
            return True
        self.asegurar_volumen_multimedia()
        if not self.listo or self.tts is None:
            if interrumpir:
                self.cola_pendiente.clear()
            self.cola_pendiente.append(limpio)
            self.iniciar()
            return True
        self._hablar_ui(limpio, interrumpir)
        return True

    @run_on_ui_thread
    def _hablar_ui(self, texto, interrumpir):
        try:
            if self.tts is None:
                return
            modo = TextToSpeech.QUEUE_FLUSH if interrumpir else TextToSpeech.QUEUE_ADD
            params = Bundle()
            params.putInt("streamType", AudioManager.STREAM_MUSIC)
            res = self.tts.speak(texto, modo, params, f"liria_{int(time.time()*1000)}")
            if res == -1:
                self.listo = False
                self.cola_pendiente.append(texto)
                self.iniciar()
        except Exception:
            self.listo = False

    @run_on_ui_thread
    def callar(self):
        try:
            self.cola_pendiente.clear()
            if self.tts is not None:
                self.tts.stop()
        except Exception:
            pass

    @run_on_ui_thread
    def escuchar(self, callback_texto):
        if not EN_ANDROID:
            return
        try:
            actividad = PythonActivity.mActivity
            if actividad is None:
                return
            ctx = cast('android.content.Context', actividad)
            if self.recognizer is not None:
                try:
                    self.recognizer.destroy()
                except Exception:
                    pass
            self.recognizer = SpeechRecognizer.createSpeechRecognizer(ctx)
            self.rec_listener = SpeechRecognitionListener(callback_texto)
            self.recognizer.setRecognitionListener(self.rec_listener)

            intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "es-VE")
            intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, False)
            self.recognizer.startListening(intent)
        except Exception as e:
            print(f"[STT] Error iniciando escucha: {e}")

motor_voz = MotorVozNativo()

def inicializar_tts():
    return motor_voz.iniciar()

def inicializar_tts_android():
    return motor_voz.iniciar()

def hablar(texto, interrumpir=True):
    return motor_voz.decir(texto, interrumpir=interrumpir)

def hablar_android(texto, interrumpir=True):
    return motor_voz.decir(texto, interrumpir=interrumpir)

def detener_voz():
    motor_voz.callar()

def detener_voz_android():
    motor_voz.callar()

def escuchar_voz_android(callback_texto):
    motor_voz.escuchar(callback_texto)

def compartir_archivo_android(ruta_archivo):
    if not EN_ANDROID or not ruta_archivo or not os.path.exists(ruta_archivo):
        return False
    try:
        actividad = PythonActivity.mActivity
        File = autoclass('java.io.File')
        uri = Uri.fromFile(File(str(ruta_archivo)))
        intent = Intent(Intent.ACTION_SEND)
        intent.setType("image/*")
        intent.putExtra(Intent.EXTRA_STREAM, cast('android.os.Parcelable', uri))
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        chooser = Intent.createChooser(intent, "Compartir con Liria AI")
        chooser.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        actividad.startActivity(chooser)
        return True
    except Exception:
        return False
