import os, re, json, threading, urllib.parse, webbrowser, traceback
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.uix.image import Image
from kivy.uix.widget import Widget
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.core.window import Window
from kivy.core.clipboard import Clipboard
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.utils import platform

Window.clearcolor = (0.03, 0.05, 0.09, 1)

def _forzar_vertical_android():
    if platform == "android":
        try:
            from jnius import autoclass
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            ActivityInfo = autoclass("android.content.pm.ActivityInfo")
            PythonActivity.mActivity.setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_PORTRAIT)
        except Exception:
            pass

def _aplicar_tarjeta(widget, bg, borde, radio=14, grosor=1.1):
    with widget.canvas.before:
        Color(*bg)
        rect = RoundedRectangle(pos=widget.pos, size=widget.size, radius=[dp(radio)])
        Color(*borde)
        line = Line(rounded_rectangle=(widget.x, widget.y, widget.width, widget.height, dp(radio)), width=grosor)
    def _upd(*args):
        rect.pos = widget.pos
        rect.size = widget.size
        line.rounded_rectangle = (widget.x, widget.y, widget.width, widget.height, dp(radio))
    widget.bind(pos=_upd, size=_upd)

class BurbujaChat(BoxLayout):
    def __init__(self, bg, borde, **kwargs):
        super().__init__(orientation="vertical", size_hint_y=None, padding=[dp(14), dp(10)], spacing=dp(8), **kwargs)
        self.bind(minimum_height=self.setter("height"))
        _aplicar_tarjeta(self, bg=bg, borde=(*borde[:3], 0.45), radio=16, grosor=1.15)
class LiriaApp(App):
    def build(self):
        _forzar_vertical_android()
        self.title = "Liria AI 1000x PRO"
        self.voz_activa = True
        self.charla_continua = False
        self.historial = ""
        self._procesando_msg = False
        self._burbuja_pensando = None
        self.perfil_activo = {"nombre": "Socio", "negocio": "Liria AI", "creador": False}
        self.raiz = BoxLayout(orientation="vertical")

        try:
            from pantalla_acceso import PantallaAccesoLiria
            self.raiz.add_widget(PantallaAccesoLiria(on_login_ok=self.iniciar_espacio_principal))
        except Exception:
            self.raiz.add_widget(self._crear_pantalla_error("Error al cargar PantallaAccesoLiria", traceback.format_exc()))

        return self.raiz

    def _crear_pantalla_error(self, titulo, detalle):
        sc = ScrollView()
        box = BoxLayout(orientation="vertical", padding=dp(16), size_hint_y=None)
        box.bind(minimum_height=box.setter("height"))
        lbl_t = Label(text=f"[b][color=#ff4444]{titulo}[/color][/b]", markup=True, size_hint_y=None, height=dp(40))
        lbl_d = Label(text=detalle, color=(1, 0.85, 0.85, 1), font_size="11sp", size_hint_y=None, halign="left", valign="top")
        lbl_d.bind(width=lambda inst, w: setattr(inst, "text_size", (w - dp(20), None)))
        lbl_d.bind(texture_size=lambda inst, ts: setattr(inst, "height", ts[1] + dp(20)))
        box.add_widget(lbl_t)
        box.add_widget(lbl_d)
        sc.add_widget(box)
        return sc

    def on_start(self):
        Clock.schedule_once(self._inicializar_servicios_seguros, 0.4)

    def _inicializar_servicios_seguros(self, dt):
        if platform == "android":
            try:
                from android.permissions import request_permissions, Permission
                request_permissions([
                    Permission.CAMERA,
                    Permission.RECORD_AUDIO,
                    Permission.READ_EXTERNAL_STORAGE,
                    Permission.WRITE_EXTERNAL_STORAGE,
                    "android.permission.READ_MEDIA_IMAGES",
                    "android.permission.POST_NOTIFICATIONS",
                ])
            except Exception:
                pass
        try:
            from permisos_android import solicitar_permisos_liria
            solicitar_permisos_liria()
        except Exception:
            pass

        try:
            from android_nativo import inicializar_tts_android
            inicializar_tts_android()
        except Exception:
            pass

        if platform != "android":
            try:
                from boveda_cripto import activar_watchdog_global
                from escudo_10000x import sanear_proyecto_completo
                from antivirus_supremo import barrer_todos_los_plugins
                activar_watchdog_global()
                sanear_proyecto_completo()
                barrer_todos_los_plugins()
            except Exception:
                pass

    def on_resume(self):
        _forzar_vertical_android()
        return True
    def alternar_voz(self, btn):
        self.voz_activa = not self.voz_activa
        btn.text = "Voz: ON" if self.voz_activa else "Voz: OFF"
        btn.bg_color = (0.06, 0.68, 0.48, 1) if self.voz_activa else (0.24, 0.28, 0.38, 1)
        try:
            from android_nativo import hablar_android, detener_voz_android
            if self.voz_activa:
                hablar_android("Voz activada.")
            else:
                self.charla_continua = False
                if hasattr(self, "b_hablar_live"):
                    self.b_hablar_live.text = "Hablar"
                    self.b_hablar_live.bg_color = (0.14, 0.46, 0.82, 1)
                detener_voz_android()
        except Exception:
            pass

    def alternar_charla_directa(self, btn):
        self.charla_continua = not self.charla_continua
        if self.charla_continua:
            self.voz_activa = True
            if hasattr(self, "b_voz_sw"):
                self.b_voz_sw.text = "Voz: ON"
                self.b_voz_sw.bg_color = (0.06, 0.68, 0.48, 1)
            btn.text = "En Vivo"
            btn.bg_color = (0.85, 0.22, 0.35, 1)
            self.agregar_chat("Liria AI", "Modo conversación directa activado. Háblame ahora...")
            self._activar_escucha_directa()
        else:
            btn.text = "Hablar"
            btn.bg_color = (0.14, 0.46, 0.82, 1)
            self.agregar_chat("Liria AI", "Modo conversación directa pausado.")

    def _activar_escucha_directa(self, dt=0):
        if platform == "android":
            try:
                from android.permissions import request_permissions, Permission
                request_permissions([Permission.RECORD_AUDIO])
            except Exception:
                pass
        try:
            from android_nativo import escuchar_voz_android
            escuchar_voz_android(self._recibir_voz_directa)
        except Exception as e:
            self.agregar_chat("Liria AI", f"Aviso micrófono: {e}")

    def _recibir_voz_directa(self, texto_reconocido):
        txt = (texto_reconocido or "").strip()
        if not txt:
            return
        if txt.lower() in ("detente", "para", "silencio", "cerrar voz", "apagar voz"):
            self.charla_continua = False
            if hasattr(self, "b_hablar_live"):
                self.b_hablar_live.text = "Hablar"
                self.b_hablar_live.bg_color = (0.14, 0.46, 0.82, 1)
            self.agregar_chat("Liria AI", "Conversación por voz detenida.")
            return
        self.accion_rapida(txt)

    def iniciar_espacio_principal(self, perfil):
        try:
            self.perfil_activo = perfil
            self.raiz.clear_widgets()

            from ui_botones import BotonPro
            from android_nativo import compartir_archivo_android
            from visor_manga_anime import abrir_visor_interno, abrir_galeria_liria

            self._BotonPro = BotonPro
            self._compartir_archivo = compartir_archivo_android
            self._abrir_visor = abrir_visor_interno
            self._abrir_galeria = abrir_galeria_liria

            try:
                from interfaz_pro_ui import crear_barra_navegacion_inferior
            except Exception:
                crear_barra_navegacion_inferior = lambda app: BoxLayout(size_hint_y=None, height=dp(1))

            try:
                from interfaz_pro_ui import mostrar_bienvenida_personalizada
            except Exception:
                mostrar_bienvenida_personalizada = lambda app: None

            try:
                from fabrica_apps_creador import abrir_panel_creador_supremo
            except Exception:
                abrir_panel_creador_supremo = lambda app: None

            try:
                from negocio_ui_rapida import obtener_barra_resumen_vivo, abrir_centro_tactil_negocio
            except Exception:
                obtener_barra_resumen_vivo = lambda: "[color=#10b981]Sistema Activo[/color]"
                abrir_centro_tactil_negocio = lambda *a: None

            try:
                from conciencia_viva import obtener_pulso_vital
            except Exception:
                obtener_pulso_vital = lambda p: (None, None)

            self._obtener_barra_resumen_vivo = obtener_barra_resumen_vivo
            self._obtener_pulso_vital = obtener_pulso_vital

            try:
                from centinela_supremo import activar_pantalla_antiespia
                activar_pantalla_antiespia()
            except Exception:
                pass
            cont = BoxLayout(orientation="vertical", padding=[dp(10), dp(8), dp(10), dp(8)], spacing=dp(8))

            header = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(52), padding=[dp(10), dp(6)], spacing=dp(6))
            _aplicar_tarjeta(header, bg=(0.06, 0.09, 0.16, 0.98), borde=(0.0, 0.85, 0.95, 0.35), radio=14)

            es_creador = bool(perfil.get("creador"))
            badge_rol = "CREADOR VIP" if es_creador else perfil.get("negocio", "EDICIÓN PRO")
            self.lbl_estado = Label(
                text=f"[b][color=#00f0ff]● LIRIA AI PRO[/color][/b]\n[size=11sp][color=#94a3b8]{perfil.get('nombre', 'Socio')} • {badge_rol}[/color][/size]",
                markup=True,
                font_size="13sp",
                halign="left",
                valign="middle",
            )
            self.lbl_estado.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
            header.add_widget(self.lbl_estado)

            self.b_hablar_live = BotonPro(text="Hablar", bg_color=(0.14, 0.46, 0.82, 1), size_hint_x=0.25, font_size="12sp")
            self.b_hablar_live.bind(on_press=self.alternar_charla_directa)
            header.add_widget(self.b_hablar_live)

            self.b_voz_sw = BotonPro(text="Voz: ON", bg_color=(0.06, 0.68, 0.48, 1), size_hint_x=0.25, font_size="12sp")
            self.b_voz_sw.bind(on_press=self.alternar_voz)
            header.add_widget(self.b_voz_sw)

            if es_creador:
                b_vip = BotonPro(text="VIP", bg_color=(0.55, 0.18, 0.85, 1), size_hint_x=0.18, font_size="12sp")
                b_vip.bind(on_press=lambda *a: abrir_panel_creador_supremo(self))
                header.add_widget(b_vip)
            else:
                b_pro = BotonPro(text="PRO", bg_color=(0.85, 0.55, 0.10, 1), size_hint_x=0.18, font_size="12sp")
                b_pro.bind(on_press=lambda *a: self.abrir_modal_licencia())
                header.add_widget(b_pro)

            cont.add_widget(header)

            pildora_vivo = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(28), padding=[dp(10), dp(2)])
            _aplicar_tarjeta(pildora_vivo, bg=(0.05, 0.08, 0.14, 0.9), borde=(0.18, 0.26, 0.40, 0.5), radio=10)
            self.lbl_barra_vivo = Label(text=obtener_barra_resumen_vivo(), markup=True, font_size="11sp")
            pildora_vivo.add_widget(self.lbl_barra_vivo)
            cont.add_widget(pildora_vivo)

            self.scroll = ScrollView(size_hint=(1, 1), bar_width=dp(3), bar_color=(0.0, 0.85, 0.95, 0.4))
            self.chat_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10), padding=[dp(2), dp(4)])
            self.chat_box.bind(minimum_height=self.chat_box.setter("height"))
            self.scroll.add_widget(self.chat_box)
            cont.add_widget(self.scroll)

            dock_modulos = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(40), spacing=dp(6))
            b_neg = BotonPro(text="Caja", bg_color=(0.06, 0.62, 0.45, 1), font_size="12sp")
            b_neg.bind(on_press=lambda *a: abrir_centro_tactil_negocio(self.accion_rapida, self.refrescar_barra))

            b_gal = BotonPro(text="Galería", bg_color=(0.12, 0.48, 0.82, 1), font_size="12sp")
            b_gal.bind(on_press=lambda *a: abrir_galeria_liria(self._compartir_archivo))

            b_pod = BotonPro(text="Poderes", bg_color=(0.36, 0.22, 0.72, 1), font_size="12sp")
            b_pod.bind(on_press=lambda *a: self.abrir_menu_poderes())

            b_lic = BotonPro(text="Licencia", bg_color=(0.75, 0.48, 0.10, 1), font_size="12sp")
            b_lic.bind(on_press=lambda *a: self.abrir_modal_licencia())

            dock_modulos.add_widget(b_neg)
            dock_modulos.add_widget(b_gal)
            dock_modulos.add_widget(b_pod)
            dock_modulos.add_widget(b_lic)
            cont.add_widget(dock_modulos)

            fila_in = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(48), spacing=dp(6))
            self.entrada = TextInput(
                hint_text="Escribe o habla con Liria...",
                multiline=False,
                font_size="14sp",
                padding=[dp(14), dp(13), dp(14), dp(13)],
                background_normal="",
                background_active="",
                background_color=(0.09, 0.13, 0.22, 1),
                foreground_color=(0.96, 0.98, 1, 1),
                hint_text_color=(0.52, 0.62, 0.78, 1),
                cursor_color=(0, 0.94, 1, 1),
            )
            self.entrada.bind(on_text_validate=self.enviar_mensaje)
            b_voz = BotonPro(text="Mic", bg_color=(0.15, 0.45, 0.78, 1), size_hint_x=0.22, font_size="12sp")
            b_voz.bind(on_press=lambda *a: self._activar_escucha_directa())
            b_env = BotonPro(text="Enviar", bg_color=(0.06, 0.72, 0.50, 1), size_hint_x=0.26, font_size="12sp")
            b_env.bind(on_press=self.enviar_mensaje)
            fila_in.add_widget(self.entrada)
            fila_in.add_widget(b_voz)
            fila_in.add_widget(b_env)
            cont.add_widget(fila_in)

            cont.add_widget(crear_barra_navegacion_inferior(self))
            self.raiz.add_widget(cont)

            saludo_ini = f"¡Hola {perfil.get('nombre', 'Socio')}! Estoy lista para ayudarte con tu negocio, arte o seguridad."
            self.agregar_chat("Liria AI", saludo_ini)
            if self.voz_activa:
                try:
                    from android_nativo import hablar_android
                    hablar_android(saludo_ini)
                except Exception:
                    pass

            if not perfil.get("creador"):
                Clock.schedule_once(lambda dt: mostrar_bienvenida_personalizada(self), 0.6)
            Clock.schedule_interval(self._pulso_background, 60)

        except Exception:
            self.raiz.clear_widgets()
            self.raiz.add_widget(self._crear_pantalla_error("Error en espacio principal", traceback.format_exc()))

    def refrescar_barra(self):
        if hasattr(self, "lbl_barra_vivo") and hasattr(self, "_obtener_barra_resumen_vivo"):
            self.lbl_barra_vivo.text = self._obtener_barra_resumen_vivo()

    def _pulso_background(self, dt):
        try:
            msg, _ = self._obtener_pulso_vital(self.perfil_activo)
            if msg:
                self.agregar_chat("Liria AI", msg)
                if self.voz_activa:
                    from android_nativo import hablar_android
                    hablar_android(msg)
        except Exception:
            pass

    def _bajar_scroll(self, dt=0):
        try:
            self.chat_box.do_layout()
            self.scroll.scroll_y = 0
        except Exception:
            pass

    def _mostrar_pensando(self):
        self._quitar_pensando()
        fila = BoxLayout(orientation="horizontal", size_hint_y=None)
        fila.bind(minimum_height=fila.setter("height"))
        burbuja = BurbujaChat(bg=(0.07, 0.11, 0.19, 0.85), borde=(0.0, 0.85, 0.95, 0.4), size_hint_x=0.75)
        lbl = Label(
            text="[i][color=#94a3b8]● Liria está procesando tu solicitud...[/color][/i]",
            markup=True,
            size_hint_y=None,
            height=dp(24),
            halign="left",
            valign="middle",
            font_size="12sp",
        )
        lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (w - dp(4), None)))
        burbuja.add_widget(lbl)
        fila.add_widget(burbuja)
        fila.add_widget(Widget(size_hint_x=0.25))
        self._burbuja_pensando = fila
        self.chat_box.add_widget(fila)
        Clock.schedule_once(self._bajar_scroll, 0.05)

    def _quitar_pensando(self):
        if self._burbuja_pensando is not None:
            try:
                self.chat_box.remove_widget(self._burbuja_pensando)
            except Exception:
                pass
            self._burbuja_pensando = None

    def agregar_chat(self, emisor, texto):
        if texto == "__LIMPIAR__":
            self.chat_box.clear_widgets()
            return
        ruta_img = None
        for pref in ("IMG_MANGA::", "IMG_BIZ::", "RECIBO_PNG::"):
            if texto.startswith(pref):
                partes = texto.split("::", 2)
                if len(partes) == 3:
                    ruta_img, texto = partes[1], partes[2]
                break

        es_usuario = emisor == "Tú"
        bg_burbuja = (0.08, 0.21, 0.28, 0.96) if es_usuario else (0.07, 0.11, 0.19, 0.98)
        borde_burbuja = (0.06, 0.78, 0.50, 1) if es_usuario else (0.0, 0.85, 0.95, 1)
        color_nombre = "#34d399" if es_usuario else "#38bdf8"

        fila = BoxLayout(orientation="horizontal", size_hint_y=None)
        fila.bind(minimum_height=fila.setter("height"))

        burbuja = BurbujaChat(bg=bg_burbuja, borde=borde_burbuja, size_hint_x=0.88 if not ruta_img else 0.96)
        lbl = Label(
            text=f"[b][color={color_nombre}]{emisor}[/color][/b]\n{texto}",
            markup=True,
            size_hint_y=None,
            halign="left",
            valign="top",
            font_size="13sp",
            color=(0.95, 0.98, 1, 1),
        )
        lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (w - dp(4), None)))
        lbl.bind(texture_size=lambda inst, ts: setattr(inst, "height", ts[1] + dp(4)))
        burbuja.add_widget(lbl)

        if ruta_img and os.path.exists(ruta_img):
            marco_img = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(280), padding=dp(4))
            _aplicar_tarjeta(marco_img, bg=(0.03, 0.05, 0.09, 1), borde=(0.0, 0.85, 0.95, 0.35), radio=10)
            img_w = Image(source=ruta_img, allow_stretch=True, keep_ratio=True)
            marco_img.add_widget(img_w)
            burbuja.add_widget(marco_img)

            fila_acciones = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(42), spacing=dp(8))
            b_ver = self._BotonPro(text="Abrir Estudio", bg_color=(0.36, 0.22, 0.75, 1), font_size="12sp")
            b_ver.bind(on_press=lambda *a, r=ruta_img: self._abrir_visor(r, self._compartir_archivo))
            b_sh = self._BotonPro(text="Compartir", bg_color=(0.06, 0.65, 0.45, 1), font_size="12sp")
            b_sh.bind(on_press=lambda *a, r=ruta_img: self._compartir_archivo(r))
            fila_acciones.add_widget(b_ver)
            fila_acciones.add_widget(b_sh)
            burbuja.add_widget(fila_acciones)

        if es_usuario:
            fila.add_widget(Widget(size_hint_x=0.12))
            fila.add_widget(burbuja)
        else:
            fila.add_widget(burbuja)
            fila.add_widget(Widget(size_hint_x=0.04 if ruta_img else 0.12))

        self.chat_box.add_widget(fila)
        Clock.schedule_once(self._bajar_scroll, 0.18)
    def accion_rapida(self, cmd):
        self.entrada.text = cmd
        self.enviar_mensaje()

    def enviar_mensaje(self, *args):
        if self._procesando_msg:
            return
        txt = self.entrada.text.strip()
        if not txt:
            return
        self.entrada.text = ""
        self.agregar_chat("Tú", txt)

        if txt.lower() in ("respaldo", "crear respaldo", "guardar respaldo", "guardar memoria"):
            self._procesando_msg = True
            self._mostrar_pensando()
            def _hacer_respaldo():
                try:
                    from respaldo_usuario import crear_respaldo_liria
                    _, msg_resp = crear_respaldo_liria()
                except Exception as e:
                    msg_resp = f"Error al crear respaldo: {e}"
                Clock.schedule_once(lambda dt: self._mostrar_respuesta(msg_resp), 0)
            threading.Thread(target=_hacer_respaldo, daemon=True).start()
            return

        from licencias import verificar_licencia, usos_gratis_restantes, registrar_uso_gratis
        activa, _ = verificar_licencia()
        if not activa and not self.perfil_activo.get("creador"):
            rest = usos_gratis_restantes()
            if rest <= 0:
                self.agregar_chat("Liria PRO", "Has alcanzado el límite de prueba gratuita. Toca 'Licencia' abajo para activar tu acceso.")
                self.abrir_modal_licencia()
                return
            registrar_uso_gratis()

        self._procesando_msg = True
        self._mostrar_pensando()

        def _procesar():
            try:
                from asistente_ia import responder_comando
                resp = responder_comando(txt, self.historial, self.perfil_activo)
            except Exception as e:
                resp = f"Error en núcleo IA: {e}"
            self.historial = (self.historial + f"\nU:{txt}\nL:{resp}")[-1200:]
            Clock.schedule_once(lambda dt: self._mostrar_respuesta(resp), 0)

        threading.Thread(target=_procesar, daemon=True).start()

    def _mostrar_respuesta(self, resp):
        self._procesando_msg = False
        self._quitar_pensando()
        self.agregar_chat("Liria AI", resp)
        self.refrescar_barra()

        if self.voz_activa:
            try:
                from android_nativo import hablar_android
                hablar_android(resp)
            except Exception:
                pass

        if isinstance(resp, str) and resp.startswith("IMG_MANGA::"):
            partes = resp.split("::", 2)
            if len(partes) == 3 and os.path.exists(partes[1]):
                Clock.schedule_once(lambda dt, r=partes[1]: self._abrir_visor(r, self._compartir_archivo), 0.35)
                return

        if self.charla_continua:
            palabras = len(str(resp).split())
            espera = min(11.0, max(2.8, palabras * 0.36))
            Clock.schedule_once(self._activar_escucha_directa, espera)

    def abrir_menu_poderes(self):
        from catalogo_poderes import PODERES_CATEGORIAS
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        sc = ScrollView()
        grid = GridLayout(cols=2, spacing=dp(8), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        pop = Popup(title="Superpoderes Liria AI 1000x", content=box, size_hint=(0.95, 0.86))
        for nom, cmd in PODERES_CATEGORIAS:
            b = self._BotonPro(text=nom, bg_color=(0.12, 0.22, 0.40, 1), size_hint_y=None, height=dp(46), font_size="12sp")
            b.bind(on_press=lambda inst, c=cmd: (pop.dismiss(), self.accion_rapida(c)))
            grid.add_widget(b)
        sc.add_widget(grid)
        box.add_widget(sc)
        b_c = self._BotonPro(text="Cerrar", bg_color=(0.45, 0.20, 0.28, 1), size_hint_y=None, height=dp(44))
        b_c.bind(on_press=pop.dismiss)
        box.add_widget(b_c)
        pop.open()

    def abrir_modal_licencia(self):
        from licencias import activar_con_clave, detalle_licencia_actual
        from datos_pago import PAGO_DATA, obtener_texto_pago_completo, obtener_texto_copiar_pago
        box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        box.add_widget(Label(text=f"[b]Estado:[/b] {detalle_licencia_actual()}\n\n{obtener_texto_pago_completo()}", markup=True, font_size="12sp", halign="center"))
        inp_k = TextInput(hint_text="Pega aquí tu clave LIRIA-VIP-...", multiline=False, size_hint_y=None, height=dp(44))
        box.add_widget(inp_k)
        fila = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(44), spacing=dp(6))
        b_act = self._BotonPro(text="Activar Clave", bg_color=(0.06, 0.72, 0.50, 1))
        b_cop = self._BotonPro(text="Copiar Pago", bg_color=(0.15, 0.45, 0.80, 1))
        b_wa = self._BotonPro(text="Capture WA", bg_color=(0.10, 0.65, 0.35, 1))
        fila.add_widget(b_act); fila.add_widget(b_cop); fila.add_widget(b_wa)
        box.add_widget(fila)
        pop = Popup(title="Activación Liria AI 1000x PRO", content=box, size_hint=(0.95, 0.84))
        b_act.bind(on_press=lambda *a: (self.agregar_chat("Licencia", activar_con_clave(inp_k.text)[1]), pop.dismiss()))
        b_cop.bind(on_press=lambda *a: Clipboard.copy(obtener_texto_copiar_pago()))
        b_wa.bind(on_press=lambda *a: webbrowser.open("https://" + f"wa.me/{PAGO_DATA['wa_num']}?text={urllib.parse.quote('Hola, envío comprobante para activar Liria AI 1000x PRO')}"))
        pop.open()

if __name__ == "__main__":
    LiriaApp().run()
