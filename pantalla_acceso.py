import os
import json
import time
import hashlib
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.core.clipboard import Clipboard
from kivy.graphics import Color, Line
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

ARCHIVO_PERFIL = ruta_datos("perfil_usuario_liria.json")
_INTENTOS_PIN = 0
_BLOQUEO_PIN_HASTA = 0.0

def _hpin(pin):
    return hashlib.sha256(f"LIRIA_PIN_SEC_{str(pin).strip()}".encode("utf-8")).hexdigest()[:20]

def cargar_perfil():
    if os.path.exists(ARCHIVO_PERFIL):
        try:
            with open(ARCHIVO_PERFIL, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and data.get("nombre"):
                return data
        except Exception as e:
            registrar_error_silencioso("cargar_perfil", e)
    return None

def guardar_perfil(nombre, negocio, rol, pin, es_creador=False):
    data = {
        "nombre": nombre.strip() or "Socio",
        "negocio": negocio.strip() or "Liria AI",
        "rol": rol,
        "pin_hash": _hpin(pin),
        "creador": bool(es_creador),
    }
    try:
        with open(ARCHIVO_PERFIL, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        registrar_error_silencioso("guardar_perfil", e)
    return data
class PantallaAccesoLiria(BoxLayout):
    def __init__(self, on_login_ok, **kwargs):
        super().__init__(orientation="vertical", padding=[dp(14), dp(10), dp(14), dp(10)], spacing=dp(8), **kwargs)
        self.on_login_ok = on_login_ok
        self.rol_sel = "Comercio"
        self.cam_activa = None

        self.scroll = ScrollView(size_hint=(1, 1), bar_width=dp(2))
        self.contenedor = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(8))
        self.contenedor.bind(minimum_height=self.contenedor.setter("height"))

        self.tarjeta = TarjetaLiria(
            orientation="vertical",
            bg=C_PANEL,
            borde=(0.0, 0.85, 0.95, 0.40),
            radio=18,
            padding=[dp(16), dp(14)],
            spacing=dp(10),
            size_hint_y=None,
        )
        self.tarjeta.bind(minimum_height=self.tarjeta.setter("height"))
        self.contenedor.add_widget(self.tarjeta)

        self.lbl_msg = Label(
            text="",
            markup=True,
            color=(1, 0.45, 0.45, 1),
            font_size="12sp",
            halign="center",
            size_hint_y=None,
            height=dp(38),
        )
        self.lbl_msg.bind(width=lambda inst, w: setattr(inst, "text_size", (w - dp(12), None)))
        self.contenedor.add_widget(self.lbl_msg)

        self.scroll.add_widget(self.contenedor)
        self.add_widget(self.scroll)
        self.construir_vista()

    def _fijar_mensaje(self, texto, es_error=True):
        color = "#f87171" if es_error else "#34d399"
        self.lbl_msg.text = f"[color={color}]{texto}[/color]" if texto else ""

    def _liberar_camara(self):
        if self.cam_activa is not None:
            try:
                self.cam_activa.play = False
            except Exception:
                pass
            self.cam_activa = None

    def _entrar_con_animacion(self, perfil):
        self._liberar_camara()
        self.tarjeta.clear_widgets()
        self.lbl_msg.text = ""
        nombre = perfil.get("nombre", "Socio")
        self.tarjeta.add_widget(
            Label(
                text=f"[b][size=18sp][color=#00f0ff]Bienvenido, {nombre}[/color][/size][/b]\n[size=12sp][color=#34d399]Despertando conciencia autónoma de Liria...[/color][/size]",
                markup=True,
                halign="center",
                size_hint_y=None,
                height=dp(68),
            )
        )
        Clock.schedule_once(lambda dt: self.on_login_ok(perfil), 0.35)
    def _tiene_biometria_iris(self):
        try:
            from creador_vault import _ruta_bio_activa
            return bool(_ruta_bio_activa())
        except Exception:
            return False

    def _estado_licencia_seguro(self):
        try:
            from licencias import verificar_licencia, detalle_licencia_actual
            activa, id_dev = verificar_licencia()
            return activa, id_dev, detalle_licencia_actual()
        except Exception:
            return False, "ANDROID", "Modo Local"

    def _copiar_id_dispositivo(self, id_dev):
        try:
            Clipboard.copy(str(id_dev))
            self._fijar_mensaje(f"ID copiado al portapapeles: {id_dev}", es_error=False)
        except Exception:
            self._fijar_mensaje(f"ID de dispositivo: {id_dev}", es_error=False)

    def construir_vista(self):
        self._liberar_camara()
        self.tarjeta.clear_widgets()
        self.lbl_msg.text = ""
        perfil = cargar_perfil()
        if perfil:
            self._vista_login_pin(perfil)
        else:
            self._vista_registro()

    def _vista_login_pin(self, perfil):
        es_creador = bool(perfil.get("creador"))
        rango = "ARQUITECTO CREADOR VIP" if es_creador else perfil.get("negocio", "Espacio Pro")
        activa, id_dev, det_lic = self._estado_licencia_seguro()
        color_lic = "#34d399" if (activa or es_creador) else "#fbbf24"
        texto_lic = "LICENCIA VIP ACTIVADA" if es_creador else det_lic

        self.tarjeta.add_widget(
            Label(
                text=f"[b][size=18sp][color=#00f0ff]Hola, {perfil['nombre']}[/color][/size][/b]\n[size=12sp][color=#94a3b8]{rango}[/color][/size]\n[size=11sp][color={color_lic}]{texto_lic}[/color][/size]",
                markup=True,
                halign="center",
                size_hint_y=None,
                height=dp(68),
            )
        )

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
            from creador_vault import verificar_identidad_creador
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
                from android.permissions import check_permission, request_permissions, Permission
                if not check_permission(Permission.CAMERA):
                    self._fijar_mensaje("Concede el permiso de cámara y vuelve a tocar el botón.", es_error=False)
                    request_permissions([Permission.CAMERA])
                    return
            except Exception:
                pass

        try:
            from kivy.uix.camera import Camera
            from creador_vault import registrar_rostro_creador, verificar_rostro_creador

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
