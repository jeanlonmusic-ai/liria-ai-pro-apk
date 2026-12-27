from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.metrics import dp

# Paleta Oficial Liria AI 2.0 Autónoma
C_FONDO = (0.03, 0.05, 0.09, 1)
C_PANEL = (0.06, 0.09, 0.16, 0.98)
C_TARJETA = (0.08, 0.12, 0.21, 0.98)
C_CIAN = (0.00, 0.85, 0.95, 1)
C_ESMERALDA = (0.06, 0.72, 0.50, 1)
C_VIOLETA = (0.48, 0.22, 0.82, 1)
C_DORADO = (0.88, 0.58, 0.12, 1)
C_ROJO = (0.82, 0.20, 0.28, 1)
C_GRIS = (0.18, 0.24, 0.36, 1)
C_TEXTO = (0.96, 0.98, 1.00, 1)
C_SUBTEXTO = (0.58, 0.68, 0.82, 1)

def estilizar_caja(widget, bg=C_TARJETA, borde=(0.0, 0.85, 0.95, 0.35), radio=14, grosor=1.15):
    with widget.canvas.before:
        Color(*bg)
        rect = RoundedRectangle(pos=widget.pos, size=widget.size, radius=[dp(radio)])
        Color(*borde)
        line = Line(rounded_rectangle=(widget.x, widget.y, widget.width, widget.height, dp(radio)), width=grosor)

    def _actualizar(*args):
        rect.pos = widget.pos
        rect.size = widget.size
        line.rounded_rectangle = (widget.x, widget.y, widget.width, widget.height, dp(radio))

    widget.bind(pos=_actualizar, size=_actualizar)

class TarjetaLiria(BoxLayout):
    def __init__(self, bg=C_TARJETA, borde=(0.0, 0.85, 0.95, 0.35), radio=14, **kwargs):
        super().__init__(**kwargs)
        estilizar_caja(self, bg=bg, borde=borde, radio=radio)

class BotonLiria(Button):
    def __init__(self, texto="", bg=C_CIAN, radio=11, **kwargs):
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(42))
        kwargs.setdefault("font_size", "12sp")
        kwargs.setdefault("bold", True)
        super().__init__(
            text=texto,
            background_normal="",
            background_color=(0, 0, 0, 0),
            color=(1, 1, 1, 1),
            **kwargs
        )
        self._bg_actual = bg
        with self.canvas.before:
            self._c_bg = Color(*bg)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(radio)])
            self._c_bd = Color(1, 1, 1, 0.20)
            self._line = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(radio)), width=1.0)
        self.bind(pos=self._upd, size=self._upd, state=self._on_estado)

    @property
    def bg_color(self):
        return self._bg_actual

    @bg_color.setter
    def bg_color(self, val):
        self._bg_actual = val
        self._c_bg.rgba = val

    def _on_estado(self, inst, estado):
        r, g, b, a = self._bg_actual
        if estado == "down":
            self._c_bg.rgba = (max(0, r * 0.72), max(0, g * 0.72), max(0, b * 0.72), a)
        else:
            self._c_bg.rgba = self._bg_actual

    def _upd(self, *args):
        self._rect.pos = self.pos
        self._rect.size = self.size
        self._line.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(11))

def crear_campo_texto(hint="", multiline=False, solo_num=False, altura=42):
    return TextInput(
        hint_text=hint,
        multiline=multiline,
        input_filter="float" if solo_num else None,
        size_hint_y=None,
        height=dp(altura),
        font_size="13sp",
        padding=[dp(12), dp(10), dp(12), dp(10)],
        background_normal="",
        background_active="",
        background_color=(0.10, 0.15, 0.25, 1),
        foreground_color=C_TEXTO,
        hint_text_color=C_SUBTEXTO,
        cursor_color=C_CIAN,
    )

def crear_titulo_seccion(titulo, subtitulo="", color_hex="#00f0ff"):
    box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(44 if subtitulo else 28), spacing=dp(2))
    lbl_t = Label(
        text=f"[b][color={color_hex}]{titulo}[/color][/b]",
        markup=True,
        font_size="15sp",
        halign="left",
        valign="middle",
        size_hint_y=None,
        height=dp(24),
    )
    lbl_t.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
    box.add_widget(lbl_t)
    if subtitulo:
        lbl_s = Label(
            text=f"[color=#94a3b8]{subtitulo}[/color]",
            markup=True,
            font_size="11sp",
            halign="left",
            valign="middle",
            size_hint_y=None,
            height=dp(18),
        )
        lbl_s.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
        box.add_widget(lbl_s)
    return box
