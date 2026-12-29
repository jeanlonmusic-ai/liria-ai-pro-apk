import os
from kivy.utils import platform
from rutas_sistema import registrar_error_silencioso

_ORBE_VIEW = None
_WINDOW_MANAGER = None

def orbe_esta_activo():
    return _ORBE_VIEW is not None

def _tiene_permiso_overlay():
    if platform != "android":
        return False
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Settings = autoclass("android.provider.Settings")
        return bool(Settings.canDrawOverlays(PythonActivity.mActivity))
    except Exception:
        return False

def _abrir_permiso_overlay():
    try:
        from permisos_android import solicitar_permiso_superposicion
        return solicitar_permiso_superposicion()
    except Exception as e:
        return f"Activa el permiso 'Mostrar sobre otras apps' en Ajustes: {e}"

def activar_orbe_flotante(mensaje_estado="Liria Activa"):
    global _ORBE_VIEW, _WINDOW_MANAGER
    if platform != "android":
        return "El Orbe Flotante nativo funciona en dispositivos Android."

    if not _tiene_permiso_overlay():
        return _abrir_permiso_overlay()

    if _ORBE_VIEW is not None:
        return "El Orbe Flotante de Liria ya está activo en tu pantalla."

    try:
        from jnius import autoclass, PythonJavaClass, java_method
        from android.runnable import run_on_ui_thread

        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Context = autoclass("android.content.Context")
        WindowManager = autoclass("android.view.WindowManager")
        LayoutParams = autoclass("android.view.WindowManager$LayoutParams")
        PixelFormat = autoclass("android.graphics.PixelFormat")
        Gravity = autoclass("android.view.Gravity")
        TextView = autoclass("android.widget.TextView")
        GradientDrawable = autoclass("android.graphics.drawable.GradientDrawable")
        Color = autoclass("android.graphics.Color")
        BuildVersion = autoclass("android.os.Build$VERSION")

        class _OrbeClickListener(PythonJavaClass):
            __javainterfaces__ = ["android/view/View$OnClickListener"]
            __javacontext__ = "app"

            @java_method("(Landroid/view/View;)V")
            def onClick(self, view):
                try:
                    from dsp_vocal_liria import hablar_con_cuerdas_vocales
                    hablar_con_cuerdas_vocales("Aquí estoy contigo. Dime qué necesitas.", es_creador=True, con_gesto=True)
                except Exception:
                    pass
                try:
                    act = PythonActivity.mActivity
                    pm = act.getPackageManager()
                    intent = pm.getLaunchIntentForPackage(act.getPackageName())
                    if intent is not None:
                        act.startActivity(intent)
                except Exception:
                    pass

        @run_on_ui_thread
        def _crear_en_ui():
            global _ORBE_VIEW, _WINDOW_MANAGER
            try:
                act = PythonActivity.mActivity
                ctx = act.getApplicationContext()
                wm = act.getSystemService(Context.WINDOW_SERVICE)

                orbe = TextView(ctx)
                orbe.setText("L")
                orbe.setTextSize(18.0)
                orbe.setTextColor(Color.parseColor("#00F0FF"))
                orbe.setGravity(Gravity.CENTER)

                fondo = GradientDrawable()
                fondo.setShape(GradientDrawable.OVAL)
                fondo.setColor(Color.parseColor("#E6080D18"))
                fondo.setStroke(5, Color.parseColor("#00F0FF"))
                orbe.setBackground(fondo)

                tipo_ventana = (
                    LayoutParams.TYPE_APPLICATION_OVERLAY
                    if BuildVersion.SDK_INT >= 26
                    else LayoutParams.TYPE_PHONE
                )
                params = LayoutParams(
                    138,
                    138,
                    tipo_ventana,
                    LayoutParams.FLAG_NOT_FOCUSABLE | LayoutParams.FLAG_LAYOUT_IN_SCREEN,
                    PixelFormat.TRANSLUCENT,
                )
                params.gravity = Gravity.TOP | Gravity.END
                params.x = 28
                params.y = 260

                listener = _OrbeClickListener()
                orbe._liria_listener = listener
                orbe.setOnClickListener(listener)

                wm.addView(orbe, params)
                _ORBE_VIEW = orbe
                _WINDOW_MANAGER = wm
            except Exception as err:
                registrar_error_silencioso("orbe_crear_ui", err)

        _crear_en_ui()
        return f"Orbe Flotante de Liria desplegado en pantalla ({mensaje_estado}). Tócalo desde cualquier app para llamarme."
    except Exception as e:
        registrar_error_silencioso("activar_orbe_flotante", e)
        return f"No pude desplegar el Orbe Flotante: {e}"

def desactivar_orbe_flotante():
    global _ORBE_VIEW, _WINDOW_MANAGER
    if _ORBE_VIEW is None:
        return "El Orbe Flotante no está activo en este momento."

    if platform == "android":
        try:
            from android.runnable import run_on_ui_thread

            @run_on_ui_thread
            def _quitar_en_ui():
                global _ORBE_VIEW, _WINDOW_MANAGER
                try:
                    if _WINDOW_MANAGER is not None and _ORBE_VIEW is not None:
                        _WINDOW_MANAGER.removeView(_ORBE_VIEW)
                except Exception:
                    pass
                _ORBE_VIEW = None
                _WINDOW_MANAGER = None

            _quitar_en_ui()
            return "Orbe Flotante guardado en el núcleo."
        except Exception as e:
            registrar_error_silencioso("desactivar_orbe_flotante", e)
    _ORBE_VIEW = None
    _WINDOW_MANAGER = None
    return "Orbe Flotante desactivado."

def procesar_orbe_flotante(texto):
    low = str(texto or "").strip().lower()
    if any(p in low for p in ("activa el orbe", "activar orbe", "orbe flotante", "muestra el orbe", "sal a pantalla")):
        return activar_orbe_flotante()
    if any(p in low for p in ("oculta el orbe", "ocultar orbe", "quita el orbe", "quitar orbe", "cierra el orbe")):
        return desactivar_orbe_flotante()
    return None

