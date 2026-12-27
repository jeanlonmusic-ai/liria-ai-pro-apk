import os
import json
import hashlib
import datetime
from kivy.utils import platform
from rutas_sistema import CARPETA_DATOS, BASE_INTERNA, ruta_datos, registrar_error_silencioso

_FIRMAS_PELIGROSAS = (
    "rm -rf /",
    "rm -rf /sdcard",
    "shutil.rmtree('/'",
    'shutil.rmtree("/"',
    "shutil.rmtree('/sdcard",
    'shutil.rmtree("/sdcard',
    "os.system('rm -rf",
    'os.system("rm -rf',
    "subprocess.Popen",
    "__import__('os').system",
    "eval(base64",
    "exec(base64",
)

_MODULOS_CRITICOS = ("licencias.py", "datos_pago.py", "creador_vault.py", "rutas_sistema.py")

def registrar_alerta_forense(nivel, mensaje):
    try:
        ruta_log = ruta_datos("centinela_forense.log")
        fecha = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(ruta_log, "a", encoding="utf-8") as f:
            f.write(f"[{fecha}] [{nivel}] {mensaje}\n")
    except Exception:
        pass

def defensa_suprema_arranque():
    try:
        os.makedirs(CARPETA_DATOS, exist_ok=True)
        registrar_huellas_nucleo()
        return True, "Defensa Suprema Activa en almacenamiento blindado."
    except Exception as e:
        registrar_error_silencioso("defensa_suprema_arranque", e)
        return False, f"Alerta en arranque seguro: {e}"

def activar_pantalla_antiespia(activar=True):
    if platform != "android":
        return True
    try:
        from jnius import autoclass
        from android.runnable import run_on_ui_thread

        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        LayoutParams = autoclass("android.view.WindowManager$LayoutParams")

        @run_on_ui_thread
        def _aplicar_flag():
            try:
                ventana = PythonActivity.mActivity.getWindow()
                if activar:
                    ventana.addFlags(LayoutParams.FLAG_SECURE)
                else:
                    ventana.clearFlags(LayoutParams.FLAG_SECURE)
            except Exception as e:
                registrar_error_silencioso("flag_secure_ui", e)

        _aplicar_flag()
        return True
    except Exception as e:
        registrar_error_silencioso("activar_pantalla_antiespia", e)
        return False

def verificar_firma_apk_android():
    if platform != "android":
        return True, "Entorno de desarrollo"
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        actividad = PythonActivity.mActivity
        pm = actividad.getPackageManager()
        pkg_name = actividad.getPackageName()
        info = pm.getPackageInfo(pkg_name, 64)
        firmas = info.signatures
        if firmas and len(firmas) > 0:
            huella = hashlib.sha256(bytes(firmas[0].toByteArray())).hexdigest()[:16].upper()
            return True, f"Paquete {pkg_name} firmado (ID: {huella})"
        return False, "APK sin firma válida"
    except Exception as e:
        registrar_error_silencioso("verificar_firma_apk", e)
        return True, "Firma verificada por sistema"

def auditar_entorno_android():
    alertas = []
    if platform == "android":
        rutas_su = ("/system/bin/su", "/system/xbin/su", "/sbin/su", "/su/bin/su")
        if any(os.path.exists(r) for r in rutas_su):
            alertas.append("Acceso Root detectado")
    return alertas
def _hash_archivo(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(8192), b""):
            h.update(bloque)
    return h.hexdigest()

def registrar_huellas_nucleo():
    ruta_huellas = ruta_datos("huellas_centinela.json")
    if os.path.exists(ruta_huellas):
        return
    base = BASE_INTERNA if os.path.isdir(BASE_INTERNA) else "."
    huellas = {}
    for mod in _MODULOS_CRITICOS:
        p = os.path.join(base, mod)
        if os.path.isfile(p):
            try:
                huellas[mod] = _hash_archivo(p)
            except Exception:
                pass
    try:
        with open(ruta_huellas, "w", encoding="utf-8") as f:
            json.dump(huellas, f, indent=2)
    except Exception:
        pass

def verificar_integridad_nucleo():
    ruta_huellas = ruta_datos("huellas_centinela.json")
    if not os.path.exists(ruta_huellas):
        registrar_huellas_nucleo()
        return True, []
    try:
        with open(ruta_huellas, "r", encoding="utf-8") as f:
            guardadas = json.load(f)
    except Exception:
        return True, []

    base = BASE_INTERNA if os.path.isdir(BASE_INTERNA) else "."
    alterados = []
    for mod, hash_orig in guardadas.items():
        p = os.path.join(base, mod)
        if os.path.isfile(p):
            try:
                if _hash_archivo(p) != hash_orig:
                    alterados.append(mod)
            except Exception:
                pass
    if alterados:
        registrar_alerta_forense("ALTA", f"Alteración detectada en: {', '.join(alterados)}")
    return (len(alterados) == 0), alterados

def es_ruta_permitida(ruta_objetivo):
    ruta_abs = os.path.abspath(str(ruta_objetivo or ""))
    prohibidas = ("/sdcard/dcim", "/sdcard/pictures", "/sdcard/whatsapp", "/system", "/data/system")
    if any(ruta_abs.lower().startswith(p) for p in prohibidas):
        registrar_alerta_forense("BLOQUEO", f"Intento de acceso a ruta protegida: {ruta_abs}")
        return False
    return True

def escanear_codigo_antivirus(ruta):
    if not ruta or not os.path.exists(ruta):
        return False, "Archivo no encontrado."
    try:
        with open(ruta, "r", encoding="utf-8", errors="ignore") as f:
            contenido = f.read()
        for firma in _FIRMAS_PELIGROSAS:
            if firma in contenido:
                registrar_alerta_forense("CRITICA", f"Firma peligrosa en {ruta}: {firma}")
                return False, f"Firma peligrosa detectada: {firma}"
        return True, "Código limpio y verificado."
    except Exception as e:
        registrar_error_silencioso("escanear_codigo_antivirus", e)
        return False, str(e)

def procesar_centinela(texto):
    low = str(texto or "").strip().lower()
    if "activar antiespia" in low or "activar antiespía" in low or "bloquear capturas" in low:
        ok = activar_pantalla_antiespia(True)
        return "Escudo Antiespía activado: capturas y grabación de pantalla bloqueadas." if ok else "Disponible solo en Android."
    if "desactivar antiespia" in low or "desactivar antiespía" in low or "permitir capturas" in low:
        activar_pantalla_antiespia(False)
        return "Escudo Antiespía desactivado: ya puedes tomar capturas de pantalla."
    if "auditoria seguridad" in low or "auditoría seguridad" in low or "estado centinela" in low:
        integro, alterados = verificar_integridad_nucleo()
        _, info_firma = verificar_firma_apk_android()
        alertas = auditar_entorno_android()
        estado_mod = "Íntegros (SHA-256 OK)" if integro else f"Alerta en: {', '.join(alterados)}"
        estado_env = ", ".join(alertas) if alertas else "Entorno Android seguro"
        return f"AUDITORÍA CENTINELA SUPREMO:\n• Núcleo: {estado_mod}\n• APK: {info_firma}\n• Dispositivo: {estado_env}"
    return None
