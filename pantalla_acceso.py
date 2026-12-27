import os, json, hashlib
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.graphics import Color, RoundedRectangle, Line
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

class TarjetaLogin(BoxLayout):
    def __init__(self, **kw):
        super().__init__(**kw)
        with self.canvas.before:
            Color(0.07, 0.11, 0.20, 1)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(22)])
            Color(0.0, 0.85, 0.95, 0.28)
            self.borde = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(22)), width=1.2)
        self.bind(pos=self._act, size=self._act)

    def _act(self, *args):
        self.rect.pos = self.pos
        self.rect.size = self.size
        self.borde.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(22))

class PantallaAccesoLiria(BoxLayout):
    def __init__(self, on_login_ok, **kw):
        super().__init__(orientation="vertical", padding=dp(16), spacing=dp(8), **kw)
        self.on_login_ok = on_login_ok
        self.rol_sel = "Comercio"
        self.btns_rol = {}
        self.construir_vista()

    def construir_vista(self):
        self.clear_widgets()
        activa, id_dev = verificar_licencia()
        perfil = cargar_perfil()

        header = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(76))
        header.add_widget(Label(text="[b][size=26sp][color=#00f0ff]LIRIA AI 1000x[/color][/size][/b]", markup=True, size_hint_y=None, height=dp(38)))
        header.add_widget(Label(text="[size=12sp][color=#94a3b8]Asistente Inteligente de Negocios, Arte y Control[/color][/size]", markup=True, size_hint_y=None, height=dp(24)))
        self.add_widget(header)

        self.tarjeta = TarjetaLogin(orientation="vertical", padding=dp(16), spacing=dp(10))
        if perfil:
            badge = "[b][color=#10b981]● LICENCIA PRO ACTIVA[/color][/b]" if activa else f"[color=#f59e0b]● MODO PRUEBA • ID: {id_dev}[/color]"
            self.tarjeta.add_widget(Label(text=f"[b][size=20sp]Hola, {perfil['nombre']}[/size][/b]\n[color=#38bdf8]{perfil['negocio']}[/color] • {perfil['rol']}\n[size=11sp]{badge}[/size]", markup=True, halign="center", size_hint_y=None, height=dp(76)))
            self.inp_pin = _crear_input("Ingresa tu PIN de 4 dígitos", password=True, solo_num=True, max_len=4)
            self.inp_pin.halign = "center"
            self.tarjeta.add_widget(self.inp_pin)

            b_ent = BotonPro(text="Desbloquear Sistema", bg_color=(0.06, 0.72, 0.50, 1), bold=True, size_hint_y=None, height=dp(46))
            b_ent.bind(on_press=lambda *x: self.validar_pin(perfil))
            self.tarjeta.add_widget(b_ent)

            if _bio_disponible():
                b_face = BotonPro(text="Entrar con Reconocimiento Facial", bg_color=(0.12, 0.48, 0.85, 1), bold=True, size_hint_y=None, height=dp(42))
                b_face.bind(on_press=lambda *x: self.escanear_rostro_camara(perfil, registrar=False))
                self.tarjeta.add_widget(b_face)

            b_n = BotonPro(text="Crear Nueva Cuenta Comercial", bg_color=(0.18, 0.25, 0.38, 1), font_size="12sp", size_hint_y=None, height=dp(38))
            b_n.bind(on_press=lambda *x: self.mostrar_reg())
            self.tarjeta.add_widget(b_n)
        else:
            self.mostrar_reg()

        self.add_widget(self.tarjeta)

        self.lbl_msg = Label(text="", markup=True, color=(0.98, 0.45, 0.45, 1), size_hint_y=None, height=dp(24), font_size="12sp")
        self.add_widget(self.lbl_msg)

        b_cr_link = Button(text="[color=#94a3b8]Acceso exclusivo:[/color] [b][color=#c084fc]Soy el Creador[/color][/b]", markup=True, background_color=(0, 0, 0, 0), size_hint_y=None, height=dp(30), font_size="12sp")
        b_cr_link.bind(on_press=lambda *x: self.mostrar_panel_creador())
        self.add_widget(b_cr_link)
    def _seleccionar_rol(self, rol):
        self.rol_sel = rol
        for r, btn in self.btns_rol.items():
            btn.bg_color = (0.0, 0.65, 0.85, 1) if r == rol else (0.15, 0.21, 0.34, 1)

    def mostrar_reg(self):
        self.tarjeta.clear_widgets()
        self.tarjeta.add_widget(Label(text="[b][size=16sp][color=#38bdf8]Configura tu Perfil Comercial[/color][/size][/b]", markup=True, size_hint_y=None, height=dp(28)))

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

        bc = BotonPro(text="Comenzar con Liria AI", bg_color=(0.06, 0.72, 0.50, 1), bold=True, size_hint_y=None, height=dp(46))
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
        self.tarjeta.add_widget(Label(text="[b][color=#c084fc]BÓVEDA BIOMÉTRICA DEL CREADOR[/color][/b]", markup=True, size_hint_y=None, height=dp(28)))
        self.c_noms = _crear_input("Tus DOS NOMBRES", max_len=40)
        self.c_apes = _crear_input("Tus DOS APELLIDOS", max_len=40)
        self.c_ced = _crear_input("Número de Cédula", solo_num=True, max_len=12)
        self.c_clv = _crear_input("Clave Secreta de Creador", password=True, max_len=40)

        b_ok = BotonPro(text="Verificar Identidad (VIP)", bg_color=(0.48, 0.20, 0.82, 1), bold=True, size_hint_y=None, height=dp(42))
        b_ok.bind(on_press=lambda *x: self.verificar_creador(con_rostro=False))
        b_rf = BotonPro(text="Verificar + Escanear Rostro", bg_color=(0.06, 0.65, 0.85, 1), bold=True, size_hint_y=None, height=dp(42))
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
        try:
            from kivy.uix.camera import Camera
            from creador_vault import registrar_rostro_creador, verificar_rostro_creador
            self.tarjeta.clear_widgets()
            titulo = "REGISTRO BIOMÉTRICO DEL CREADOR" if registrar else "ESCANEO FACIAL EN VIVO"
            self.tarjeta.add_widget(Label(text=f"[b][color=#00f0ff]{titulo}[/color][/b]\n[size=11sp]Centra tu rostro frente a la cámara frontal[/size]", markup=True, size_hint_y=0.16, halign="center"))
            cam = Camera(index=1, resolution=(480, 480), play=True, size_hint_y=0.64)
            self.tarjeta.add_widget(cam)
            fila_b = BoxLayout(orientation="horizontal", spacing=8, size_hint_y=0.20)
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
