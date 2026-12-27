import os, re, json, threading, urllib.parse, webbrowser, traceback
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.uix.image import Image
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.core.window import Window
from kivy.core.clipboard import Clipboard
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.utils import platform

Window.clearcolor = (0.04, 0.06, 0.11, 1)

def _forzar_vertical_android():
    if platform == "android":
        try:
            from jnius import autoclass
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            ActivityInfo = autoclass("android.content.pm.ActivityInfo")
            PythonActivity.mActivity.setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_PORTRAIT)
        except Exception:
            pass

class BurbujaChat(BoxLayout):
    def __init__(self, bg, borde, **kwargs):
        super().__init__(orientation="vertical", size_hint_y=None, padding=[dp(12), dp(8)], spacing=dp(6), **kwargs)
        self.bind(minimum_height=self.setter("height"))
        with self.canvas.before:
            self._c_bg = Color(*bg)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(14)])
            self._c_bd = Color(*borde[:3], 0.45)
            self._line = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(14)), width=1.1)
        self.bind(pos=self._upd, size=self._upd)

    def _upd(self, *args):
        self._rect.pos = self.pos
        self._rect.size = self.size
        self._line.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(14))

class LiriaApp(App):
    def build(self):
        _forzar_vertical_android()
        self.title = "Liria AI 1000x PRO"
        self.voz_activa = False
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
        Clock.schedule_once(self._inicializar_servicios_seguros, 0.5)

    def _inicializar_servicios_seguros(self, dt):
        try:
            from permisos_android import solicitar_permisos_liria
            solicitar_permisos_liria()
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
        btn.bg_color = (0.06, 0.72, 0.50, 1) if self.voz_activa else (0.25, 0.30, 0.42, 1)
