import os
import json
import threading
import urllib.parse
import webbrowser
import traceback
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.uix.widget import Widget
from kivy.core.window import Window
from kivy.core.clipboard import Clipboard
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.utils import platform

from rutas_sistema import ruta_datos, registrar_error_silencioso
from tema_liria import (
    TarjetaLiria,
    BotonLiria,
    estilizar_caja,
    C_FONDO,
    C_PANEL,
    C_CIAN,
    C_ESMERALDA,
    C_VIOLETA,
    C_DORADO,
    C_ROJO,
    C_GRIS,
)

Window.clearcolor = C_FONDO
Window.softinput_mode = "below_target"

def _forzar_vertical_android():
    if platform == "android":
        try:
            from jnius import autoclass
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            ActivityInfo = autoclass("android.content.pm.ActivityInfo")
            PythonActivity.mActivity.setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_PORTRAIT)
        except Exception:
            pass
class BurbujaChat(BoxLayout):
    def __init__(self, bg, borde, **kwargs):
        super().__init__(orientation="vertical", size_hint_y=None, padding=[dp(14), dp(10)], spacing=dp(8), **kwargs)
        self.bind(minimum_height=self.setter("height"))
        estilizar_caja(self, bg=bg, borde=(*borde[:3], 0.45), radio=16, grosor=1.15)

class LiriaApp(App):
    def build(self):
        _forzar_vertical_android()
        self.title = "Liria AI 1000x PRO"
        self.voz_activa = True
        self.charla_continua = False
        self.historial = ""
        self._mensajes_guardados = []
        self._cargar_historial_persistente()
        self._procesando_msg = False
        self._burbuja_pensando = None
        self._ev_pulso = None
        self.perfil_activo = {"nombre": "Socio", "negocio": "Liria AI", "rol": "Comercio", "creador": False}
        self.raiz = BoxLayout(orientation="vertical")
        try:
            from aura_biometrica import registrar_toque_pantalla
            Window.bind(on_touch_down=lambda win, touch: registrar_toque_pantalla(touch))
        except Exception:
            pass
        self._mostrar_pantalla_acceso()
        return self.raiz

    def _mostrar_pantalla_acceso(self):
        if self._ev_pulso is not None:
            try:
                self._ev_pulso.cancel()
            except Exception:
                pass
            self._ev_pulso = None
        self.raiz.clear_widgets()
        try:
            from pantalla_acceso import PantallaAccesoLiria
            self.raiz.add_widget(PantallaAccesoLiria(on_login_ok=self.iniciar_espacio_principal))
        except Exception:
            self.raiz.add_widget(self._crear_pantalla_error("Error al cargar PantallaAccesoLiria", traceback.format_exc()))
    def _cargar_historial_persistente(self):
        ruta_h = ruta_datos("historial_chat_ui.json")
        if os.path.exists(ruta_h):
            try:
                with open(ruta_h, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    self.historial = str(data.get("contexto", ""))[-1400:]
                    msgs = data.get("mensajes", [])
                    if isinstance(msgs, list):
                        self._mensajes_guardados = msgs[-8:]
            except Exception:
                pass

    def _guardar_historial_persistente(self):
        try:
            with open(ruta_datos("historial_chat_ui.json"), "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "contexto": self.historial[-1400:],
                        "mensajes": self._mensajes_guardados[-12:],
                    },
                    f,
                    ensure_ascii=False,
                )
        except Exception:
            pass

    def _crear_pantalla_error(self, titulo, detalle):
        registrar_error_silencioso(titulo, detalle)
        sc = ScrollView()
        box = BoxLayout(orientation="vertical", padding=dp(16), size_hint_y=None)
        box.bind(minimum_height=box.setter("height"))
        lbl_t = Label(text=f"[b][color=#ff4444]{titulo}[/color][/b]", markup=True, size_hint_y=None, height=dp(40))
        lbl_d = Label(text=detalle, color=(1, 0.85, 0.85, 1), font_size="11sp", size_hint_y=None, halign="left", valign="top")
        lbl_d.bind(width=lambda inst, w: setattr(inst, "text_size", (w - dp(20), None)))
        lbl_d.bind(texture_size=lambda inst, ts: setattr(inst, "height", ts[1] + dp(20)))
        box.add_widget(lbl_t)
        box.add_widget(lbl_d)
        sc.add_widget(box)
        return sc

    def on_start(self):
        Clock.schedule_once(self._inicializar_servicios_seguros, 0.35)

    def _inicializar_servicios_seguros(self, dt=0):
        try:
            from permisos_android import solicitar_permisos_liria
            solicitar_permisos_liria()
        except Exception as e:
            registrar_error_silencioso("on_start_permisos", e)

        try:
            from android_nativo import inicializar_tts_android
            inicializar_tts_android()
        except Exception as e:
            registrar_error_silencioso("on_start_tts", e)
    def on_pause(self):
        self.charla_continua = False
        if hasattr(self, "b_hablar_live"):
            self.b_hablar_live.text = "Hablar"
            self.b_hablar_live.bg_color = C_CIAN
        try:
            from android_nativo import detener_voz_android
            detener_voz_android()
        except Exception:
            pass
        return True

    def on_resume(self):
        _forzar_vertical_android()
        return True

    def on_stop(self):
        self._guardar_historial_persistente()
        try:
            from android_nativo import detener_voz_android
            detener_voz_android()
        except Exception:
            pass

    def _hablar_vivo(self, texto):
        if not self.voz_activa or not texto:
            return
        try:
            from dsp_vocal_liria import hablar_con_cuerdas_vocales
            es_arq = bool(self.perfil_activo.get("creador"))
            hablar_con_cuerdas_vocales(texto, es_creador=es_arq, con_gesto=True)
        except Exception:
            try:
                from android_nativo import hablar_android
                hablar_android(texto)
            except Exception:
                pass

    def alternar_voz(self, btn):
        self.voz_activa = not self.voz_activa
        btn.text = "Voz: ON" if self.voz_activa else "Voz: OFF"
        btn.bg_color = C_ESMERALDA if self.voz_activa else C_GRIS
        try:
            from android_nativo import detener_voz_android
            if self.voz_activa:
                self._hablar_vivo("Voz activada.")
            else:
                self.charla_continua = False
                if hasattr(self, "b_hablar_live"):
                    self.b_hablar_live.text = "Hablar"
                    self.b_hablar_live.bg_color = C_CIAN
                detener_voz_android()
        except Exception:
            pass

    def alternar_charla_directa(self, btn):
        self.charla_continua = not self.charla_continua
        if self.charla_continua:
            self.voz_activa = True
            if hasattr(self, "b_voz_sw"):
                self.b_voz_sw.text = "Voz: ON"
                self.b_voz_sw.bg_color = C_ESMERALDA
            btn.text = "En Vivo"
            btn.bg_color = C_ROJO
            self.agregar_chat("Liria AI", "Conversación directa activada. Háblame ahora...", guardar=False)
            self._activar_escucha_directa()
        else:
            btn.text = "Hablar"
            btn.bg_color = C_CIAN
            self.agregar_chat("Liria AI", "Conversación directa pausada.", guardar=False)

    def _activar_escucha_directa(self, dt=0):
        try:
            from permisos_android import asegurar_permiso_para
            asegurar_permiso_para("microfono")
        except Exception:
            pass
        try:
            from android_nativo import escuchar_voz_android
            escuchar_voz_android(self._recibir_voz_directa)
        except Exception as e:
            self.agregar_chat("Liria AI", f"Aviso micrófono: {e}", guardar=False)

    def _recibir_voz_directa(self, texto_reconocido):
        txt = (texto_reconocido or "").strip()
        if not txt:
            return
        if txt.lower() in ("detente", "para", "silencio", "cerrar voz", "apagar voz"):
            self.charla_continua = False
            if hasattr(self, "b_hablar_live"):
                self.b_hablar_live.text = "Hablar"
                self.b_hablar_live.bg_color = C_CIAN
            self.agregar_chat("Liria AI", "Conversación por voz detenida.", guardar=False)
            return
        self.accion_rapida(txt)

    def cerrar_sesion_actual(self):
        self.charla_continua = False
        try:
            from android_nativo import detener_voz_android
            detener_voz_android()
        except Exception:
            pass
        self._mostrar_pantalla_acceso()

    def _pegar_portapapeles(self):
        try:
            clip = str(Clipboard.paste() or "").strip()
            if clip:
                actual = self.entrada.text
                self.entrada.text = f"{actual} {clip}".strip() if actual else clip
        except Exception:
            pass
    def iniciar_espacio_principal(self, perfil):
        try:
            self.perfil_activo = perfil
            self.raiz.clear_widgets()

            try:
                from conciencia_viva import obtener_pulso_vital
            except Exception:
                obtener_pulso_vital = lambda p: (None, None)
            self._obtener_pulso_vital = obtener_pulso_vital

            cont = BoxLayout(orientation="vertical", padding=[dp(10), dp(8), dp(10), dp(8)], spacing=dp(8))

            header = TarjetaLiria(orientation="horizontal", bg=C_PANEL, borde=(0.0, 0.85, 0.95, 0.35), radio=14, size_hint_y=None, height=dp(52), padding=[dp(8), dp(5)], spacing=dp(5))
            es_creador = bool(perfil.get("creador"))
            badge_rol = "ARQUITECTO VIP" if es_creador else perfil.get("negocio", "EDICIÓN PRO")
            self.lbl_estado = Label(
                text=f"[b][color=#00f0ff]LIRIA AI 1000x[/color][/b]\n[size=10sp][color=#94a3b8]{perfil.get('nombre', 'Socio')} | {badge_rol}[/color][/size]",
                markup=True, font_size="12sp", halign="left", valign="middle"
            )
            self.lbl_estado.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
            header.add_widget(self.lbl_estado)

            self.b_hablar_live = BotonLiria("Hablar", bg=C_CIAN, size_hint_x=0.22, height=dp(40), font_size="11sp")
            self.b_hablar_live.bind(on_press=self.alternar_charla_directa)
            header.add_widget(self.b_hablar_live)

            self.b_voz_sw = BotonLiria("Voz: ON", bg=C_ESMERALDA, size_hint_x=0.22, height=dp(40), font_size="11sp")
            self.b_voz_sw.bind(on_press=self.alternar_voz)
            header.add_widget(self.b_voz_sw)

            if not es_creador:
                b_pro = BotonLiria("PRO", bg=C_DORADO, size_hint_x=0.15, height=dp(40), font_size="11sp")
                b_pro.bind(on_press=lambda *a: self.abrir_modal_licencia())
                header.add_widget(b_pro)

            b_salir = BotonLiria("Salir", bg=C_ROJO, size_hint_x=0.15, height=dp(40), font_size="11sp")
            b_salir.bind(on_press=lambda *a: self.cerrar_sesion_actual())
            header.add_widget(b_salir)

            cont.add_widget(header)

            pildora_vivo = TarjetaLiria(orientation="horizontal", bg=(0.05, 0.08, 0.14, 0.92), borde=(0.18, 0.26, 0.40, 0.5), radio=10, size_hint_y=None, height=dp(26), padding=[dp(10), dp(2)])
            estado_txt = "● Conciencia Viva & Protocolo Génesis Activos" if es_creador else "● Asistente Autónomo Liria AI Activo"
            self.lbl_barra_vivo = Label(text=f"[color=#10b981]{estado_txt}[/color]", markup=True, font_size="10sp")
            pildora_vivo.add_widget(self.lbl_barra_vivo)
            cont.add_widget(pildora_vivo)

            self.scroll = ScrollView(size_hint=(1, 1), bar_width=dp(3), bar_color=(0.0, 0.85, 0.95, 0.4))
            self.chat_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10), padding=[dp(2), dp(4)])
            self.chat_box.bind(minimum_height=self.chat_box.setter("height"))
            self.scroll.add_widget(self.chat_box)
            cont.add_widget(self.scroll)
            fila_chips = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(32), spacing=dp(5))
            chips = [("Mi Vida", "cuéntame tu vida"), ("Estado", "estado genesis"), ("Respaldo", "respaldo"), ("Limpiar", "limpiar")] if es_creador else [("Estado IA", "estado ia"), ("Ayuda", "ayuda"), ("Respaldo", "respaldo"), ("Limpiar", "limpiar")]
            for ch_txt, ch_cmd in chips:
                b_ch = BotonLiria(ch_txt, bg=(0.11, 0.17, 0.29, 1), radio=9, height=dp(30), font_size="11sp")
                b_ch.bind(on_press=lambda inst, c=ch_cmd: self.accion_rapida(c))
                fila_chips.add_widget(b_ch)
            cont.add_widget(fila_chips)

            fila_in = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(46), spacing=dp(5))
            self.entrada = TextInput(
                hint_text="Conversa o habla con Liria...",
                multiline=False, font_size="14sp",
                padding=[dp(12), dp(12), dp(12), dp(12)],
                background_normal="", background_active="",
                background_color=(0.09, 0.13, 0.22, 1),
                foreground_color=(0.96, 0.98, 1, 1),
                hint_text_color=(0.52, 0.62, 0.78, 1),
                cursor_color=C_CIAN,
            )
            self.entrada.bind(on_text_validate=self.enviar_mensaje)
            try:
                from aura_biometrica import registrar_pulsacion_tecla
                self.entrada.bind(text=lambda inst, val: registrar_pulsacion_tecla() if val else None)
            except Exception:
                pass
            b_peg = BotonLiria("Pegar", bg=C_GRIS, size_hint_x=0.17, height=dp(46), font_size="11sp")
            b_peg.bind(on_press=lambda *a: self._pegar_portapapeles())
            b_voz = BotonLiria("Mic", bg=C_CIAN, size_hint_x=0.17, height=dp(46), font_size="11sp")
            b_voz.bind(on_press=lambda *a: self._activar_escucha_directa())
            b_env = BotonLiria("Enviar", bg=C_ESMERALDA, size_hint_x=0.23, height=dp(46), font_size="11sp")
            b_env.bind(on_press=self.enviar_mensaje)
            fila_in.add_widget(self.entrada)
            fila_in.add_widget(b_peg)
            fila_in.add_widget(b_voz)
            fila_in.add_widget(b_env)
            cont.add_widget(fila_in)

            self.raiz.add_widget(cont)

            for item_prev in self._mensajes_guardados:
                if isinstance(item_prev, dict) and item_prev.get("emisor") and item_prev.get("texto"):
                    self.agregar_chat(item_prev["emisor"], item_prev["texto"], guardar=False)

            try:
                from protocolo_genesis import saludo_genesis
                saludo_ini = saludo_genesis(perfil)
            except Exception:
                saludo_ini = f"Hola {perfil.get('nombre', 'Socio')}. Red neuronal y compañeros listos."

            self.agregar_chat("Liria AI", saludo_ini, guardar=False)
            self._hablar_vivo(saludo_ini)

            self._ev_pulso = Clock.schedule_interval(self._pulso_background, 60)

        except Exception:
            self.raiz.clear_widgets()
            self.raiz.add_widget(self._crear_pantalla_error("Error en espacio principal", traceback.format_exc()))
    def _pulso_background(self, dt):
        try:
            msg, animo = self._obtener_pulso_vital(self.perfil_activo)
            if animo and hasattr(self, "lbl_barra_vivo"):
                self.lbl_barra_vivo.text = f"[color=#10b981]● Liria AI ({animo.capitalize()})[/color]"
            if msg:
                self.agregar_chat("Liria AI", msg, guardar=False)
                self._hablar_vivo(msg)
        except Exception:
            pass

    def _bajar_scroll(self, dt=0):
        try:
            self.chat_box.do_layout()
            self.scroll.scroll_y = 0
        except Exception:
            pass

    def _mostrar_pensando(self):
        self._quitar_pensando()
        fila = BoxLayout(orientation="horizontal", size_hint_y=None)
        fila.bind(minimum_height=fila.setter("height"))
        burbuja = BurbujaChat(bg=(0.07, 0.11, 0.19, 0.85), borde=(0.0, 0.85, 0.95, 0.4), size_hint_x=0.75)
        lbl = Label(
            text="[i][color=#94a3b8]● Sintiendo y procesando...[/color][/i]",
            markup=True, size_hint_y=None, height=dp(24),
            halign="left", valign="middle", font_size="12sp",
        )
        lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (w - dp(4), None)))
        burbuja.add_widget(lbl)
        fila.add_widget(burbuja)
        fila.add_widget(Widget(size_hint_x=0.25))
        self._burbuja_pensando = fila
        self.chat_box.add_widget(fila)
        Clock.schedule_once(self._bajar_scroll, 0.05)

    def _quitar_pensando(self):
        if self._burbuja_pensando is not None:
            try:
                self.chat_box.remove_widget(self._burbuja_pensando)
            except Exception:
                pass
            self._burbuja_pensando = None

    def agregar_chat(self, emisor, texto, guardar=True):
        if texto == "__LIMPIAR__":
            self.chat_box.clear_widgets()
            self.historial = ""
            self._mensajes_guardados = []
            self._guardar_historial_persistente()
            return

        if guardar:
            self._mensajes_guardados.append({"emisor": emisor, "texto": str(texto)})
            self._mensajes_guardados = self._mensajes_guardados[-12:]
            self._guardar_historial_persistente()

        texto_mostrar = str(texto)
        es_usuario = emisor == "Tú"
        bg_burbuja = (0.08, 0.21, 0.28, 0.96) if es_usuario else (0.07, 0.11, 0.19, 0.98)
        borde_burbuja = C_ESMERALDA if es_usuario else C_CIAN
        color_nombre = "#34d399" if es_usuario else "#38bdf8"

        fila = BoxLayout(orientation="horizontal", size_hint_y=None)
        fila.bind(minimum_height=fila.setter("height"))

        burbuja = BurbujaChat(bg=bg_burbuja, borde=borde_burbuja, size_hint_x=0.88)
        lbl = Label(
            text=f"[b][color={color_nombre}]{emisor}[/color][/b]\n{texto_mostrar}",
            markup=True, size_hint_y=None, halign="left", valign="top",
            font_size="13sp", color=(0.95, 0.98, 1, 1),
        )
        lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (w - dp(4), None)))
        lbl.bind(texture_size=lambda inst, ts: setattr(inst, "height", ts[1] + dp(4)))
        burbuja.add_widget(lbl)

        if not es_usuario and len(texto_mostrar) > 12:
            fila_cop = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(28), spacing=dp(6))
            fila_cop.add_widget(Widget())
            b_oir = BotonLiria("Oír", bg=(0.12, 0.35, 0.52, 1), size_hint_x=None, width=dp(52), height=dp(26), font_size="10sp")
            b_oir.bind(on_press=lambda inst, t=texto_mostrar: self._hablar_vivo(t))
            b_cop = BotonLiria("Copiar", bg=(0.14, 0.21, 0.34, 1), size_hint_x=None, width=dp(66), height=dp(26), font_size="10sp")
            b_cop.bind(on_press=lambda inst, t=texto_mostrar: (Clipboard.copy(t), setattr(inst, "text", "Copiado")))
            fila_cop.add_widget(b_oir)
            fila_cop.add_widget(b_cop)
            burbuja.add_widget(fila_cop)

        if es_usuario:
            fila.add_widget(Widget(size_hint_x=0.12))
            fila.add_widget(burbuja)
        else:
            fila.add_widget(burbuja)
            fila.add_widget(Widget(size_hint_x=0.12))

        self.chat_box.add_widget(fila)
        Clock.schedule_once(self._bajar_scroll, 0.18)
    def accion_rapida(self, cmd):
        self.entrada.text = cmd
        self.enviar_mensaje()

    def enviar_mensaje(self, *args):
        if self._procesando_msg:
            return
        txt = self.entrada.text.strip()
        if not txt:
            return
        self.entrada.text = ""

        if txt.lower() in ("limpiar", "limpiar chat", "borrar chat"):
            self.agregar_chat("Liria AI", "__LIMPIAR__", guardar=False)
            return

        self.agregar_chat("Tú", txt)

        if txt.lower() in ("respaldo", "crear respaldo", "guardar respaldo", "guardar memoria"):
            self._procesando_msg = True
            self._mostrar_pensando()

            def _hacer_respaldo():
                try:
                    from respaldo_usuario import crear_respaldo_liria
                    _, msg_resp = crear_respaldo_liria()
                except Exception as e:
                    msg_resp = f"Error al crear respaldo: {e}"
                Clock.schedule_once(lambda dt: self._mostrar_respuesta(msg_resp), 0)

            threading.Thread(target=_hacer_respaldo, daemon=True).start()
            return

        from licencias import verificar_licencia, usos_gratis_restantes, registrar_uso_gratis
        activa, _ = verificar_licencia()
        if not activa and not self.perfil_activo.get("creador"):
            rest = usos_gratis_restantes()
            if rest <= 0:
                self.agregar_chat("Liria PRO", "Has alcanzado el límite de prueba gratuita. Toca 'PRO' arriba para activar tu acceso.")
                self.abrir_modal_licencia()
                return
            registrar_uso_gratis()

        self._procesando_msg = True
        self._mostrar_pensando()

        def _procesar():
            resp = None
            for fn_call in (
                lambda: __import__("permisos_android").procesar_permisos_android(txt),
                lambda: __import__("memoria_autonoma").procesar_memoria_autonoma(txt),
            ):
                if resp:
                    break
                try:
                    resp = fn_call()
                except Exception:
                    pass

            if not resp:
                try:
                    from asistente_ia import responder_comando
                    resp = responder_comando(txt, self.historial, self.perfil_activo)
                except Exception as e:
                    registrar_error_silencioso("responder_comando", e)
                    resp = f"Error en núcleo IA: {e}"

            self.historial = (self.historial + f"\nU:{txt}\nL:{resp}")[-1400:]
            self._guardar_historial_persistente()
            Clock.schedule_once(lambda dt: self._mostrar_respuesta(resp), 0)

        threading.Thread(target=_procesar, daemon=True).start()

    def _mostrar_respuesta(self, resp):
        self._procesando_msg = False
        self._quitar_pensando()
        self.agregar_chat("Liria AI", resp)
        self._hablar_vivo(resp)

        if self.charla_continua:
            palabras = len(str(resp).split())
            espera = min(11.0, max(2.8, palabras * 0.36))
            Clock.schedule_once(self._activar_escucha_directa, espera)

    def abrir_modal_licencia(self):
        from licencias import activar_con_clave, detalle_licencia_actual, obtener_id_dispositivo
        from datos_pago import PAGO_DATA, obtener_texto_pago_completo, obtener_texto_copiar_pago
        from urls_config import url_whatsapp_directo
        id_dev = obtener_id_dispositivo()
        box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        box.add_widget(
            Label(
                text=f"[b]Estado:[/b] {detalle_licencia_actual()}  |  [b]ID:[/b] {id_dev}\n\n{obtener_texto_pago_completo()}",
                markup=True,
                font_size="12sp",
                halign="center",
            )
        )
        inp_k = TextInput(hint_text="Pega aquí tu clave LIRIA-VIP-...", multiline=False, size_hint_y=None, height=dp(44))
        box.add_widget(inp_k)
        fila = GridLayout(cols=2, size_hint_y=None, height=dp(86), spacing=dp(6))
        b_act = BotonLiria("Activar Clave", bg=C_ESMERALDA, height=dp(40), font_size="11sp")
        b_cop = BotonLiria("Copiar Pago", bg=C_CIAN, height=dp(40), font_size="11sp")
        b_id = BotonLiria(f"Copiar ID: {id_dev}", bg=C_GRIS, height=dp(40), font_size="11sp")
        b_wa = BotonLiria("Enviar Capture WA", bg=C_VIOLETA, height=dp(40), font_size="11sp")
        fila.add_widget(b_act)
        fila.add_widget(b_cop)
        fila.add_widget(b_id)
        fila.add_widget(b_wa)
        box.add_widget(fila)
        pop = Popup(title="Activación Liria AI 1000x PRO", content=box, size_hint=(0.95, 0.88))

        def _activar_modal(*a):
            _, msg_lic = activar_con_clave(inp_k.text)
            self.agregar_chat("Licencia", msg_lic)
            pop.dismiss()

        b_act.bind(on_press=_activar_modal)
        b_cop.bind(on_press=lambda inst: (Clipboard.copy(obtener_texto_copiar_pago()), setattr(inst, "text", "¡Pago Copiado!")))
        b_id.bind(on_press=lambda inst: (Clipboard.copy(str(id_dev)), setattr(inst, "text", "¡ID Copiado!")))
        b_wa.bind(on_press=lambda *a: webbrowser.open(url_whatsapp_directo(PAGO_DATA["wa_num"], urllib.parse.quote(f"Hola, envío comprobante para activar Liria AI 1000x PRO (ID: {id_dev})"))))
        pop.open()

if __name__ == "__main__":
    LiriaApp().run()
