import os, json, hashlib
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.graphics import Color, RoundedRectangle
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

class TarjetaLogin(BoxLayout):
    def __init__(self, **kw):
        super().__init__(**kw)
        with self.canvas.before:
            Color(0.08, 0.12, 0.22, 1)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[24])
        self.bind(pos=lambda *x: setattr(self.rect, "pos", self.pos), size=lambda *x: setattr(self.rect, "size", self.size))

class PantallaAccesoLiria(BoxLayout):
    def __init__(self, on_login_ok, **kw):
        super().__init__(orientation="vertical", padding=16, spacing=10, **kw)
        self.on_login_ok = on_login_ok
        self.rol_sel = "Comercio"
        self.construir_vista()

    def construir_vista(self):
        self.clear_widgets()
        activa, id_dev = verificar_licencia()
        perfil = cargar_perfil()
        self.add_widget(Label(text="[b][size=25sp][color=#00f0ff]LIRIA AI 1000x[/color][/size][/b]\n[size=12sp][color=#94a3b8]Sistema Inteligente de Negocios y Creación[/color][/size]", markup=True, size_hint_y=0.16, halign="center"))
        self.tarjeta = TarjetaLogin(orientation="vertical", padding=14, spacing=8, size_hint_y=0.74)
        if perfil:
            badge = "[color=#10b981]LICENCIA PRO ACTIVA[/color]" if activa else f"[color=#f59e0b]PRUEBA • ID: {id_dev}[/color]"
            self.tarjeta.add_widget(Label(text=f"[b][size=20sp]Hola, {perfil['nombre']}[/size][/b]\n[color=#38bdf8]{perfil['negocio']}[/color] • {perfil['rol']}\n[size=12sp]{badge}[/size]", markup=True, halign="center", size_hint_y=0.34))
            self.inp_pin = TextInput(hint_text="Ingresa tu PIN (4 dígitos)", password=True, multiline=False, input_filter="int", font_size="16sp", size_hint_y=0.18, halign="center")
            self.tarjeta.add_widget(self.inp_pin)
            b_ent = BotonPro(text="Entrar con PIN", bg_color=(0.06, 0.72, 0.5, 1), bold=True, size_hint_y=0.18)
            b_ent.bind(on_press=lambda *x: self.validar_pin(perfil))
            self.tarjeta.add_widget(b_ent)
            if _bio_disponible():
                b_face = BotonPro(text="Entrar con Reconocimiento Facial", bg_color=(0.12, 0.48, 0.85, 1), bold=True, size_hint_y=0.16)
                b_face.bind(on_press=lambda *x: self.escanear_rostro_camara(perfil, registrar=False))
                self.tarjeta.add_widget(b_face)
            fila = BoxLayout(orientation="horizontal", spacing=6, size_hint_y=0.14)
            b_n = BotonPro(text="Nueva Cuenta", bg_color=(0.22, 0.30, 0.45, 1), font_size="12sp")
            b_n.bind(on_press=lambda *x: self.mostrar_reg())
            b_v = BotonPro(text="Soy el Creador", bg_color=(0.48, 0.20, 0.82, 1), font_size="12sp")
            b_v.bind(on_press=lambda *x: self.mostrar_panel_creador())
            fila.add_widget(b_n)
            fila.add_widget(b_v)
            self.tarjeta.add_widget(fila)
        else:
            self.mostrar_reg()
        self.lbl_msg = Label(text="", markup=True, color=(0.98, 0.45, 0.45, 1), size_hint_y=0.08, font_size="12sp")
        self.add_widget(self.tarjeta)
        self.add_widget(self.lbl_msg)
    def mostrar_reg(self):
        self.tarjeta.clear_widgets()
        self.tarjeta.add_widget(Label(text="[b]Crea tu Cuenta Comercial[/b]", markup=True, size_hint_y=0.14))
        self.inp_nom = TextInput(hint_text="Tu Nombre", multiline=False, size_hint_y=0.16)
        self.inp_neg = TextInput(hint_text="Nombre de tu Negocio", multiline=False, size_hint_y=0.16)
        self.inp_pin_r = TextInput(hint_text="PIN de 4 dígitos", password=True, multiline=False, input_filter="int", size_hint_y=0.16)
        fila_c = BoxLayout(orientation="horizontal", spacing=6, size_hint_y=0.20)
        bc = BotonPro(text="Crear Cuenta", bg_color=(0.06, 0.72, 0.5, 1), bold=True)
        bc.bind(on_press=self.reg)
        b_cr = BotonPro(text="Soy el Creador", bg_color=(0.48, 0.20, 0.82, 1), bold=True)
        b_cr.bind(on_press=lambda *x: self.mostrar_panel_creador())
        fila_c.add_widget(bc)
        fila_c.add_widget(b_cr)
        for w in [self.inp_nom, self.inp_neg, self.inp_pin_r, fila_c]:
            self.tarjeta.add_widget(w)

    def reg(self, *a):
        nom, neg, pin = self.inp_nom.text.strip(), self.inp_neg.text.strip(), self.inp_pin_r.text.strip()
        if len(nom) < 2 or len(pin) < 4:
            self.lbl_msg.text = "Escribe tu nombre y PIN de 4 dígitos."
            return
        self.on_login_ok(guardar_perfil(nom, neg, self.rol_sel, pin))

    def validar_pin(self, perfil):
        if _hpin(self.inp_pin.text.strip()) == perfil.get("pin_hash"):
            self.on_login_ok(perfil)
        else:
            self.lbl_msg.text = "PIN incorrecto."

    def mostrar_panel_creador(self):
        self.tarjeta.clear_widgets()
        self.tarjeta.add_widget(Label(text="[b][color=#c084fc]BÓVEDA BIOMÉTRICA DEL CREADOR[/color][/b]", markup=True, size_hint_y=0.12))
        self.c_noms = TextInput(hint_text="Tus DOS NOMBRES", multiline=False, size_hint_y=0.14)
        self.c_apes = TextInput(hint_text="Tus DOS APELLIDOS", multiline=False, size_hint_y=0.14)
        self.c_ced = TextInput(hint_text="Número de Cédula", multiline=False, input_filter="int", size_hint_y=0.14)
        self.c_clv = TextInput(hint_text="Clave Secreta de Creador", password=True, multiline=False, size_hint_y=0.14)
        b_ok = BotonPro(text="Verificar Identidad (Gratis VIP)", bg_color=(0.48, 0.20, 0.82, 1), bold=True, size_hint_y=0.16)
        b_ok.bind(on_press=lambda *x: self.verificar_creador(con_rostro=False))
        b_rf = BotonPro(text="Verificar + Escanear/Guardar Rostro", bg_color=(0.06, 0.65, 0.85, 1), bold=True, size_hint_y=0.16)
        b_rf.bind(on_press=lambda *x: self.verificar_creador(con_rostro=True))
        for w in [self.c_noms, self.c_apes, self.c_ced, self.c_clv, b_ok, b_rf]:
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
