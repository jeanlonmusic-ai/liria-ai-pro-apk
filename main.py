import os, re, json, threading, urllib.parse, webbrowser
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.uix.image import Image
from kivy.core.window import Window
from kivy.core.clipboard import Clipboard
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.utils import platform

from permisos_android import solicitar_permisos_liria
from respaldo_usuario import crear_respaldo_liria
from boveda_cripto import activar_watchdog_global
from centinela_supremo import defensa_suprema_arranque, activar_pantalla_antiespia
from fortaleza_liria import verificar_integridad_nucleo, mantenimiento_preventivo
from antivirus_supremo import barrer_todos_los_plugins
from guardian_cliente import proteger_datos_negocio_cliente
from escudo_10000x import sanear_proyecto_completo
from pantalla_acceso import PantallaAccesoLiria
from ui_botones import BotonPro
from interfaz_pro_ui import mostrar_bienvenida_personalizada, crear_barra_navegacion_inferior
from fabrica_apps_creador import abrir_panel_creador_supremo
from doble_biometria_creador import abrir_asistente_doble_biometria
from negocio_ui_rapida import obtener_barra_resumen_vivo, abrir_centro_tactil_negocio
from catalogo_poderes import PODERES_CATEGORIAS
from asistente_ia import responder_comando
from android_nativo import hablar_android, escuchar_voz_android, compartir_archivo_android
from licencias import verificar_licencia, usos_gratis_restantes, registrar_uso_gratis, activar_con_clave, detalle_licencia_actual
from datos_pago import PAGO_DATA, obtener_texto_pago_completo, obtener_texto_copiar_pago
from conciencia_viva import obtener_pulso_vital

Window.clearcolor = (0.04, 0.06, 0.11, 1)

def _forzar_vertical_android():
    if platform == "android":
        try:
            from jnius import autoclass
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            ActivityInfo = autoclass("android.content.pm.ActivityInfo")
            PythonActivity.mActivity.setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_PORTRAIT)
        except Exception:
            pass

_forzar_vertical_android()

class LiriaApp(App):
    def build(self):
        _forzar_vertical_android()
        activar_watchdog_global()
        sanear_proyecto_completo()
        barrer_todos_los_plugins()
        proteger_datos_negocio_cliente()
        mantenimiento_preventivo()
        ok_def, msg_def = defensa_suprema_arranque()
        ok_nuc, msg_nuc = verificar_integridad_nucleo()
        if not ok_def or not ok_nuc:
            box_err = BoxLayout(orientation="vertical", padding=dp(20))
            box_err.add_widget(Label(text=f"BLOQUEO DE SEGURIDAD:\n{msg_def}\n{msg_nuc}", color=(1, 0.3, 0.3, 1), halign="center"))
            return box_err

        self.title = "Liria AI 1000x PRO"
        self.voz_activa = False
        self.historial = ""
        self.perfil_activo = {"nombre": "Socio", "negocio": "Liria AI", "creador": False}
        self.raiz = BoxLayout(orientation="vertical")
        self.raiz.add_widget(PantallaAccesoLiria(on_login_ok=self.iniciar_espacio_principal))
        return self.raiz

    def on_start(self):
        solicitar_permisos_liria()

    def on_resume(self):
        _forzar_vertical_android()
        return True

    def iniciar_espacio_principal(self, perfil):
        self.perfil_activo = perfil
        self.raiz.clear_widgets()
        activar_pantalla_antiespia()

        cont = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(6))
        top = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(44), spacing=dp(4))
        self.lbl_estado = Label(text=f"[b][color=#00f0ff]Liria AI PRO[/color][/b] • {perfil.get('nombre', 'Socio')}", markup=True, font_size="13sp", halign="left")
        top.add_widget(self.lbl_estado)

        b_neg = BotonPro(text="Caja", bg_color=(0.06, 0.72, 0.50, 1), size_hint_x=0.22, font_size="12sp")
        b_neg.bind(on_press=lambda *a: abrir_centro_tactil_negocio(self.accion_rapida, self.refrescar_barra))
        b_pod = BotonPro(text="Poderes", bg_color=(0.35, 0.22, 0.72, 1), size_hint_x=0.25, font_size="12sp")
        b_pod.bind(on_press=lambda *a: self.abrir_menu_poderes())
        b_pro = BotonPro(text="PRO", bg_color=(0.85, 0.55, 0.10, 1), size_hint_x=0.18, font_size="12sp")
        b_pro.bind(on_press=lambda *a: self.abrir_modal_licencia())
        top.add_widget(b_neg); top.add_widget(b_pod); top.add_widget(b_pro)

        if perfil.get("creador"):
            b_cr = BotonPro(text="Creador", bg_color=(0.55, 0.18, 0.85, 1), size_hint_x=0.24, font_size="12sp")
            b_cr.bind(on_press=lambda *a: abrir_panel_creador_supremo(self))
            top.add_widget(b_cr)
        cont.add_widget(top)

        self.lbl_barra_vivo = Label(text=obtener_barra_resumen_vivo(), markup=True, size_hint_y=None, height=dp(24), font_size="12sp")
        cont.add_widget(self.lbl_barra_vivo)

        self.scroll = ScrollView(size_hint=(1, 1))
        self.chat_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(8), padding=dp(6))
        self.chat_box.bind(minimum_height=self.chat_box.setter("height"))
        self.scroll.add_widget(self.chat_box)
        cont.add_widget(self.scroll)

        fila_in = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(46), spacing=dp(6))
        self.entrada = TextInput(hint_text="Escribe o habla con Liria...", multiline=False, font_size="14sp")
        self.entrada.bind(on_text_validate=self.enviar_mensaje)
        b_voz = BotonPro(text="Voz", bg_color=(0.15, 0.45, 0.78, 1), size_hint_x=0.18, font_size="12sp")
        b_voz.bind(on_press=lambda *a: escuchar_voz_android(self.accion_rapida))
        b_env = BotonPro(text="Enviar", bg_color=(0.06, 0.72, 0.50, 1), size_hint_x=0.22, font_size="12sp")
        b_env.bind(on_press=self.enviar_mensaje)
        fila_in.add_widget(self.entrada); fila_in.add_widget(b_voz); fila_in.add_widget(b_env)
        cont.add_widget(fila_in)

        cont.add_widget(crear_barra_navegacion_inferior(self))
        self.raiz.add_widget(cont)

        self.agregar_chat("Liria AI", f"¡Hola {perfil.get('nombre', 'Socio')}! Estoy lista para ayudarte con tu negocio, arte o seguridad.")
        if not perfil.get("creador"):
            Clock.schedule_once(lambda dt: mostrar_bienvenida_personalizada(self), 0.6)
        Clock.schedule_interval(self._pulso_background, 60)

    def refrescar_barra(self):
        if hasattr(self, "lbl_barra_vivo"):
            self.lbl_barra_vivo.text = obtener_barra_resumen_vivo()

    def _pulso_background(self, dt):
        msg, _ = obtener_pulso_vital(self.perfil_activo)
        if msg:
            self.agregar_chat("Liria AI", msg)
    def agregar_chat(self, emisor, texto):
        if texto == "__LIMPIAR__":
            self.chat_box.clear_widgets()
            return
        ruta_img = None
        for pref in ("IMG_MANGA::", "IMG_BIZ::", "RECIBO_PNG::"):
            if texto.startswith(pref):
                partes = texto.split("::", 2)
                if len(partes) == 3:
                    ruta_img, texto = partes[1], partes[2]
                break

        lbl = Label(text=f"[b][color=#38bdf8]{emisor}:[/color][/b] {texto}", markup=True, size_hint_y=None, halign="left", valign="top", font_size="13sp")
        lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (w - dp(12), None)))
        lbl.bind(texture_size=lambda inst, ts: setattr(inst, "height", ts[1] + dp(10)))
        self.chat_box.add_widget(lbl)

        if ruta_img and os.path.exists(ruta_img):
            img_w = Image(source=ruta_img, size_hint_y=None, height=dp(260), allow_stretch=True)
            self.chat_box.add_widget(img_w)
            b_sh = BotonPro(text="Compartir Imagen", bg_color=(0.12, 0.55, 0.85, 1), size_hint_y=None, height=dp(36), font_size="12sp")
            b_sh.bind(on_press=lambda *a, r=ruta_img: compartir_archivo_android(r))
            self.chat_box.add_widget(b_sh)

        Clock.schedule_once(lambda dt: setattr(self.scroll, "scroll_y", 0), 0.1)

    def accion_rapida(self, cmd):
        self.entrada.text = cmd
        self.enviar_mensaje()

    def enviar_mensaje(self, *args):
        txt = self.entrada.text.strip()
        if not txt:
            return
        self.entrada.text = ""
        self.agregar_chat("Tú", txt)

        if txt.lower() in ("respaldo", "crear respaldo", "guardar respaldo", "guardar memoria"):
            _, msg_resp = crear_respaldo_liria()
            self.agregar_chat("Liria AI", msg_resp)
            return

        activa, _ = verificar_licencia()
        if not activa and not self.perfil_activo.get("creador"):
            rest = usos_gratis_restantes()
            if rest <= 0:
                self.agregar_chat("Liria PRO", "Has alcanzado el límite de prueba gratuita. Toca el botón dorado 'PRO' arriba para activar tu licencia.")
                self.abrir_modal_licencia()
                return
            registrar_uso_gratis()

        def _procesar():
            resp = responder_comando(txt, self.historial, self.perfil_activo)
            self.historial = (self.historial + f"\nU:{txt}\nL:{resp}")[-1200:]
            Clock.schedule_once(lambda dt: self._mostrar_respuesta(resp), 0)

        threading.Thread(target=_procesar, daemon=True).start()

    def _mostrar_respuesta(self, resp):
        self.agregar_chat("Liria AI", resp)
        self.refrescar_barra()
        if self.voz_activa:
            hablar_android(resp[:220])

    def abrir_menu_poderes(self):
        box = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(6))
        sc = ScrollView()
        grid = GridLayout(cols=2, spacing=dp(6), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        pop = Popup(title="Superpoderes Liria AI 1000x", content=box, size_hint=(0.95, 0.85))
        for nom, cmd in PODERES_CATEGORIAS:
            b = BotonPro(text=nom, bg_color=(0.14, 0.25, 0.45, 1), size_hint_y=None, height=dp(44), font_size="11sp")
            b.bind(on_press=lambda inst, c=cmd: (pop.dismiss(), self.accion_rapida(c)))
            grid.add_widget(b)
        sc.add_widget(grid)
        box.add_widget(sc)
        b_c = BotonPro(text="Cerrar", bg_color=(0.4, 0.4, 0.45, 1), size_hint_y=None, height=dp(40))
        b_c.bind(on_press=pop.dismiss)
        box.add_widget(b_c)
        pop.open()

    def abrir_modal_licencia(self):
        box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        box.add_widget(Label(text=f"[b]Estado:[/b] {detalle_licencia_actual()}\n\n{obtener_texto_pago_completo()}", markup=True, font_size="12sp", halign="center"))
        inp_k = TextInput(hint_text="Pega aquí tu clave LIRIA-VIP-...", multiline=False, size_hint_y=None, height=dp(42))
        box.add_widget(inp_k)
        fila = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(42), spacing=dp(6))
        b_act = BotonPro(text="Activar Clave", bg_color=(0.06, 0.72, 0.50, 1))
        b_cop = BotonPro(text="Copiar Pago", bg_color=(0.15, 0.45, 0.80, 1))
        b_wa = BotonPro(text="Enviar Capture WA", bg_color=(0.10, 0.65, 0.35, 1))
        fila.add_widget(b_act); fila.add_widget(b_cop); fila.add_widget(b_wa)
        box.add_widget(fila)
        pop = Popup(title="Activación Liria AI 1000x PRO", content=box, size_hint=(0.95, 0.82))
        b_act.bind(on_press=lambda *a: (self.agregar_chat("Licencia", activar_con_clave(inp_k.text)[1]), pop.dismiss()))
        b_cop.bind(on_press=lambda *a: Clipboard.copy(obtener_texto_copiar_pago()))
        b_wa.bind(on_press=lambda *a: webbrowser.open("https://" + f"wa.me/{PAGO_DATA['wa_num']}?text={urllib.parse.quote('Hola, envío comprobante para activar Liria AI 1000x PRO')}"))
        pop.open()

if __name__ == "__main__":
    LiriaApp().run()
