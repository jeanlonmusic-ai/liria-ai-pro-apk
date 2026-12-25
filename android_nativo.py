from kivy.utils import platform

def hablar_android(texto):
    if platform == "android":
        try:
            from plyer import tts
            tts.speak(str(texto))
        except Exception:
            pass

def linterna_android(encender=True):
    if platform == "android":
        try:
            from plyer import flash
            flash.on() if encender else flash.off()
            return "Linterna encendida." if encender else "Linterna apagada."
        except Exception as e:
            return f"No pude activar el flash: {e}"
    return "Linterna disponible solo en Android."

def escuchar_voz_android(callback_texto):
    if platform != "android":
        callback_texto("hola liria")
        return
    try:
        from jnius import autoclass
        from android import activity
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        RecognizerIntent = autoclass("android.speech.RecognizerIntent")

        intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "es-VE")
        intent.putExtra(RecognizerIntent.EXTRA_PROMPT, "Habla con Liria AI...")

        def al_recibir_voz(request_code, result_code, data):
            activity.unbind(on_activity_result=al_recibir_voz)
            if request_code == 9001 and result_code == -1 and data is not None:
                resultados = data.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS)
                if resultados and resultados.size() > 0:
                    callback_texto(str(resultados.get(0)))

        activity.bind(on_activity_result=al_recibir_voz)
        PythonActivity.mActivity.startActivityForResult(intent, 9001)
    except Exception:
        pass

def compartir_archivo_android(ruta_archivo):
    if platform == "android":
        try:
            from plyer import share
            share.share(filepath=ruta_archivo, title="Compartir creación de Liria AI")
            return True
        except Exception:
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
            except Exception:
                pass
    return False

def abrir_app_android(nombre_app):
    paquetes = {
        "whatsapp": "com.whatsapp", "youtube": "com.google.android.youtube",
        "chrome": "com.android.chrome", "ibis paint": "jp.ne.ibis.ibispaintx.app",
        "ibis": "jp.ne.ibis.ibispaintx.app", "instagram": "com.instagram.android",
        "tiktok": "com.zhiliaoapp.musically", "telegram": "org.telegram.messenger",
        "spotify": "com.spotify.music", "galeria": "com.google.android.apps.photos"
    }
    pkg = next((v for k, v in paquetes.items() if k in nombre_app.lower()), None)
    if not pkg: return None
    if platform == "android":
        try:
            from jnius import autoclass
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            actividad = PythonActivity.mActivity
            intent = actividad.getPackageManager().getLaunchIntentForPackage(pkg)
            if intent:
                actividad.startActivity(intent)
                return f"Abriendo {nombre_app}..."
            return f"La app {nombre_app} no parece estar instalada."
        except Exception as e:
            return f"Error al abrir app: {e}"
    return f"Simulando apertura de {nombre_app}."
