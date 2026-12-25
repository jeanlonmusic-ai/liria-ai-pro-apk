import os, json
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.modalview import ModalView
from kivy.uix.textinput import TextInput
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.clock import Clock
from kivy.metrics import dp

C_TARJETA = (0.09, 0.13, 0.22, 0.96)
C_CIAN = (0.0, 0.85, 0.95, 1)
C_ESMERALDA = (0.06, 0.78, 0.50, 1)
C_VIOLETA = (0.58, 0.32, 0.96, 1)
C_ROJO = (0.90, 0.22, 0.34, 1)
C_DORADO = (0.95, 0.72, 0.15, 1)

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
    def __init__(self, color_base=C_CIAN, radio=12, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.bold = True
        self.color = (1, 1, 1, 1)
        self.radio = dp(radio)
        self.c_normal = color_base
        self.c_press = (color_base[0]*0.72, color_base[1]*0.72, color_base[2]*0.72, 1)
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
    nom = nombre_nuevo.strip() or "Amigo"
    ruta = "perfil_usuario_liria.json"
    datos = {"nombre": nom, "rol": "cliente"}
    if os.path.exists(ruta):
        try:
            datos = json.load(open(ruta, "r", encoding="utf-8"))
        except Exception:
            pass
    datos["nombre"] = nom
    json.dump(datos, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return nom

def obtener_nombre_cliente():
    ruta = "perfil_usuario_liria.json"
    if os.path.exists(ruta):
        try:
            nom = json.load(open(ruta, "r", encoding="utf-8")).get("nombre", "").strip()
            if nom and nom.lower() not in ("jean loundry", "jean"):
                return nom
        except Exception:
            pass
    return ""
