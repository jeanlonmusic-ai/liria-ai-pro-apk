import os, json, math, hashlib
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.graphics import Color, Rectangle, RoundedRectangle, Line, Ellipse
from kivy.metrics import dp
from kivy.utils import platform
from ui_botones import BotonPro
from licencias import verificar_licencia, generar_clave_para_cliente, activar_con_clave, obtener_id_dispositivo

def _dir_datos():
    if platform == "android":
        try:
            from android.storage import app_storage_path
            return app_storage_path()
        except Exception:
            pass
    return "."

def _ruta_perfil():
    return os.path.join(_dir_datos(), "perfil_usuario_liria.json")

def _hpin(p):
    return hashlib.sha256(f"LP:{p.strip()}".encode()).hexdigest()[:16]

def cargar_perfil():
    ruta = _ruta_perfil()
    if os.path.exists(ruta):
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return None

def guardar_perfil(nom, neg, rol, pin, es_creador=False):
    d = {"nombre": nom.strip().title(), "negocio": neg.strip() or "Liria AI HQ", "rol": rol, "pin_hash": _hpin(pin), "creador": es_creador}
    try:
        with open(_ruta_perfil(), "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
    return d

def _bio_disponible():
    try:
        from creador_vault import _ruta_bio_activa
        return _ruta_bio_activa()
    except Exception:
        return False

def _crear_input(hint, password=False, solo_num=False, max_len=40):
    inp = TextInput(
        hint_text=hint,
        password=password,
        multiline=False,
        input_filter="int" if solo_num else None,
        font_size="14sp",
        size_hint_y=None,
        height=dp(44),
        padding=[dp(12), dp(11), dp(12), dp(11)],
        background_normal="",
        background_active="",
        background_color=(0.12, 0.17, 0.29, 1),
        foreground_color=(0.95, 0.98, 1, 1),
        hint_text_color=(0.55, 0.65, 0.80, 1),
        cursor_color=(0, 0.94, 1, 1),
    )
    if max_len:
        inp.bind(text=lambda inst, val: setattr(inst, "text", val[:max_len]) if len(val) > max_len else None)
    return inp

class BannerFondoLiria(FloatLayout):
    def __init__(self, **kw):
        super().__init__(size_hint_y=None, height=dp(150), **kw)
        with self.canvas.before:
            Color(0.05, 0.09, 0.18, 1)
            self.bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(20)])
            Color(0.0, 0.85, 0.95, 0.14)
            self.halo_ext = Ellipse(pos=self.pos, size=(dp(150), dp(150)))
            Color(0.55, 0.20, 0.90, 0.18)
            self.halo_int = Ellipse(pos=self.pos, size=(dp(105), dp(105)))
            Color(0.0, 0.90, 1.0, 0.35)
            self.borde = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(20)), width=1.2)
            self.anillo1 = Line(circle=(self.center_x, self.center_y, dp(52)), width=1.4)
            Color(0.75, 0.35, 1.0, 0.45)
            self.anillo2 = Line(circle=(self.center_x, self.center_y, dp(38)), width=1.1)
        self.bind(pos=self._act, size=self._act)

        for img_candidata in ("presplash.png", "icon.png"):
            if os.path.exists(img_candidata):
                im = Image(source=img_candidata, size_hint=(None, None), size=(dp(76), dp(76)), pos_hint={"center_x": 0.5, "center_y": 0.58}, allow_stretch=True)
                self.add_widget(im)
                break
        else:
            self.add_widget(Label(text="[b][size=28sp][color=#00f0ff]L[/color][/size][/b]", markup=True, pos_hint={"center_x": 0.5, "center_y": 0.58}))

        self.add_widget(Label(
            text="[b][size=12sp][color=#38bdf8]NÚCLEO NEURONAL AUTÓNOMO • ONLINE[/color][/size][/b]",
            markup=True,
            pos_hint={"center_x": 0.5, "y": 0.04},
            size_hint_y=None,
            height=dp(24)
        ))

    def _act(self, *args):
        self.bg.pos = self.pos
        self.bg.size = self.size
        cx, cy = self.center_x, self.center_y + dp(10)
        self.halo_ext.pos = (cx - dp(75), cy - dp(75))
        self.halo_int.pos = (cx - dp(52.5), cy - dp(52.5))
        self.borde.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(20))
        self.anillo1.circle = (cx, cy, dp(52))
        self.anillo2.circle = (cx, cy, dp(38))
class TarjetaLogin(BoxLayout):
    def __init__(self, **kw):
        super().__init__(**kw)
        with self.canvas.before:
            Color(0.07, 0.11, 0.20, 0.96)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(22)])
            Color(0.0, 0.85, 0.95, 0.30)
            self.borde = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(22)), width=1.2)
        self.bind(pos=self._act, size=self._act)

    def _act(self, *args):
        self.rect.pos = self.pos
        self.rect.size = self.size
        self.borde.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(22))

class PantallaAccesoLiria(BoxLayout):
    def __init__(self, on_login_ok, **kw):
        super().__init__(orientation="vertical", padding=[dp(16), dp(12), dp(16), dp(12)], spacing=dp(8), **kw)
        with self.canvas.before:
            Color(0.03, 0.05, 0.10, 1)
            self._bg_screen = Rectangle(pos=self.pos, size=self.size)
            Color(0.0, 0.75, 0.95, 0.08)
            self._orb_top = Ellipse(pos=self.pos, size=(dp(280), dp(280)))
            Color(0.50, 0.18, 0.85, 0.08)
            self._orb_bot = Ellipse(pos=self.pos, size=(dp(260), dp(260)))
        self.bind(pos=self._upd_bg, size=self._upd_bg)

        self.on_login_ok = on_login_ok
        self.rol_sel = "Comercio"
        self.btns_rol = {}
        self.construir_vista()

    def _upd_bg(self, *args):
        self._bg_screen.pos = self.pos
        self._bg_screen.size = self.size
        self._orb_top.pos = (self.right - dp(190), self.top - dp(190))
        self._orb_bot.pos = (self.x - dp(90), self.y - dp(80))

    def construir_vista(self):
        self.clear_widgets()
        activa, id_dev = verificar_licencia()
        perfil = cargar_perfil()

        header = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(64))
        header.add_widget(Label(text="[b][size=25sp][color=#00f0ff]LIRIA AI 1000x[/color][/size][/b]", markup=True, size_hint_y=None, height=dp(36)))
        header.add_widget(Label(text="[size=12sp][color=#94a3b8]Asistente Inteligente de Negocios, Arte y Control[/color][/size]", markup=True, size_hint_y=None, height=dp(22)))
        self.add_widget(header)

        self.add_widget(BannerFondoLiria())

        self.tarjeta = TarjetaLogin(orientation="vertical", padding=dp(14), spacing=dp(9), size_hint_y=None)
        self.tarjeta.bind(minimum_height=self.tarjeta.setter("height"))

        if perfil:
            badge = "[b][color=#10b981]● LICENCIA PRO ACTIVA[/color][/b]" if activa else f"[color=#f59e0b]● MODO PRUEBA • ID: {id_dev}[/color]"
            self.tarjeta.add_widget(Label(text=f"[b][size=19sp]Hola, {perfil['nombre']}[/size][/b]\n[color=#38bdf8]{perfil['negocio']}[/color] • {perfil['rol']}\n[size=11sp]{badge}[/size]", markup=True, halign="center", size_hint_y=None, height=dp(70)))
            self.inp_pin = _crear_input("Ingresa tu PIN de 4 dígitos", password=True, solo_num=True, max_len=4)
            self.inp_pin.halign = "center"
            self.tarjeta.add_widget(self.inp_pin)

            b_ent = BotonPro(text="Desbloquear Sistema", bg_color=(0.06, 0.72, 0.50, 1), bold=True, size_hint_y=None, height=dp(44))
            b_ent.bind(on_press=lambda *x: self.validar_pin(perfil))
            self.tarjeta.add_widget(b_ent)

            if _bio_disponible():
                b_face = BotonPro(text="Entrar con Reconocimiento Facial", bg_color=(0.12, 0.48, 0.85, 1), bold=True, size_hint_y=None, height=dp(40))
                b_face.bind(on_press=lambda *x: self.escanear_rostro_camara(perfil, registrar=False))
                self.tarjeta.add_widget(b_face)

            b_n = BotonPro(text="Crear Nueva Cuenta Comercial", bg_color=(0.18, 0.25, 0.38, 1), font_size="12sp", size_hint_y=None, height=dp(36))
            b_n.bind(on_press=lambda *x: self.mostrar_reg())
            self.tarjeta.add_widget(b_n)
        else:
            self.mostrar_reg()

        self.add_widget(self.tarjeta)

        self.lbl_msg = Label(text="", markup=True, color=(0.98, 0.45, 0.45, 1), size_hint_y=None, height=dp(22), font_size="12sp")
        self.add_widget(self.lbl_msg)

        b_cr_link = Button(text="[color=#94a3b8]Acceso exclusivo:[/color] [b][color=#c084fc]Soy el Creador[/color][/b]", markup=True, background_color=(0, 0, 0, 0), size_hint_y=None, height=dp(28), font_size="12sp")
        b_cr_link.bind(on_press=lambda *x: self.mostrar_panel_creador())
        self.add_widget(b_cr_link)

    def _seleccionar_rol(self, rol):
        self.rol_sel = rol
        for r, btn in self.btns_rol.items():
            btn.bg_color = (0.0, 0.65, 0.85, 1) if r == rol else (0.15, 0.21, 0.34, 1)
    def mostrar_reg(self):
        self.tarjeta.clear_widgets()
        self.tarjeta.add_widget(Label(text="[b][size=16sp][color=#38bdf8]Configura tu Perfil Comercial[/color][/size][/b]", markup=True, size_hint_y=None, height=dp(26)))

        self.inp_nom = _crear_input("Tu Nombre (ej. Carlos Pérez)", max_len=35)
        self.inp_neg = _crear_input("Nombre de tu Negocio o Proyecto", max_len=40)

        self.tarjeta.add_widget(Label(text="[size=11sp][color=#94a3b8]Selecciona tu enfoque principal:[/color][/size]", markup=True, size_hint_y=None, height=dp(18), halign="left"))
        fila_roles = BoxLayout(orientation="horizontal", spacing=dp(5), size_hint_y=None, height=dp(34))
        self.btns_rol = {}
        for r in ("Comercio", "Comida", "Servicios", "Arte/Manga"):
            b_r = BotonPro(text=r, bg_color=(0.0, 0.65, 0.85, 1) if r == self.rol_sel else (0.15, 0.21, 0.34, 1), font_size="11sp")
            b_r.bind(on_press=lambda inst, x=r: self._seleccionar_rol(x))
            self.btns_rol[r] = b_r
            fila_roles.add_widget(b_r)

        self.inp_pin_r = _crear_input("Crea un PIN de acceso (4 dígitos)", password=True, solo_num=True, max_len=4)

        bc = BotonPro(text="Comenzar con Liria AI", bg_color=(0.06, 0.72, 0.50, 1), bold=True, size_hint_y=None, height=dp(44))
        bc.bind(on_press=self.reg)

        for w in [self.inp_nom, self.inp_neg, fila_roles, self.inp_pin_r, bc]:
            self.tarjeta.add_widget(w)

        if cargar_perfil():
            b_vol = BotonPro(text="Volver al inicio de sesión", bg_color=(0.25, 0.30, 0.42, 1), font_size="12sp", size_hint_y=None, height=dp(36))
            b_vol.bind(on_press=lambda *x: self.construir_vista())
            self.tarjeta.add_widget(b_vol)

    def reg(self, *a):
        nom, neg, pin = self.inp_nom.text.strip(), self.inp_neg.text.strip(), self.inp_pin_r.text.strip()
        if len(nom) < 2:
            self.lbl_msg.text = "Por favor escribe tu nombre."
            return
        if len(pin) != 4:
            self.lbl_msg.text = "El PIN debe tener exactamente 4 dígitos."
            return
        self.lbl_msg.text = ""
        self.on_login_ok(guardar_perfil(nom, neg, self.rol_sel, pin))

    def validar_pin(self, perfil):
        if _hpin(self.inp_pin.text.strip()) == perfil.get("pin_hash"):
            self.lbl_msg.text = ""
            self.on_login_ok(perfil)
        else:
            self.lbl_msg.text = "PIN incorrecto. Intenta de nuevo."

    def mostrar_panel_creador(self):
        self.tarjeta.clear_widgets()
        self.tarjeta.add_widget(Label(text="[b][color=#c084fc]BÓVEDA BIOMÉTRICA DEL CREADOR[/color][/b]", markup=True, size_hint_y=None, height=dp(26)))
        self.c_noms = _crear_input("Tus DOS NOMBRES", max_len=40)
        self.c_apes = _crear_input("Tus DOS APELLIDOS", max_len=40)
        self.c_ced = _crear_input("Número de Cédula", solo_num=True, max_len=12)
        self.c_clv = _crear_input("Clave Secreta de Creador", password=True, max_len=40)

        b_ok = BotonPro(text="Verificar Identidad (VIP)", bg_color=(0.48, 0.20, 0.82, 1), bold=True, size_hint_y=None, height=dp(40))
        b_ok.bind(on_press=lambda *x: self.verificar_creador(con_rostro=False))
        b_rf = BotonPro(text="Verificar + Escanear Rostro", bg_color=(0.06, 0.65, 0.85, 1), bold=True, size_hint_y=None, height=dp(40))
        b_rf.bind(on_press=lambda *x: self.verificar_creador(con_rostro=True))
        b_back = BotonPro(text="Volver", bg_color=(0.25, 0.30, 0.42, 1), font_size="12sp", size_hint_y=None, height=dp(36))
        b_back.bind(on_press=lambda *x: self.construir_vista())

        for w in [self.c_noms, self.c_apes, self.c_ced, self.c_clv, b_ok, b_rf, b_back]:
            self.tarjeta.add_widget(w)

    def verificar_creador(self, con_rostro=False):
        try:
            from creador_vault import verificar_identidad_creador
        except Exception as e:
            self.lbl_msg.text = f"Error cargando bóveda: {e}"
            return
        noms, apes, ced, clv = self.c_noms.text, self.c_apes.text, self.c_ced.text, self.c_clv.text
        if not verificar_identidad_creador(noms, apes, ced, clv):
            self.lbl_msg.text = "Identidad de Creador no reconocida."
            return
        activar_con_clave(generar_clave_para_cliente(obtener_id_dispositivo(), "VIP"))
        nom_completo = f"{noms.strip().title()} {apes.strip().title()}"
        perfil = guardar_perfil(nom_completo, "Liria AI Creador VIP", "Creador Supremo", "0000", es_creador=True)
        if con_rostro:
            self.escanear_rostro_camara(perfil, registrar=True)
        else:
            self.on_login_ok(perfil)

    def escanear_rostro_camara(self, perfil, registrar=False):
        if platform == "android":
            try:
                from android.permissions import request_permissions, Permission
                request_permissions([Permission.CAMERA])
            except Exception:
                pass
        try:
            from kivy.uix.camera import Camera
            from creador_vault import registrar_rostro_creador, verificar_rostro_creador
            self.tarjeta.clear_widgets()
            titulo = "REGISTRO BIOMÉTRICO DEL CREADOR" if registrar else "ESCANEO FACIAL EN VIVO"
            self.tarjeta.add_widget(Label(text=f"[b][color=#00f0ff]{titulo}[/color][/b]\n[size=11sp]Centra tu rostro frente a la cámara frontal[/size]", markup=True, size_hint_y=None, height=dp(44), halign="center"))
            cam = Camera(index=1, resolution=(480, 480), play=True, size_hint_y=None, height=dp(210))
            self.tarjeta.add_widget(cam)
            fila_b = BoxLayout(orientation="horizontal", spacing=8, size_hint_y=None, height=dp(44))
            b_cap = BotonPro(text="Capturar Rostro", bg_color=(0.06, 0.72, 0.5, 1), bold=True)
            b_can = BotonPro(text="Cancelar", bg_color=(0.45, 0.45, 0.45, 1))

            def capturar(*a):
                carpeta_tmp = os.path.join(_dir_datos(), "tmp_liria")
                os.makedirs(carpeta_tmp, exist_ok=True)
                ruta_tmp = os.path.join(carpeta_tmp, "rostro_vivo.png")
                cam.export_to_png(ruta_tmp)
                cam.play = False
                if registrar:
                    ok, msg = registrar_rostro_creador(ruta_tmp)
                    self.lbl_msg.text = msg
                    if ok:
                        self.on_login_ok(perfil)
                    else:
                        self.construir_vista()
                else:
                    ok, pct = verificar_rostro_creador(ruta_tmp)
                    if ok:
                        self.on_login_ok(perfil)
                    else:
                        self.lbl_msg.text = f"Coincidencia insuficiente ({pct}%)."
                        self.construir_vista()

            def cancelar(*a):
                cam.play = False
                self.construir_vista()

            b_cap.bind(on_press=capturar)
            b_can.bind(on_press=cancelar)
            fila_b.add_widget(b_cap)
            fila_b.add_widget(b_can)
            self.tarjeta.add_widget(fila_b)
        except Exception as e:
            self.lbl_msg.text = f"Visor no disponible ({type(e).__name__}); entrando por identidad verificada."
            self.on_login_ok(perfil)
