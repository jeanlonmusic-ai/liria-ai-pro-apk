import os, json
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.textinput import TextInput
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.utils import platform

C_TARJETA = (0.09, 0.13, 0.22, 0.96)
C_CIAN = (0.0, 0.85, 0.95, 1)
C_ESMERALDA = (0.06, 0.78, 0.50, 1)
C_VIOLETA = (0.58, 0.32, 0.96, 1)
C_ROJO = (0.90, 0.22, 0.34, 1)
C_DORADO = (0.95, 0.72, 0.15, 1)

def _ruta_perfil_ui():
    if platform == "android":
        try:
            from android.storage import app_storage_path
            return os.path.join(app_storage_path(), "perfil_usuario_liria.json")
        except Exception:
            pass
    return "perfil_usuario_liria.json"

class TarjetaModerna(BoxLayout):
    def __init__(self, bg=C_TARJETA, borde=C_CIAN, radio=14, **kwargs):
        super().__init__(**kwargs)
        self.radio = dp(radio)
        with self.canvas.before:
            self._c_bg = Color(*bg)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self.radio])
            self._c_bd = Color(*borde[:3], 0.45)
            self._line = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, self.radio), width=1.1)
        self.bind(pos=self._upd, size=self._upd)

    def _upd(self, *args):
        self._rect.pos = self.pos
        self._rect.size = self.size
        self._line.rounded_rectangle = (self.x, self.y, self.width, self.height, self.radio)

class BotonPro(Button):
    def __init__(self, color_base=None, bg_color=None, radio=12, **kwargs):
        super().__init__(**kwargs)
        base = bg_color or color_base or C_CIAN
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.bold = True
        self.color = (1, 1, 1, 1)
        self.radio = dp(radio)
        self.c_normal = base
        self.c_press = (base[0]*0.72, base[1]*0.72, base[2]*0.72, 1)
        with self.canvas.before:
            self._col = Color(*self.c_normal)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self.radio])
        self.bind(pos=self._upd, size=self._upd, state=self._st)

    def _upd(self, *args):
        self._rect.pos = self.pos
        self._rect.size = self.size

    def _st(self, inst, val):
        self._col.rgba = self.c_press if val == "down" else self.c_normal

def guardar_nombre_cliente(nombre_nuevo):
    nom = nombre_nuevo.strip() or "Socio"
    ruta = _ruta_perfil_ui()
    datos = {"nombre": nom, "rol": "Comercio"}
    if os.path.exists(ruta):
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                datos = json.load(f)
        except Exception:
            pass
    datos["nombre"] = nom
    try:
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
    return nom

def obtener_nombre_cliente():
    ruta = _ruta_perfil_ui()
    if os.path.exists(ruta):
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                nom = json.load(f).get("nombre", "").strip()
            if nom and nom.lower() not in ("jean loundry", "jean"):
                return nom
        except Exception:
            pass
    return ""
def mostrar_bienvenida_personalizada(app_instancia=None):
    nombre_actual = ""
    if app_instancia and hasattr(app_instancia, "perfil_activo"):
        nombre_actual = app_instancia.perfil_activo.get("nombre", "").strip()
    if not nombre_actual:
        nombre_actual = obtener_nombre_cliente()

    modal = ModalView(size_hint=(0.90, 0.44), background_color=(0, 0, 0, 0.82), auto_dismiss=bool(nombre_actual))
    box = TarjetaModerna(orientation="vertical", padding=dp(18), spacing=dp(10), bg=(0.06, 0.09, 0.17, 0.99), borde=C_CIAN, radio=18)

    if nombre_actual:
        box.add_widget(Label(text=f"¡Hola de nuevo, {nombre_actual}!", font_size="20sp", bold=True, color=C_CIAN, size_hint_y=None, height=dp(34)))
        box.add_widget(Label(text="Tu asistente Liria AI 1000x está lista para trabajar.", font_size="13sp", halign="center", color=(0.90, 0.96, 1, 1)))
        btn = BotonPro(text=f"CONTINUAR COMO {nombre_actual.upper()}", color_base=C_ESMERALDA, size_hint_y=None, height=dp(44))
        btn.bind(on_press=lambda *a: modal.dismiss())
        box.add_widget(btn)
        Clock.schedule_once(lambda dt: modal.dismiss(), 3.2)
    else:
        box.add_widget(Label(text="¡Bienvenido a Liria AI!", font_size="20sp", bold=True, color=C_CIAN, size_hint_y=None, height=dp(32)))
        inp = TextInput(hint_text="Escribe tu nombre aquí...", multiline=False, size_hint_y=None, height=dp(44), font_size="14sp")
        box.add_widget(inp)
        btn = BotonPro(text="GUARDAR Y ENTRAR", color_base=C_ESMERALDA, size_hint_y=None, height=dp(44))
        def _confirmar(*a):
            nom = guardar_nombre_cliente(inp.text)
            if app_instancia and hasattr(app_instancia, "perfil_activo"):
                app_instancia.perfil_activo["nombre"] = nom
            modal.dismiss()
        btn.bind(on_press=_confirmar)
        box.add_widget(btn)

    modal.add_widget(box)
    modal.open()

def crear_barra_navegacion_inferior(app_instancia):
    contenedor = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(88), spacing=dp(4))
    chips = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(36), spacing=dp(5), padding=(dp(2), 0))
    for txt_c, cmd_c, col_c in [
        ("Dólar BCV", "tasa bcv", (0.12, 0.48, 0.38, 1)),
        ("Limpiar Virus", "limpiar virus", (0.65, 0.18, 0.25, 1)),
        ("Crear Anime", "crear manga accion cyberpunk", (0.42, 0.22, 0.68, 1)),
        ("¿Qué hago?", "ayuda", (0.15, 0.45, 0.65, 1))
    ]:
        bc = BotonPro(text=txt_c, color_base=col_c, font_size="11sp", radio=14)
        bc.bind(on_press=lambda inst, c=cmd_c: getattr(app_instancia, "accion_rapida", lambda x: None)(c))
        chips.add_widget(bc)

    barra = TarjetaModerna(orientation="horizontal", size_hint_y=None, height=dp(46), padding=dp(4), spacing=dp(5), bg=(0.06, 0.09, 0.16, 1), borde=C_CIAN, radio=12)
    for nom, cmd, col in [
        ("Mi Negocio", "panel negocio", C_ESMERALDA),
        ("Crear Arte", "crea un manga de batalla cyberpunk", C_VIOLETA),
        ("Seguridad", "limpiar virus", C_ROJO),
        ("Guía Fácil", "comandos", C_DORADO)
    ]:
        b = BotonPro(text=nom, color_base=col, font_size="12sp")
        b.bind(on_press=lambda inst, c=cmd: getattr(app_instancia, "accion_rapida", lambda x: None)(c))
        barra.add_widget(b)

    contenedor.add_widget(chips)
    contenedor.add_widget(barra)
    return contenedor
