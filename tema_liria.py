import os
import json
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.metrics import dp

try:
    from rutas_sistema import ruta_datos
except Exception:
    ruta_datos = lambda n: n

# Paleta Oficial Liria AI 2.0 Autónoma
C_FONDO = (0.03, 0.05, 0.09, 1)
C_PANEL = (0.06, 0.09, 0.16, 0.98)
C_TARJETA = (0.08, 0.12, 0.21, 0.98)
C_CIAN = (0.00, 0.72, 0.86, 1)
C_ESMERALDA = (0.06, 0.72, 0.50, 1)
C_VIOLETA = (0.48, 0.22, 0.82, 1)
C_DORADO = (0.86, 0.56, 0.10, 1)
C_ROJO = (0.82, 0.20, 0.28, 1)
C_GRIS = (0.18, 0.24, 0.36, 1)
C_TEXTO = (0.96, 0.98, 1.00, 1)
C_SUBTEXTO = (0.58, 0.68, 0.82, 1)

_ARCHIVO_TEMA = ruta_datos("tema_visual_liria.json")

TEMAS_DISPONIBLES = {
    "cian": {"nombre": "Cyberpunk Cian", "acento": C_CIAN, "hex": "#00f0ff"},
    "esmeralda": {"nombre": "Esmeralda Pro", "acento": C_ESMERALDA, "hex": "#10b981"},
    "dorado": {"nombre": "Oro Imperial", "acento": C_DORADO, "hex": "#fbbf24"},
    "violeta": {"nombre": "Púrpura Creador", "acento": C_VIOLETA, "hex": "#c084fc"},
}

def guardar_tema_activo(clave):
    clv = str(clave or "cian").strip().lower()
    if clv not in TEMAS_DISPONIBLES:
        clv = "cian"
    try:
        with open(_ARCHIVO_TEMA, "w", encoding="utf-8") as f:
            json.dump({"tema": clv}, f)
    except Exception:
        pass
    return TEMAS_DISPONIBLES[clv]

def cargar_tema_activo():
    if os.path.exists(_ARCHIVO_TEMA):
        try:
            with open(_ARCHIVO_TEMA, "r", encoding="utf-8") as f:
                data = json.load(f)
            clv = str(data.get("tema", "cian")).strip().lower()
            if clv in TEMAS_DISPONIBLES:
                return clv, TEMAS_DISPONIBLES[clv]
        except Exception:
            pass
    return "cian", TEMAS_DISPONIBLES["cian"]

def obtener_tema_info(clave=None):
    if clave is None:
        _, info = cargar_tema_activo()
        return info
    return TEMAS_DISPONIBLES.get(str(clave).strip().lower(), TEMAS_DISPONIBLES["cian"])

def _color_texto_contraste(rgba):
    r, g, b = rgba[0], rgba[1], rgba[2]
    luminancia = (0.299 * r) + (0.587 * g) + (0.114 * b)
    return (0.04, 0.07, 0.12, 1) if luminancia > 0.62 else (1, 1, 1, 1)
def estilizar_caja(widget, bg=C_TARJETA, borde=(0.0, 0.85, 0.95, 0.35), radio=14, grosor=1.15, sombra=True):
    if getattr(widget, "_liria_estilizado", False):
        if hasattr(widget, "_liria_c_bg"):
            widget._liria_c_bg.rgba = bg
        if hasattr(widget, "_liria_c_bd"):
            widget._liria_c_bd.rgba = borde
        return
    widget._liria_estilizado = True
    r_px = dp(radio)

    with widget.canvas.before:
        if sombra:
            Color(0.0, 0.0, 0.0, 0.35)
            sombra_rect = RoundedRectangle(pos=(widget.x, widget.y - dp(2)), size=widget.size, radius=[r_px])
        else:
            sombra_rect = None
        c_bg = Color(*bg)
        rect = RoundedRectangle(pos=widget.pos, size=widget.size, radius=[r_px])
        c_bd = Color(*borde)
        line = Line(rounded_rectangle=(widget.x, widget.y, widget.width, widget.height, r_px), width=grosor)

    widget._liria_c_bg = c_bg
    widget._liria_c_bd = c_bd

    def _actualizar(*args):
        if sombra_rect is not None:
            sombra_rect.pos = (widget.x, widget.y - dp(2))
            sombra_rect.size = widget.size
        rect.pos = widget.pos
        rect.size = widget.size
        line.rounded_rectangle = (widget.x, widget.y, widget.width, widget.height, r_px)

    widget.bind(pos=_actualizar, size=_actualizar)

class TarjetaLiria(BoxLayout):
    def __init__(self, bg=C_TARJETA, borde=(0.0, 0.85, 0.95, 0.35), radio=14, **kwargs):
        super().__init__(**kwargs)
        self._bg_tarjeta = bg
        self._borde_tarjeta = borde
        estilizar_caja(self, bg=bg, borde=borde, radio=radio)

    @property
    def bg_color(self):
        return self._bg_tarjeta

    @bg_color.setter
    def bg_color(self, val):
        self._bg_tarjeta = val
        if hasattr(self, "_liria_c_bg"):
            self._liria_c_bg.rgba = val

    @property
    def borde_color(self):
        return self._borde_tarjeta

    @borde_color.setter
    def borde_color(self, val):
        self._borde_tarjeta = val
        if hasattr(self, "_liria_c_bd"):
            self._liria_c_bd.rgba = val
class BotonLiria(Button):
    def __init__(self, texto="", bg=C_CIAN, radio=11, **kwargs):
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(42))
        kwargs.setdefault("font_size", "12sp")
        kwargs.setdefault("bold", True)
        kwargs.setdefault("halign", "center")
        kwargs.setdefault("valign", "middle")
        super().__init__(
            text=texto,
            background_normal="",
            background_disabled_normal="",
            background_color=(0, 0, 0, 0),
            color=_color_texto_contraste(bg),
            disabled_color=(0.65, 0.72, 0.82, 0.65),
            **kwargs
        )
        self._bg_actual = bg
        self._radio_px = dp(radio)
        with self.canvas.before:
            self._c_bg = Color(*bg)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self._radio_px])
            self._c_bd = Color(1, 1, 1, 0.22)
            self._line = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, self._radio_px), width=1.0)
        self.bind(pos=self._upd, size=self._upd, state=self._on_estado, disabled=self._on_disabled)

    @property
    def bg_color(self):
        return self._bg_actual

    @bg_color.setter
    def bg_color(self, val):
        self._bg_actual = val
        self.color = _color_texto_contraste(val)
        self._aplicar_color_visual()

    def _aplicar_color_visual(self):
        r, g, b, a = self._bg_actual
        if self.disabled:
            self._c_bg.rgba = (r * 0.45, g * 0.45, b * 0.45, a * 0.75)
        elif self.state == "down":
            self._c_bg.rgba = (max(0, r * 0.72), max(0, g * 0.72), max(0, b * 0.72), a)
        else:
            self._c_bg.rgba = self._bg_actual

    def _on_estado(self, inst, estado):
        self._aplicar_color_visual()

    def _on_disabled(self, inst, valor):
        self._aplicar_color_visual()

    def _upd(self, *args):
        self._rect.pos = self.pos
        self._rect.size = self.size
        self._line.rounded_rectangle = (self.x, self.y, self.width, self.height, self._radio_px)
        self.text_size = (max(dp(10), self.width - dp(12)), None)

class BarraProgresoLiria(Widget):
    def __init__(self, color_barra=C_CIAN, altura=8, **kwargs):
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(altura))
        super().__init__(**kwargs)
        self._valor = 0.0
        self._color_barra = color_barra
        self.bind(pos=self._redibujar, size=self._redibujar)

    def fijar(self, progreso):
        self._valor = max(0.0, min(1.0, float(progreso)))
        self._redibujar()

    def _redibujar(self, *args):
        self.canvas.clear()
        r_px = min(dp(4), self.height * 0.5)
        with self.canvas:
            Color(0.10, 0.16, 0.28, 1)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[r_px])
            if self._valor > 0.01:
                Color(*self._color_barra)
                RoundedRectangle(pos=self.pos, size=(self.width * self._valor, self.height), radius=[r_px])

def crear_chip_liria(texto, bg=(0.11, 0.17, 0.29, 1), altura=30):
    return BotonLiria(texto=texto, bg=bg, radio=14, height=dp(altura), font_size="11sp")
def crear_campo_texto(hint="", multiline=False, solo_num=False, password=False, entero=False, altura=42):
    filtro = "int" if entero else ("float" if solo_num else None)
    campo = TextInput(
        hint_text=hint,
        multiline=multiline,
        password=password,
        input_filter=filtro,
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
    r_px = dp(10)
    with campo.canvas.after:
        c_borde = Color(0.25, 0.35, 0.52, 0.45)
        l_borde = Line(rounded_rectangle=(campo.x, campo.y, campo.width, campo.height, r_px), width=1.0)

    def _sync_borde(*args):
        l_borde.rounded_rectangle = (campo.x, campo.y, campo.width, campo.height, r_px)

    def _on_focus(inst, enfocado):
        c_borde.rgba = (0.00, 0.85, 0.95, 0.95) if enfocado else (0.25, 0.35, 0.52, 0.45)
        l_borde.width = 1.35 if enfocado else 1.0

    campo.bind(pos=_sync_borde, size=_sync_borde, focus=_on_focus)
    return campo

def crear_etiqueta_liria(texto, font_size="12sp", halign="left", color=C_TEXTO):
    lbl = Label(
        text=texto,
        markup=True,
        font_size=font_size,
        halign=halign,
        valign="top",
        color=color,
        size_hint_y=None,
    )
    lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (max(dp(10), w - dp(4)), None)))
    lbl.bind(texture_size=lambda inst, ts: setattr(inst, "height", ts[1] + dp(4)))
    return lbl

def crear_tarjeta_kpi(titulo, valor_inicial, subtitulo="", color_hex="#00f0ff", borde=(0.0, 0.85, 0.95, 0.35)):
    card = TarjetaLiria(
        orientation="vertical",
        bg=C_TARJETA,
        borde=borde,
        radio=12,
        padding=[dp(10), dp(8)],
        spacing=dp(2),
        size_hint_y=None,
        height=dp(74 if subtitulo else 60),
    )
    lbl_top = Label(
        text=f"[size=10sp][color=#94a3b8]{titulo}[/color][/size]",
        markup=True,
        halign="left",
        valign="middle",
        size_hint_y=None,
        height=dp(16),
    )
    lbl_top.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
    lbl_val = Label(
        text=f"[b][size=17sp][color={color_hex}]{valor_inicial}[/color][/size][/b]",
        markup=True,
        halign="left",
        valign="middle",
        size_hint_y=None,
        height=dp(24),
    )
    lbl_val.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
    card.add_widget(lbl_top)
    card.add_widget(lbl_val)
    if subtitulo:
        lbl_sub = Label(
            text=f"[size=10sp][color=#cbd5e1]{subtitulo}[/color][/size]",
            markup=True,
            halign="left",
            valign="middle",
            size_hint_y=None,
            height=dp(16),
        )
        lbl_sub.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
        card.add_widget(lbl_sub)
    return card, lbl_val

def crear_pildora_estado(texto, bg=(0.10, 0.22, 0.34, 1), borde=(0.0, 0.85, 0.95, 0.45), altura=26):
    caja = TarjetaLiria(
        orientation="horizontal",
        bg=bg,
        borde=borde,
        radio=9,
        size_hint_y=None,
        height=dp(altura),
        padding=[dp(10), dp(2)],
    )
    lbl = Label(text=texto, markup=True, font_size="11sp", halign="center", valign="middle")
    lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
    caja.add_widget(lbl)
    return caja, lbl

def crear_separador(color=(0.0, 0.85, 0.95, 0.22)):
    sep = Widget(size_hint_y=None, height=dp(8))
    with sep.canvas:
        Color(*color)
        linea = Line(points=[sep.x, sep.center_y, sep.right, sep.center_y], width=1.0)
    sep.bind(
        pos=lambda inst, v: setattr(linea, "points", [inst.x, inst.center_y, inst.right, inst.center_y]),
        size=lambda inst, v: setattr(linea, "points", [inst.x, inst.center_y, inst.right, inst.center_y]),
    )
    return sep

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
