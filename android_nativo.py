# -*- coding: utf-8 -*-
import os
import re
import time
import threading
from kivy.utils import platform

EN_ANDROID = (platform == 'android')

if EN_ANDROID:
    try:
        from jnius import autoclass, PythonJavaClass, java_method
        from android.runnable import run_on_ui_thread

        PythonActivity = autoclass('org.kivy.android.PythonActivity')
        Context = autoclass('android.content.Context')
        Intent = autoclass('android.content.Intent')
        Uri = autoclass('android.net.Uri')
        TextToSpeech = autoclass('android.speech.tts.TextToSpeech')
        TextToSpeechEngine = autoclass('android.speech.tts.TextToSpeech$Engine')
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
        r'\bDr\.?\b': 'Doctor',
        r'\bDra\.?\b': 'Doctora',
        r'\bSr\.?\b': 'Señor',
        r'\bSra\.?\b': 'Señora',
        r'\betc\.?\b': 'etcétera',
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


class MotorVozNativo:
    def __init__(self):
        self.tts = None
        self.listo = False
        self.inicializando = False
        self.listener = None
        self.cola_pendiente = []
        self.falta_paquete_voz = False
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
            self.listener = TTSInitListener(self._al_iniciar_tts)
            self.tts = TextToSpeech(actividad, self.listener)
        except Exception as e:
            print(f"[TTS] Error creando instancia: {e}")
            self.inicializando = False
            self.listo = False

    def _al_iniciar_tts(self, status):
        self.inicializando = False
        if status == 0 and self.tts is not None:
            try:
                idioma_ok = False
                for args in [("es", "VE"), ("es", "US"), ("es", "MX"), ("es", "ES"), ("es",)]:
                    res = self.tts.setLanguage(Locale(*args))
                    if res >= 0:
                        idioma_ok = True
                        break

                if not idioma_ok:
                    res_def = self.tts.setLanguage(Locale.getDefault())
                    if res_def < 0:
                        self.falta_paquete_voz = True

                self.tts.setPitch(1.05)
                self.tts.setSpeechRate(1.0)
                self.listo = True

                if self.cola_pendiente:
                    pendientes = list(self.cola_pendiente)
                    self.cola_pendiente.clear()
                    for msg in pendientes:
                        self._hablar_ui(msg, False)
            except Exception as e:
                print(f"[TTS] Error configurando idioma: {e}")
                self.listo = False
        else:
            print(f"[TTS] onInit devolvio error status={status}")
            self.listo = False
            self.falta_paquete_voz = True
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
                    nuevo_vol = max(1, int(vol_max * 0.8))
                    audio_mgr.setStreamVolume(AudioManager.STREAM_MUSIC, nuevo_vol, 0)
        except Exception as e:
            print(f"[AUDIO] Error ajustando volumen: {e}")

    def abrir_instalador_voz(self):
        if not EN_ANDROID:
            return
        try:
            actividad = PythonActivity.mActivity
            if actividad:
                intent = Intent(TextToSpeechEngine.ACTION_INSTALL_TTS_DATA)
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                actividad.startActivity(intent)
        except Exception:
            try:
                actividad = PythonActivity.mActivity
                intent = Intent("com.android.settings.TTS_SETTINGS")
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                actividad.startActivity(intent)
            except Exception:
                pass

    def decir(self, texto, interrumpir=True):
        limpio = limpiar_texto_para_voz(texto)
        if not limpio:
            return False
        if not EN_ANDROID:
            print(f"[VOZ]: {limpio}")
            return True

        self.asegurar_volumen_multimedia()

        if self.falta_paquete_voz:
            self.falta_paquete_voz = False
            self.abrir_instalador_voz()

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
            res = self.tts.speak(texto, modo, None, f"liria_{int(time.time()*1000)}")
            if res == -1:
                self.listo = False
                self.cola_pendiente.append(texto)
                self.iniciar()
        except Exception as e:
            print(f"[TTS] Error speak: {e}")
            self.listo = False

    @run_on_ui_thread
    def callar(self):
        try:
            self.cola_pendiente.clear()
            if self.tts is not None:
                self.tts.stop()
        except Exception:
            pass


motor_voz = MotorVozNativo()


def inicializar_tts():
    return motor_voz.iniciar()


def hablar(texto, interrumpir=True):
    return motor_voz.decir(texto, interrumpir=interrumpir)


def detener_voz():
    motor_voz.callar()


def reproducir_audio_archivo(ruta_wav):
    return False


def obtener_nivel_bateria():
    if not EN_ANDROID:
        return 100, True
    try:
        actividad = PythonActivity.mActivity
        ifilter = IntentFilter(Intent.ACTION_BATTERY_CHANGED)
        bateria_status = actividad.registerReceiver(None, ifilter)
        nivel = bateria_status.getIntExtra(BatteryManager.EXTRA_LEVEL, -1)
        escala = bateria_status.getIntExtra(BatteryManager.EXTRA_SCALE, -1)
        estado = bateria_status.getIntExtra(BatteryManager.EXTRA_STATUS, -1)
        cargando = (estado == BatteryManager.BATTERY_STATUS_CHARGING or
                    estado == BatteryManager.BATTERY_STATUS_FULL)
        porcentaje = int((nivel / float(escala)) * 100) if escala > 0 else 100
        return porcentaje, cargando
    except Exception:
        return 100, False


def vibrar_corto(ms=45):
    if not EN_ANDROID:
        return
    try:
        actividad = PythonActivity.mActivity
        vib = actividad.getSystemService(Context.VIBRATOR_SERVICE)
        if vib and vib.hasVibrator():
            if BuildVersion.SDK_INT >= 26:
                efecto = VibrationEffect.createOneShot(ms, VibrationEffect.DEFAULT_AMPLITUDE)
                vib.vibrate(efecto)
            else:
                vib.vibrate(ms)
    except Exception:
        pass


def copiar_al_portapapeles(texto):
    if not EN_ANDROID:
        return False
    try:
        actividad = PythonActivity.mActivity
        cb = actividad.getSystemService(Context.CLIPBOARD_SERVICE)
        clip = ClipData.newPlainText("LiriaAI", str(texto))
        cb.setPrimaryClip(clip)
        return True
    except Exception:
        return False


def abrir_url_externa(url):
    if not EN_ANDROID:
        return False
    try:
        actividad = PythonActivity.mActivity
        intent = Intent(Intent.ACTION_VIEW, Uri.parse(str(url)))
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        actividad.startActivity(intent)
        return True
    except Exception:
        return False
