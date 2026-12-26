from kivy.utils import platform

def solicitar_permisos_liria():
    if platform != "android":
        print("[PERMISOS] Modo PC detectado, omitiendo solicitud nativa.")
        return

    try:
        from android.permissions import request_permissions, Permission
        from android import api_version

        permisos = [
            Permission.RECORD_AUDIO,
            Permission.INTERNET,
            Permission.ACCESS_NETWORK_STATE,
        ]

        # Android 13 (API 33) y Android 14 (API 34) usan permisos granulares de medios y notificaciones
        if api_version >= 33:
            permisos.extend([
                "android.permission.POST_NOTIFICATIONS",
                "android.permission.READ_MEDIA_IMAGES",
                "android.permission.READ_MEDIA_AUDIO",
            ])
        else:
            permisos.extend([
                Permission.READ_EXTERNAL_STORAGE,
                Permission.WRITE_EXTERNAL_STORAGE,
            ])

        def al_responder(permissions, grants):
            for perm, concedido in zip(permissions, grants):
                estado = "CONCEDIDO" if concedido else "DENEGADO"
                print(f"[PERMISOS] {perm}: {estado}")

        request_permissions(permisos, al_responder)
    except Exception as e:
        print(f"[PERMISOS] Error al solicitar permisos: {e}")
