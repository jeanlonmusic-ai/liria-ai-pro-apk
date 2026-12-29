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
    # --- Parte 4 de 6: Vista Login Existente ---
    def _vista_login_existente(self, perfil, activa, id_dev, rest):
        self.tarjeta.clear_widgets()
        es_creador = bool(perfil.get("creador"))
        badge = (
            "[color=#c084fc][b]ACCESO CREADOR SUPREMO VIP[/b][/color]"
            if es_creador
            else (
                "[color=#10b981][b]LICENCIA PRO ACTIVA[/b][/color]"
                if activa
                else f"[color=#fbbf24]MODO PRUEBA ({rest} usos)  •  ID: {id_dev}[/color]"
            )
        )

        lbl_user = Label(
            text=(
                f"[b][size=19sp][color=#f8fafc]Hola, {perfil['nombre']}[/color][/size][/b]\n"
                f"[color=#38bdf8]{perfil.get('negocio', 'Liria AI')}[/color]  •  [color=#cbd5e1]{perfil.get('rol', 'Comercio')}[/color]\n"
                f"[size=11sp]{badge}[/size]"
            ),
            markup=True,
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=dp(76),
        )
        lbl_user.bind(width=lambda inst, w: setattr(inst, "text_size", (w - dp(8), None)))
        self.tarjeta.add_widget(lbl_user)

        self.inp_pin = TextInput(
            hint_text="Ingresa tu PIN (4 a 6 dígitos)",
            password=True,
            multiline=False,
            input_filter="int",
            font_size="16sp",
            halign="center",
            size_hint_y=None,
            height=dp(46),
            padding=[dp(12), dp(12), dp(12), dp(12)],
            background_normal="",
            background_active="",
            background_color=(0.10, 0.15, 0.25, 1),
            foreground_color=(1, 1, 1, 1),
            hint_text_color=(0.55, 0.65, 0.80, 1),
            cursor_color=C_CIAN,
        )
        self.inp_pin.bind(on_text_validate=lambda *a: self.validar_pin(perfil))
        self.tarjeta.add_widget(self.inp_pin)

        b_entrar = BotonLiria("ENTRAR CON PIN", bg=C_ESMERALDA, height=dp(46), font_size="13sp")
        b_entrar.bind(on_press=lambda *a: self.validar_pin(perfil))
        self.tarjeta.add_widget(b_entrar)

        if self._tiene_biometria_iris():
            b_iris = BotonLiria("ENTRAR CON ESCÁNER FACIAL IRIS", bg=C_CIAN, height=dp(44), font_size="12sp")
            b_iris.bind(on_press=lambda *a: self.escanear_rostro_camara(perfil, registrar=False))
            self.tarjeta.add_widget(b_iris)

        fila_sec = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, height=dp(42))
        b_nueva = BotonLiria("Nueva Cuenta", bg=C_GRIS, height=dp(40), font_size="12sp")
        b_nueva.bind(on_press=lambda *a: self._vista_registro())
        b_creador = BotonLiria("Soy el Creador", bg=C_VIOLETA, height=dp(40), font_size="12sp")
        b_creador.bind(on_press=lambda *a: self.mostrar_panel_creador())
        fila_sec.add_widget(b_nueva)
        fila_sec.add_widget(b_creador)
        self.tarjeta.add_widget(fila_sec)

        fila_util = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, height=dp(38))
        b_pase = BotonLiria("Activar Pase / Clave", bg=(0.14, 0.20, 0.32, 1), height=dp(38), font_size="11sp")
        b_pase.bind(on_press=lambda *a: self.mostrar_activacion_pase(perfil))
        b_id = BotonLiria(f"Copiar ID: {id_dev}", bg=(0.12, 0.24, 0.36, 1), height=dp(38), font_size="11sp")
        b_id.bind(on_press=lambda *a: self._copiar_id_dispositivo(id_dev))
        fila_util.add_widget(b_pase)
        fila_util.add_widget(b_id)
        self.tarjeta.add_widget(fila_util)
    # --- Parte 5 de 6: Vista Registro y Validación PIN ---
    def _vista_registro(self):
        self.tarjeta.clear_widgets()
        self.lbl_msg.text = ""

        self.tarjeta.add_widget(
            Label(
                text="[b][size=16sp][color=#00f0ff]Configura tu Espacio Liria AI[/color][/size][/b]",
                markup=True,
                size_hint_y=None,
                height=dp(30),
            )
        )

        self.inp_nom = crear_campo_texto("Tu Nombre (ej. Carlos Pérez)", altura=44)
        self.inp_neg = crear_campo_texto("Nombre de tu Negocio o Proyecto", altura=44)
        self.inp_pin_r = TextInput(
            hint_text="Crea un PIN de 4 a 6 dígitos",
            password=True,
            multiline=False,
            input_filter="int",
            font_size="14sp",
            size_hint_y=None,
            height=dp(44),
            padding=[dp(12), dp(11), dp(12), dp(11)],
            background_normal="",
            background_active="",
            background_color=(0.10, 0.15, 0.25, 1),
            foreground_color=(1, 1, 1, 1),
            hint_text_color=(0.55, 0.65, 0.80, 1),
            cursor_color=C_CIAN,
        )

        self.tarjeta.add_widget(self.inp_nom)
        self.tarjeta.add_widget(self.inp_neg)
        self.tarjeta.add_widget(self.inp_pin_r)

        self.tarjeta.add_widget(
            Label(
                text="[size=12sp][color=#94a3b8]Selecciona tu enfoque principal:[/color][/size]",
                markup=True,
                size_hint_y=None,
                height=dp(22),
            )
        )

        grid_rubros = GridLayout(cols=2, spacing=dp(6), size_hint_y=None, height=dp(86))
        self.btns_rol = {}
        for rubro in ("Comercio", "Comida", "Servicios", "Arte/Manga"):
            br = BotonLiria(
                rubro,
                bg=C_CIAN if rubro == self.rol_sel else C_GRIS,
                height=dp(40),
                font_size="12sp",
            )
            br.bind(on_press=lambda inst, r=rubro: self._seleccionar_rubro(r))
            self.btns_rol[rubro] = br
            grid_rubros.add_widget(br)
        self.tarjeta.add_widget(grid_rubros)

        b_crear = BotonLiria("CREAR CUENTA Y ENTRAR", bg=C_ESMERALDA, height=dp(46), font_size="13sp")
        b_crear.bind(on_press=self.registrar_cuenta)
        self.tarjeta.add_widget(b_crear)

        tiene_previo = cargar_perfil() is not None
        fila_inf = GridLayout(cols=2 if tiene_previo else 1, spacing=dp(8), size_hint_y=None, height=dp(42))
        if tiene_previo:
            b_vol = BotonLiria("Volver a mi Cuenta", bg=C_GRIS, height=dp(40), font_size="12sp")
            b_vol.bind(on_press=lambda *a: self.construir_vista())
            fila_inf.add_widget(b_vol)

        b_cr = BotonLiria("Soy el Creador", bg=C_VIOLETA, height=dp(40), font_size="12sp")
        b_cr.bind(on_press=lambda *a: self.mostrar_panel_creador())
        fila_inf.add_widget(b_cr)
        self.tarjeta.add_widget(fila_inf)

    def _seleccionar_rubro(self, rubro):
        self.rol_sel = rubro
        for nom, btn in self.btns_rol.items():
            btn.bg_color = C_CIAN if nom == rubro else C_GRIS

    def registrar_cuenta(self, *args):
        nom = self.inp_nom.text.strip()
        neg = self.inp_neg.text.strip()
        pin = self.inp_pin_r.text.strip()

        if len(nom) < 2:
            self._fijar_mensaje("Escribe tu nombre para personalizar Liria.")
            return
        if not (4 <= len(pin) <= 6):
            self._fijar_mensaje("El PIN debe tener entre 4 y 6 dígitos.")
            return

        perfil = guardar_perfil(nom, neg, self.rol_sel, pin, es_creador=False)
        self._entrar_con_animacion(perfil)

    def validar_pin(self, perfil):
        global _INTENTOS_PIN, _BLOQUEO_PIN_HASTA
        ahora = time.time()
        if ahora < _BLOQUEO_PIN_HASTA:
            seg = int(_BLOQUEO_PIN_HASTA - ahora) + 1
            self._fijar_mensaje(f"Demasiados intentos. Espera {seg} segundos.")
            return

        pin_ingresado = self.inp_pin.text.strip()
        if _hpin(pin_ingresado) == perfil.get("pin_hash"):
            _INTENTOS_PIN = 0
            self._entrar_con_animacion(perfil)
        else:
            _INTENTOS_PIN += 1
            if _INTENTOS_PIN >= 5:
                _BLOQUEO_PIN_HASTA = ahora + 60.0
                _INTENTOS_PIN = 0
                self._fijar_mensaje("PIN bloqueado 60s por seguridad.")
            else:
                self._fijar_mensaje(f"PIN incorrecto ({_INTENTOS_PIN}/5 intentos).")

    # --- Parte 6 de 6: Pase, Panel Creador y Escáner Facial Iris ---
    def mostrar_activacion_pase(self, perfil):
        self.tarjeta.clear_widgets()
        self.lbl_msg.text = ""
        _, id_dev, _ = self._estado_licencia_seguro()

        self.tarjeta.add_widget(
            Label(
                text=f"[b][color=#fbbf24]ACTIVAR PASE O LICENCIA[/color][/b]\n[size=11sp][color=#94a3b8]ID de este teléfono: {id_dev}[/color][/size]",
                markup=True,
                halign="center",
                size_hint_y=None,
                height=dp(44),
            )
        )
        inp_clave = crear_campo_texto("Pega clave LIRIA-TRAB / PROMO / VIP...", altura=44)
        self.tarjeta.add_widget(inp_clave)

        def _activar(*a):
            try:
                from licencias import activar_con_clave
                ok, msg = activar_con_clave(inp_clave.text.strip())
                self._fijar_mensaje(msg, es_error=not ok)
                if ok:
                    Clock.schedule_once(lambda dt: self._entrar_con_animacion(perfil), 0.9)
            except Exception as e:
                self._fijar_mensaje(f"Error al validar clave: {e}")

        b_act = BotonLiria("ACTIVAR Y ENTRAR", bg=C_ESMERALDA, height=dp(44))
        b_act.bind(on_press=_activar)
        self.tarjeta.add_widget(b_act)

        b_vol = BotonLiria("Volver", bg=C_GRIS, height=dp(40))
        b_vol.bind(on_press=lambda *a: self.construir_vista())
        self.tarjeta.add_widget(b_vol)

    def mostrar_panel_creador(self):
        self.tarjeta.clear_widgets()
        self.lbl_msg.text = ""

        self.tarjeta.add_widget(
            Label(
                text="[b][size=16sp][color=#c084fc]BÓVEDA BIOMÉTRICA DEL CREADOR[/color][/size][/b]",
                markup=True,
                size_hint_y=None,
                height=dp(32),
            )
        )

        self.c_noms = crear_campo_texto("Tus DOS NOMBRES", altura=42)
        self.c_apes = crear_campo_texto("Tus DOS APELLIDOS", altura=42)
        self.c_ced = TextInput(
            hint_text="Número de Cédula",
            multiline=False,
            input_filter="int",
            size_hint_y=None,
            height=dp(42),
            padding=[dp(12), dp(10), dp(12), dp(10)],
            background_normal="",
            background_active="",
            background_color=(0.10, 0.15, 0.25, 1),
            foreground_color=(1, 1, 1, 1),
            hint_text_color=(0.55, 0.65, 0.80, 1),
        )
        self.c_clv = TextInput(
            hint_text="Clave Secreta de Creador",
            password=True,
            multiline=False,
            size_hint_y=None,
            height=dp(42),
            padding=[dp(12), dp(10), dp(12), dp(10)],
            background_normal="",
            background_active="",
            background_color=(0.10, 0.15, 0.25, 1),
            foreground_color=(1, 1, 1, 1),
            hint_text_color=(0.55, 0.65, 0.80, 1),
        )

        for w in (self.c_noms, self.c_apes, self.c_ced, self.c_clv):
            self.tarjeta.add_widget(w)

        b_ok = BotonLiria("VERIFICAR IDENTIDAD (ACCESO VIP)", bg=C_VIOLETA, height=dp(44), font_size="12sp")
        b_ok.bind(on_press=lambda *a: self.verificar_creador(con_rostro=False))
        self.tarjeta.add_widget(b_ok)

        b_rf = BotonLiria("VERIFICAR + CALIBRAR ROSTRO IRIS", bg=C_CIAN, height=dp(44), font_size="12sp")
        b_rf.bind(on_press=lambda *a: self.verificar_creador(con_rostro=True))
        self.tarjeta.add_widget(b_rf)

        b_vol = BotonLiria("Volver", bg=C_GRIS, height=dp(40), font_size="12sp")
        b_vol.bind(on_press=lambda *a: self.construir_vista())
        self.tarjeta.add_widget(b_vol)

    def verificar_creador(self, con_rostro=False):
        try:
            from identidad_creador import verificar_identidad_creador
            from licencias import activar_con_clave, generar_clave_para_cliente, obtener_id_dispositivo
        except Exception as e:
            self._fijar_mensaje(f"Error cargando bóveda: {e}")
            return

        noms, apes, ced, clv = self.c_noms.text, self.c_apes.text, self.c_ced.text, self.c_clv.text
        if not verificar_identidad_creador(noms, apes, ced, clv):
            self._fijar_mensaje("Identidad de Creador no reconocida.")
            return

        try:
            activar_con_clave(generar_clave_para_cliente(obtener_id_dispositivo(), "VIP"))
        except Exception:
            pass

        nom_completo = f"{noms.strip().title()} {apes.strip().title()}"
        perfil = guardar_perfil(nom_completo, "Liria AI Creador VIP", "Creador Supremo", "0000", es_creador=True)

        if con_rostro:
            self.escanear_rostro_camara(perfil, registrar=True)
        else:
            self._entrar_con_animacion(perfil)

    def escanear_rostro_camara(self, perfil, registrar=False):
        if platform == "android":
            try:
                from android.permissions import request_permissions, Permission
                request_permissions([Permission.CAMERA])
            except Exception:
                pass

        try:
            from kivy.uix.camera import Camera
            from identidad_creador import registrar_rostro_creador, verificar_rostro_creador

            self.tarjeta.clear_widgets()
            titulo = "CALIBRACIÓN FACIAL IRIS" if registrar else "ESCANEO BIOMÉTRICO IRIS"
            self.tarjeta.add_widget(
                Label(
                    text=f"[b][color=#00f0ff]{titulo}[/color][/b]\n[size=11sp][color=#cbd5e1]Ubica tu rostro dentro del aro biométrico con buena luz[/color][/size]",
                    markup=True,
                    halign="center",
                    size_hint_y=None,
                    height=dp(44),
                )
            )

            try:
                cam = Camera(index=1, resolution=(480, 480), play=True, size_hint_y=None, height=dp(260))
            except Exception:
                cam = Camera(index=0, resolution=(480, 480), play=True, size_hint_y=None, height=dp(260))
            self.cam_activa = cam

            def _dibujar_mira(*a):
                cam.canvas.after.clear()
                with cam.canvas.after:
                    Color(0.0, 0.90, 1.0, 0.65)
                    Line(circle=(cam.center_x, cam.center_y, min(cam.width, cam.height) * 0.34), width=dp(1.8))

            cam.bind(pos=_dibujar_mira, size=_dibujar_mira)
            self.tarjeta.add_widget(cam)

            fila_b = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, height=dp(44))
            b_cap = BotonLiria("Capturar con Iris", bg=C_ESMERALDA, height=dp(44))
            b_can = BotonLiria("Cancelar", bg=C_ROJO, height=dp(44))

            def _ejecutar_captura(dt=0):
                ruta_tmp = ruta_datos("rostro_iris_vivo.png")
                cam.export_to_png(ruta_tmp)
                self._liberar_camara()
                if registrar:
                    ok, msg = registrar_rostro_creador(ruta_tmp)
                    self._fijar_mensaje(msg, es_error=not ok)
                    if ok:
                        Clock.schedule_once(lambda d: self._entrar_con_animacion(perfil), 0.8)
                    else:
                        self.construir_vista()
                else:
                    ok, pct = verificar_rostro_creador(ruta_tmp)
                    if ok:
                        self._fijar_mensaje(f"Iris: Identidad verificada ({pct}%).", es_error=False)
                        Clock.schedule_once(lambda d: self._entrar_con_animacion(perfil), 0.5)
                    else:
                        self._fijar_mensaje(f"Coincidencia Iris insuficiente ({pct}%).")
                        self.construir_vista()

            def capturar(*a):
                b_cap.disabled = True
                self._fijar_mensaje("Iris: Enfocando y analizando...", es_error=False)
                Clock.schedule_once(_ejecutar_captura, 0.35)

            def cancelar(*a):
                self._liberar_camara()
                self.construir_vista()

            b_cap.bind(on_press=capturar)
            b_can.bind(on_press=cancelar)
            fila_b.add_widget(b_cap)
            fila_b.add_widget(b_can)
            self.tarjeta.add_widget(fila_b)
        except Exception as e:
            self._liberar_camara()
            self._fijar_mensaje(f"Cámara Iris no disponible ({type(e).__name__}); entrando...", es_error=False)
            self._entrar_con_animacion(perfil)
