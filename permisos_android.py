import os
import json
import time
from kivy.utils import platform
from rutas_sistema import ruta_datos, registrar_error_silencioso

_ESTADO_PERMISOS = {}
_ARCHIVO_HISTORIAL_PERMISOS = ruta_datos("permisos_estado.json")


def _cargar_historial_permisos():
    if os.path.exists(_ARCHIVO_HISTORIAL_PERMISOS):
        try:
            with open(_ARCHIVO_HISTORIAL_PERMISOS, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except Exception:
            pass
    return {}


def _guardar_historial_permisos(data):
    try:
        with open(_ARCHIVO_HISTORIAL_PERMISOS, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def obtener_lista_permisos_android():
    from android.permissions import Permission
    from android import api_version

    permisos = [
        Permission.CAMERA,
        Permission.RECORD_AUDIO,
        Permission.INTERNET,
        Permission.ACCESS_NETWORK_STATE,
    ]

    if api_version >= 33:
        permisos.extend([
            "android.permission.POST_NOTIFICATIONS",
            "android.permission.READ_MEDIA_IMAGES",
            "android.permission.READ_MEDIA_VIDEO",
            "android.permission.READ_MEDIA_AUDIO",
        ])
    else:
        permisos.extend([
            Permission.READ_EXTERNAL_STORAGE,
            Permission.WRITE_EXTERNAL_STORAGE,
        ])

    return permisos


def _lanzar_request_ui(lista_permisos, callback):
    from android.permissions import request_permissions
    from android.runnable import run_on_ui_thread

    @run_on_ui_thread
    def _ejecutar():
        try:
            request_permissions(lista_permisos, callback)
        except Exception as err:
            registrar_error_silencioso("request_permissions_ui", err)

    _ejecutar()


def solicitar_permisos_liria(on_completado=None):
    if platform != "android":
        if callable(on_completado):
            on_completado({})
        return

    try:
        from android.permissions import check_permission

        permisos = obtener_lista_permisos_android()
        faltantes = [p for p in permisos if not check_permission(p)]

        if not faltantes:
            for p in permisos:
                _ESTADO_PERMISOS[p] = True
            if callable(on_completado):
                on_completado(dict(_ESTADO_PERMISOS))
            return

        hist = _cargar_historial_permisos()
        ahora = int(time.time())
        for p in faltantes:
            reg = hist.get(p, {"intentos": 0, "ultimo_ts": 0})
            reg["intentos"] = int(reg.get("intentos", 0)) + 1
            reg["ultimo_ts"] = ahora
            hist[p] = reg
        _guardar_historial_permisos(hist)

        def al_responder(permissions, grants):
            for perm, concedido in zip(permissions, grants):
                _ESTADO_PERMISOS[perm] = bool(concedido)
            if callable(on_completado):
                try:
                    on_completado(dict(_ESTADO_PERMISOS))
                except Exception as cb_err:
                    registrar_error_silencioso("permisos_callback", cb_err)

        _lanzar_request_ui(faltantes, al_responder)
    except Exception as e:
        registrar_error_silencioso("solicitar_permisos_liria", e)


def asegurar_permiso_para(funcion_o_modulo, on_resultado=None):
    if platform != "android":
        if callable(on_resultado):
            on_resultado(True)
        return True

    try:
        from android.permissions import check_permission, Permission
        from android import api_version

        clave = str(funcion_o_modulo or "").strip().lower()
        necesarios = []

        if clave in ("camara", "camera", "iris", "biometria", "cedula", "foto"):
            necesarios = [Permission.CAMERA]
        elif clave in ("voz", "microfono", "mic", "audio"):
            necesarios = [Permission.RECORD_AUDIO]
        elif clave in ("galeria", "manga", "anime", "guardar", "archivos"):
            if api_version >= 33:
                necesarios = [
                    "android.permission.READ_MEDIA_IMAGES",
                    "android.permission.READ_MEDIA_VIDEO",
                    "android.permission.READ_MEDIA_AUDIO",
                ]
            else:
                necesarios = [
                    Permission.READ_EXTERNAL_STORAGE,
                    Permission.WRITE_EXTERNAL_STORAGE,
                ]
        elif clave in ("notificaciones", "alertas"):
            if api_version >= 33:
                necesarios = ["android.permission.POST_NOTIFICATIONS"]

        faltantes = [p for p in necesarios if not check_permission(p)]
        if not faltantes:
            if callable(on_resultado):
                on_resultado(True)
            return True

        hist = _cargar_historial_permisos()
        bloqueados_permanente = all(int(hist.get(p, {}).get("intentos", 0)) >= 3 for p in faltantes)
        if bloqueados_permanente:
            abrir_ajustes_permisos_app()
            if callable(on_resultado):
                on_resultado(False)
            return False

        for p in faltantes:
            reg = hist.get(p, {"intentos": 0, "ultimo_ts": 0})
            reg["intentos"] = int(reg.get("intentos", 0)) + 1
            reg["ultimo_ts"] = int(time.time())
            hist[p] = reg
        _guardar_historial_permisos(hist)

        def _cb(perms, grants):
            ok_todo = all(grants) if grants else False
            if callable(on_resultado):
                try:
                    on_resultado(ok_todo)
                except Exception:
                    pass

        _lanzar_request_ui(faltantes, _cb)
        return False
    except Exception as e:
        registrar_error_silencioso("asegurar_permiso_para", e)
        return False
def tiene_permiso(nombre_corto):
    if platform != "android":
        return True
    try:
        from android.permissions import check_permission, Permission

        mapa = {
            "camara": Permission.CAMERA,
            "camera": Permission.CAMERA,
            "iris": Permission.CAMERA,
            "microfono": Permission.RECORD_AUDIO,
            "voz": Permission.RECORD_AUDIO,
            "audio": Permission.RECORD_AUDIO,
            "notificaciones": "android.permission.POST_NOTIFICATIONS",
            "imagenes": "android.permission.READ_MEDIA_IMAGES",
            "videos": "android.permission.READ_MEDIA_VIDEO",
        }
        perm = mapa.get(str(nombre_corto).strip().lower(), nombre_corto)
        return bool(check_permission(perm))
    except Exception:
        return False


def tiene_acceso_total_archivos():
    if platform != "android":
        return True
    try:
        from android import api_version
        if api_version < 30:
            return True
        from jnius import autoclass
        Environment = autoclass("android.os.Environment")
        return bool(Environment.isExternalStorageManager())
    except Exception:
        return False


def solicitar_acceso_total_archivos():
    if platform != "android":
        return "Disponible solo en Android."
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Settings = autoclass("android.provider.Settings")
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")

        actividad = PythonActivity.mActivity
        uri = Uri.fromParts("package", actividad.getPackageName(), None)
        intent = Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION, uri)
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        actividad.startActivity(intent)
        return "Abriendo permiso de acceso total a Descargas y archivos..."
    except Exception as e:
        registrar_error_silencioso("solicitar_acceso_total_archivos", e)
        return abrir_ajustes_permisos_app()


def tiene_permiso_superposicion():
    if platform != "android":
        return True
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Settings = autoclass("android.provider.Settings")
        return bool(Settings.canDrawOverlays(PythonActivity.mActivity))
    except Exception:
        return False


def solicitar_permiso_superposicion():
    if platform != "android":
        return "Disponible solo en Android."
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Settings = autoclass("android.provider.Settings")
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")

        actividad = PythonActivity.mActivity
        uri = Uri.fromParts("package", actividad.getPackageName(), None)
        intent = Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, uri)
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        actividad.startActivity(intent)
        return "Abriendo configuración para permitir mostrar sobre otras apps..."
    except Exception as e:
        registrar_error_silencioso("solicitar_permiso_superposicion", e)
        return abrir_ajustes_permisos_app()


def solicitar_ignorar_optimizacion_bateria():
    if platform != "android":
        return "Disponible solo en Android."
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Settings = autoclass("android.provider.Settings")
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")

        actividad = PythonActivity.mActivity
        uri = Uri.fromParts("package", actividad.getPackageName(), None)
        intent = Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, uri)
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        actividad.startActivity(intent)
        return "Abriendo ajuste de batería para mantener a Liria AI activa sin cortes..."
    except Exception as e:
        registrar_error_silencioso("solicitar_ignorar_optimizacion_bateria", e)
        return abrir_ajustes_permisos_app()


def abrir_ajustes_permisos_app():
    if platform != "android":
        return "Disponible solo en dispositivos Android."
    try:
        from jnius import autoclass

        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Settings = autoclass("android.provider.Settings")
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")

        actividad = PythonActivity.mActivity
        uri = Uri.fromParts("package", actividad.getPackageName(), None)
        intent = Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, uri)
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        actividad.startActivity(intent)
        return "Abriendo ajustes de permisos de Liria AI..."
    except Exception as e:
        registrar_error_silencioso("abrir_ajustes_permisos_app", e)
        return f"No se pudo abrir ajustes: {e}"


def diagnosticar_permisos_criticos():
    if platform != "android":
        return True, []
    faltantes = []
    if not tiene_permiso("camara"):
        faltantes.append("Cámara (Iris / Biometría)")
    if not tiene_permiso("microfono"):
        faltantes.append("Micrófono (Voz en vivo)")
    if not tiene_permiso("imagenes") and not tiene_acceso_total_archivos():
        faltantes.append("Galería / Descargas (Estudio Manga y Anime)")
    return (len(faltantes) == 0), faltantes


def reparar_permisos_pendientes():
    if platform != "android":
        return "Todos los permisos operativos en modo escritorio."
    solicitar_permisos_liria()
    if not tiene_acceso_total_archivos():
        return solicitar_acceso_total_archivos()
    if not tiene_permiso_superposicion():
        return solicitar_permiso_superposicion()
    return "Todos los permisos críticos y especiales están concedidos y activos."


def resumen_permisos_android():
    if platform != "android":
        return "PERMISOS: Modo escritorio activo (sin restricciones de Android)."
    try:
        from android.permissions import check_permission

        permisos = obtener_lista_permisos_android()
        lineas = ["ESTADO DE PERMISOS ANDROID:"]
        for p in permisos:
            etiqueta = p.split(".")[-1]
            ok = check_permission(p)
            lineas.append(f"• {etiqueta}: {'CONCEDIDO' if ok else 'PENDIENTE'}")

        sd_ok = tiene_acceso_total_archivos()
        ov_ok = tiene_permiso_superposicion()
        lineas.append(f"• ACCESO_DESCARGAS_SD: {'CONCEDIDO' if sd_ok else 'PENDIENTE'}")
        lineas.append(f"• SUPERPOSICION_APPS: {'CONCEDIDO' if ov_ok else 'PENDIENTE'}")

        todo_ok, faltantes = diagnosticar_permisos_criticos()
        if not todo_ok:
            lineas.append("\nPendientes críticos: " + ", ".join(faltantes))
        return "\n".join(lineas)
    except Exception as e:
        registrar_error_silencioso("resumen_permisos_android", e)
        return f"No se pudo consultar el estado de permisos: {e}"


def procesar_permisos_android(texto):
    low = str(texto or "").strip().lower()
    if any(p in low for p in ("estado permisos", "ver permisos", "revisar permisos", "diagnostico permisos")):
        return resumen_permisos_android()
    if any(p in low for p in ("reparar permisos", "activar todos los permisos")):
        return reparar_permisos_pendientes()
    if any(p in low for p in ("pedir permisos", "solicitar permisos", "activar permisos")):
        solicitar_permisos_liria()
        return "Solicitando permisos nativos de cámara, micrófono y multimedia..."
    if any(p in low for p in ("permiso almacenamiento", "permiso descargas", "acceso archivos")):
        return solicitar_acceso_total_archivos()
    if any(p in low for p in ("permiso superposicion", "permiso superposición", "mostrar sobre otras apps")):
        return solicitar_permiso_superposicion()
    if any(p in low for p in ("optimizacion bateria", "optimización batería", "segundo plano bateria")):
        return solicitar_ignorar_optimizacion_bateria()
    if any(p in low for p in ("ajustes de permisos", "ajustes app", "configurar permisos")):
        return abrir_ajustes_permisos_app()
    return None
