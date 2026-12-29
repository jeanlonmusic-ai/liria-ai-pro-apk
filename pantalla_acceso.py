import os
import json
import time
import shutil
import hashlib
import threading
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.core.clipboard import Clipboard
from kivy.graphics import Color, Ellipse, Line, RoundedRectangle
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.utils import platform

from rutas_sistema import ruta_datos, registrar_error_silencioso
from tema_liria import (
    TarjetaLiria,
    BotonLiria,
    crear_campo_texto,
    C_PANEL,
    C_CIAN,
    C_ESMERALDA,
    C_VIOLETA,
    C_DORADO,
    C_ROJO,
    C_GRIS,
)

PERFIL_FILE = ruta_datos("perfil_usuario_liria.json")
_SAL_PIN = "LIRIA_PIN_VAULT_2026"
_INTENTOS_PIN = 0
_BLOQUEO_PIN_HASTA = 0.0


def _migrar_perfil_si_existe():
    if not os.path.exists(PERFIL_FILE) and os.path.exists("perfil_usuario_liria.json"):
        try:
            shutil.copy2("perfil_usuario_liria.json", PERFIL_FILE)
        except Exception:
            pass


def _hpin(pin):
    return hashlib.sha256(f"{_SAL_PIN}:{str(pin).strip()}".encode("utf-8")).hexdigest()[:24]


def cargar_perfil():
    _migrar_perfil_si_existe()
    if os.path.exists(PERFIL_FILE):
        try:
            with open(PERFIL_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and data.get("nombre"):
                return data
        except Exception as e:
            registrar_error_silencioso("cargar_perfil", e)
    return None


def guardar_perfil(nombre, negocio, rol, pin, es_creador=False):
    datos = {
        "nombre": str(nombre).strip().title() or "Socio",
        "negocio": str(negocio).strip() or "Liria AI HQ",
        "rol": str(rol).strip() or "Comercio",
        "pin_hash": _hpin(pin),
        "creador": bool(es_creador),
    }
    try:
        with open(PERFIL_FILE, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
    except Exception as e:
        registrar_error_silencioso("guardar_perfil", e)

    try:
        from memoria_autonoma import guardar_conocimiento
        guardar_conocimiento("usuario_nombre", datos["nombre"], categoria="perfil")
        guardar_conocimiento("usuario_negocio", datos["negocio"], categoria="perfil")
        guardar_conocimiento("usuario_rubro", datos["rol"], categoria="perfil")
    except Exception:
        pass

    return datos
class _OrbeCargaLiria(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.angulo = 0.0
        self.bind(pos=self._redibujar, size=self._redibujar)

    def avanzar(self, dt):
        self.angulo = (self.angulo + 10.0) % 360.0
        self._redibujar()

    def _redibujar(self, *args):
        self.canvas.clear()
        cx, cy = self.center_x, self.center_y
        with self.canvas:
            Color(0.0, 0.85, 0.95, 0.16)
            Line(circle=(cx, cy, dp(58)), width=1.4)

            Color(0.0, 0.85, 0.95, 0.95)
            Line(
                circle=(cx, cy, dp(46), self.angulo, self.angulo + 130),
                width=dp(2.8),
            )

            Color(0.62, 0.28, 0.96, 0.95)
            Line(
                circle=(cx, cy, dp(34), -self.angulo * 1.4, -self.angulo * 1.4 + 120),
                width=dp(2.4),
            )

            Color(0.04, 0.52, 0.78, 0.95)
            Ellipse(pos=(cx - dp(21), cy - dp(21)), size=(dp(42), dp(42)))


class _BarraProgresoLiria(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.valor = 0.0
        self.bind(pos=self._redibujar, size=self._redibujar)

    def fijar(self, v):
        self.valor = max(0.0, min(1.0, float(v)))
        self._redibujar()

    def _redibujar(self, *args):
        self.canvas.clear()
        with self.canvas:
            Color(0.10, 0.16, 0.28, 1)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(4)])
            if self.valor > 0.01:
                Color(0.0, 0.85, 0.95, 1)
                RoundedRectangle(
                    pos=self.pos,
                    size=(self.width * self.valor, self.height),
                    radius=[dp(4)],
                )


class PantallaCargaLiria(BoxLayout):
    def __init__(self, perfil, on_completo, **kwargs):
        super().__init__(orientation="vertical", padding=dp(26), spacing=dp(12), **kwargs)
        self.perfil = perfil
        self.on_completo = on_completo
        self.progreso = 0.0

        self.etapas = [
            (0.00, "Iniciando núcleo autónomo Liria AI..."),
            (0.28, "Cargando red neuronal y memoria local..."),
            (0.60, "Sincronizando visión Iris y módulo comercial..."),
            (0.88, "¡Entorno listo! Abriendo espacio de trabajo..."),
        ]

        self.add_widget(Widget(size_hint_y=0.20))

        self.orbe = _OrbeCargaLiria(size_hint_y=None, height=dp(136))
        self.add_widget(self.orbe)

        self.add_widget(
            Label(
                text="[b][size=23sp][color=#00f0ff]LIRIA AI 1000x PRO[/color][/size][/b]",
                markup=True,
                size_hint_y=None,
                height=dp(36),
            )
        )

        self.barra = _BarraProgresoLiria(size_hint_y=None, height=dp(8))
        self.add_widget(self.barra)

        self.lbl_estado = Label(
            text=f"[color=#cbd5e1]{self.etapas[0][1]} (0%)[/color]",
            markup=True,
            font_size="12sp",
            size_hint_y=None,
            height=dp(28),
        )
        self.add_widget(self.lbl_estado)

        self.add_widget(Widget(size_hint_y=0.30))

        threading.Thread(target=self._precargar_nucleo_en_ram, daemon=True).start()
        self._ev_anim = Clock.schedule_interval(self.orbe.avanzar, 1 / 30.0)
        self._ev_prog = Clock.schedule_interval(self._avanzar_carga, 0.04)

    def _precargar_nucleo_en_ram(self):
        try:
            from asistente_ia import cargar_modelo
            cargar_modelo()
        except Exception:
            pass
        try:
            from memoria_autonoma import inicializar_cerebro_local
            inicializar_cerebro_local()
        except Exception:
            pass

    def _avanzar_carga(self, dt):
        if self.progreso < 1.0:
            self.progreso = min(1.0, self.progreso + 0.045)
            self.barra.fijar(self.progreso)
            pct = int(self.progreso * 100)
            msg = self.etapas[0][1]
            for umbral, texto in reversed(self.etapas):
                if self.progreso >= umbral:
                    msg = texto
                    break
            self.lbl_estado.text = f"[color=#cbd5e1]{msg} ({pct}%)[/color]"
        else:
            self._ev_anim.cancel()
            self._ev_prog.cancel()
            if callable(self.on_completo):
                self.on_completo(self.perfil)

class PantallaAccesoLiria(BoxLayout):
    def __init__(self, on_login_ok, **kwargs):
        super().__init__(orientation="vertical", padding=[dp(14), dp(12)], spacing=dp(8), **kwargs)
        self.on_login_ok = on_login_ok
        self.rol_sel = "Comercio"
        self.btns_rol = {}
        self.cam_activa = None
        self.construir_vista()

    def _estado_licencia_seguro(self):
        try:
            from licencias import verificar_licencia, usos_gratis_restantes
            activa, id_dev = verificar_licencia()
            rest = usos_gratis_restantes() if not activa else 999
            return activa, id_dev, rest
        except Exception:
            return False, "ANDROID-DEV", 5

    def _tiene_biometria_iris(self):
        try:
            from identidad_creador import _ruta_bio_activa
            return bool(_ruta_bio_activa())
        except Exception:
            return False

    def _liberar_camara(self):
        if self.cam_activa is not None:
            try:
                self.cam_activa.play = False
            except Exception:
                pass
            self.cam_activa = None

    def _entrar_con_animacion(self, perfil):
        self._liberar_camara()
        self.clear_widgets()
        self.add_widget(PantallaCargaLiria(perfil=perfil, on_completo=self.on_login_ok))

    def _fijar_mensaje(self, texto, es_error=True):
        color_hex = "#f87171" if es_error else "#34d399"
        self.lbl_msg.text = f"[color={color_hex}]{texto}[/color]"

    def _copiar_id_dispositivo(self, id_dev):
        try:
            Clipboard.copy(str(id_dev))
            self._fijar_mensaje(f"ID copiado al portapapeles: {id_dev}", es_error=False)
        except Exception:
            self._fijar_mensaje(f"Tu ID es: {id_dev}", es_error=False)

    def construir_vista(self):
        self._liberar_camara()
        self.clear_widgets()
        activa, id_dev, rest = self._estado_licencia_seguro()
        perfil = cargar_perfil()

        if not perfil and self._tiene_biometria_iris():
            perfil = {
                "nombre": "Jean Loundry",
                "negocio": "Liria AI Creador VIP",
                "rol": "Creador Supremo",
                "pin_hash": _hpin("0000"),
                "creador": True,
            }

        hdr = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(68), spacing=dp(2))
        hdr.add_widget(
            Label(
                text="[b][size=24sp][color=#00f0ff]LIRIA AI 1000x PRO[/color][/size][/b]",
                markup=True,
                size_hint_y=None,
                height=dp(36),
            )
        )
        hdr.add_widget(
            Label(
                text="[size=12sp][color=#94a3b8]Núcleo Autónomo de Negocios, Visión Iris y Creación[/color][/size]",
                markup=True,
                size_hint_y=None,
                height=dp(24),
            )
        )
        self.add_widget(hdr)

        sc = ScrollView(size_hint=(1, 1), bar_width=dp(3))
        self.tarjeta = TarjetaLiria(
            orientation="vertical",
            bg=C_PANEL,
            borde=(0.0, 0.85, 0.95, 0.45),
            radio=18,
            padding=dp(16),
            spacing=dp(10),
            size_hint_y=None,
        )
        self.tarjeta.bind(minimum_height=self.tarjeta.setter("height"))
        sc.add_widget(self.tarjeta)
        self.add_widget(sc)

        self.lbl_msg = Label(
            text="",
            markup=True,
            font_size="12sp",
            size_hint_y=None,
            height=dp(30),
            halign="center",
        )
        self.add_widget(self.lbl_msg)

        if perfil:
            self._vista_login_existente(perfil, activa, id_dev, rest)
        else:
            self._vista_registro()
