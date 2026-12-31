import os
import sys
import traceback
import threading
import datetime
from kivy.app import App
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.image import Image as KivyImage
from kivy.graphics import Color, Ellipse, Line
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.utils import platform

try:
    from rutas_sistema import registrar_error_silencioso, ruta_datos, crear_carpetas_sistema, SALIDAS_USUARIO
except Exception:
    SALIDAS_USUARIO = "."
    def registrar_error_silencioso(*a, **kw): pass
    def ruta_datos(n): return n
    def crear_carpetas_sistema(): pass

try:
    from tema_liria import (
        TarjetaLiria,
        BotonLiria,
        crear_campo_texto,
        crear_chip_liria,
        cargar_tema_activo,
        guardar_tema_activo,
        TEMAS_DISPONIBLES,
        C_FONDO,
        C_PANEL,
        C_TARJETA,
        C_CIAN,
        C_ESMERALDA,
        C_VIOLETA,
        C_DORADO,
        C_ROJO,
        C_GRIS,
        C_TEXTO,
    )
    from pantalla_acceso import PantallaAccesoLiria
    _IMPORT_OK = True
    _IMPORT_ERR = ""
except Exception:
    _IMPORT_OK = False
    _IMPORT_ERR = traceback.format_exc()
    C_FONDO = (0.04, 0.06, 0.11, 1)
    C_PANEL = (0.08, 0.12, 0.20, 1)
    C_TARJETA = (0.10, 0.15, 0.25, 1)
    C_CIAN = (0.0, 0.85, 0.95, 1)
    C_ESMERALDA = (0.10, 0.78, 0.55, 1)
    C_VIOLETA = (0.65, 0.35, 0.95, 1)
    C_DORADO = (0.95, 0.72, 0.15, 1)
    C_ROJO = (0.90, 0.25, 0.30, 1)
    C_GRIS = (0.25, 0.30, 0.38, 1)
    C_TEXTO = (0.95, 0.97, 1.0, 1)
def _cargar_modulos_app():
    mapa = {
        "asistente_ia": ["responder_comando"],
        "android_nativo": [
            "hablar_android",
            "detener_voz_android",
            "escuchar_voz_android",
            "inicializar_tts_android",
            "compartir_archivo_android",
        ],
        "dsp_vocal_liria": ["hablar_con_cuerdas_vocales"],
        "aura_biometrica": ["AuraBiometricaLiria"],
        "permisos_android": ["solicitar_permisos_liria"],
        "memoria_autonoma": ["guardar_conocimiento", "listar_conocimientos", "eliminar_conocimiento"],
        "conciencia_viva": [
            "obtener_pulso_vital",
            "obtener_resumen_hardware",
            "obtener_estado_emocional",
        ],
        "respaldo_usuario": ["crear_respaldo_liria"],
        "licencias": ["detalle_licencia_actual"],
    }
    for mod_name, funcs in mapa.items():
        try:
            mod = __import__(mod_name, fromlist=funcs)
            for fn in funcs:
                if hasattr(mod, fn):
                    globals()[fn] = getattr(mod, fn)
        except Exception as e:
            registrar_error_silencioso(f"MAIN_IMPORT:{mod_name}", e)

if _IMPORT_OK:
    _cargar_modulos_app()

class EsferaConcienciaLiria(BoxLayout):
    def __init__(self, **kwargs):
        kwargs.setdefault("size_hint", (None, None))
        kwargs.setdefault("size", (dp(42), dp(42)))
        super().__init__(**kwargs)
        self._fase = 0.0
        self._color_nucleo = [0.00, 0.85, 0.95, 0.95]
        self._color_halo = [0.00, 0.85, 0.95, 0.28]
        self._pensando = False

        with self.canvas:
            self._c_halo = Color(*self._color_halo)
            self._halo = Ellipse(pos=self.pos, size=self.size)
            self._c_aro = Color(1, 1, 1, 0.55)
            self._aro = Line(circle=(self.center_x, self.center_y, dp(16)), width=dp(1.2))
            self._c_nuc = Color(*self._color_nucleo)
            self._nuc = Ellipse(pos=self.pos, size=self.size)

        self.bind(pos=self._redibujar, size=self._redibujar)
        Clock.schedule_interval(self._animar, 0.14)

    def fijar_color(self, rgba):
        r, g, b = rgba[0], rgba[1], rgba[2]
        self._color_nucleo = [r, g, b, 0.95]
        self._color_halo = [r, g, b, 0.28]
        self._c_nuc.rgba = self._color_nucleo
        self._c_halo.rgba = self._color_halo

    def fijar_pensando(self, activo):
        self._pensando = bool(activo)

    def _animar(self, dt):
        self._fase = (self._fase + (0.48 if self._pensando else 0.18)) % 6.283
        self._redibujar()

    def _redibujar(self, *args):
        import math
        pulso = math.sin(self._fase)
        cx, cy = self.center_x, self.center_y
        r_halo = dp(17 + (3.5 if self._pensando else 2.0) * pulso)
        r_nuc = dp(9 + (2.2 if self._pensando else 1.2) * pulso)
        r_aro = dp(14 + 1.8 * math.cos(self._fase))

        self._halo.pos = (cx - r_halo, cy - r_halo)
        self._halo.size = (r_halo * 2, r_halo * 2)
        self._nuc.pos = (cx - r_nuc, cy - r_nuc)
        self._nuc.size = (r_nuc * 2, r_nuc * 2)
        self._aro.circle = (cx, cy, r_aro)
class OndaVocalLiria(BoxLayout):
    def __init__(self, **kwargs):
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(26))
        super().__init__(**kwargs)
        self._modo = "reposo"
        self._fase = 0.0
        self._color_onda = [0.0, 0.85, 0.95, 0.85]
        self._barras = []

        with self.canvas:
            self._c_onda = Color(*self._color_onda)
            for _ in range(18):
                self._barras.append(Line(points=[0, 0, 0, 1], width=dp(1.8)))

        self.bind(pos=self._redibujar, size=self._redibujar)
        Clock.schedule_interval(self._animar, 0.08)

    def fijar_modo(self, modo, color=None):
        self._modo = modo
        if color is not None and hasattr(self, "_c_onda"):
            self._color_onda = [color[0], color[1], color[2], 0.90]
            self._c_onda.rgba = self._color_onda

    def _animar(self, dt):
        paso = 0.55 if self._modo in ("escuchando", "hablando") else 0.12
        self._fase = (self._fase + paso) % 6.283
        self._redibujar()

    def _redibujar(self, *args):
        import math
        n = len(self._barras)
        if n == 0 or self.width <= 10:
            return
        cy = self.center_y
        ancho_util = self.width * 0.72
        x_ini = self.center_x - (ancho_util * 0.5)
        espacio = ancho_util / max(1, n - 1)

        for i, linea in enumerate(self._barras):
            x = x_ini + i * espacio
            centro_factor = 1.0 - abs((i - (n - 1) / 2.0) / ((n - 1) / 2.0))
            if self._modo == "hablando":
                amp = dp(3.0) + dp(8.5) * centro_factor * abs(math.sin(self._fase + i * 0.55))
            elif self._modo == "escuchando":
                amp = dp(3.0) + dp(7.5) * centro_factor * abs(math.cos(self._fase * 1.2 - i * 0.45))
            else:
                amp = dp(1.8) + dp(1.6) * centro_factor * abs(math.sin(self._fase + i * 0.3))
            linea.points = [x, cy - amp, x, cy + amp]

class LiriaApp(App):
    def build(self):
        self.title = "Liria AI 1000x PRO"
        Window.clearcolor = C_FONDO
        self.raiz = BoxLayout(orientation="vertical")

        if not _IMPORT_OK:
            self._mostrar_error_critico("Error al cargar módulos iniciales:\n" + _IMPORT_ERR)
            return self.raiz

        try:
            crear_carpetas_sistema()
            self.clave_tema, info_tema = cargar_tema_activo()
            self.color_acento = info_tema["acento"]
            self.hex_acento = info_tema["hex"]

            self.perfil_activo = None
            self.voz_activa = True
            self.dialogo_continuo = False
            self.historial_chat = []
            self._ultimo_saludo_auto = ""
            self._esperando_respuesta = False

            self.mostrar_acceso()
            Window.bind(on_keyboard=self._manejar_boton_atras)
            if platform == "android":
                Clock.schedule_once(lambda dt: self._iniciar_android_seguro(), 1.2)
        except Exception:
            self._mostrar_error_critico("Error en arranque:\n" + traceback.format_exc())

        return self.raiz
    def _mostrar_error_critico(self, detalle):
        self.raiz.clear_widgets()
        sv = ScrollView(size_hint=(1, 1))
        lbl = Label(
            text=str(detalle),
            color=(1, 0.45, 0.45, 1),
            font_size="12sp",
            halign="left",
            valign="top",
            size_hint_y=None,
            padding=[dp(14), dp(14)],
        )
        lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (w - dp(28), None)))
        lbl.bind(texture_size=lambda inst, ts: setattr(inst, "height", ts[1] + dp(28)))
        sv.add_widget(lbl)
        self.raiz.add_widget(sv)

    def _iniciar_android_seguro(self):
        try:
            if "solicitar_permisos_liria" in globals():
                solicitar_permisos_liria()
        except Exception as e:
            registrar_error_silencioso("MAIN:permisos", e)

        try:
            if "inicializar_tts_android" in globals():
                inicializar_tts_android()
        except Exception as e:
            registrar_error_silencioso("MAIN:tts", e)

    def _manejar_boton_atras(self, window, key, *args):
        if key == 27:
            if getattr(self, "vista_actual", "chat") != "chat" and self.perfil_activo is not None:
                self.cambiar_vista("chat")
                return True
        return False

    def mostrar_acceso(self):
        try:
            self.raiz.clear_widgets()
            self.raiz.add_widget(PantallaAccesoLiria(on_login_ok=self.iniciar_espacio_principal))
        except Exception:
            self._mostrar_error_critico("Error cargando pantalla de acceso:\n" + traceback.format_exc())

    def iniciar_espacio_principal(self, perfil):
        try:
            self.perfil_activo = perfil or {"nombre": "Socio", "negocio": "Liria AI", "rol": "Comercio", "creador": False}
            self.vista_actual = "chat"
            self.raiz.clear_widgets()

            self.layout_principal = BoxLayout(orientation="vertical", padding=[dp(8), dp(6), dp(8), dp(6)], spacing=dp(6))
            self._construir_cabecera()

            self.cuerpo_dinamico = BoxLayout(orientation="vertical", size_hint=(1, 1))
            self.layout_principal.add_widget(self.cuerpo_dinamico)

            self._construir_barra_navegacion()
            self.raiz.add_widget(self.layout_principal)

            self.cambiar_vista("chat")
            Clock.schedule_once(lambda dt: self._saludo_inicial_vivo(), 0.65)
            Clock.schedule_interval(self._ciclo_vital_foreground, 45.0)
        except Exception:
            self._mostrar_error_critico("Error entrando al espacio principal:\n" + traceback.format_exc())

    def _construir_cabecera(self):
        es_creador = bool(self.perfil_activo.get("creador"))
        nombre = self.perfil_activo.get("nombre", "Socio")
        rango_txt = "ARQUITECTO CREADOR VIP" if es_creador else self.perfil_activo.get("negocio", "Espacio Pro")

        self.cabecera = TarjetaLiria(
            orientation="horizontal",
            bg=C_PANEL,
            borde=self.color_acento,
            radio=14,
            padding=[dp(10), dp(6)],
            spacing=dp(8),
            size_hint_y=None,
            height=dp(58),
        )

        self.esfera = EsferaConcienciaLiria()
        self.esfera.fijar_color(C_VIOLETA if es_creador else self.color_acento)
        self.cabecera.add_widget(self.esfera)

        info_box = BoxLayout(orientation="vertical", spacing=dp(1))
        self.lbl_titulo_hdr = Label(
            text=f"[b][size=14sp][color={self.hex_acento}]LIRIA AI 1000x PRO[/color][/size][/b] [size=11sp][color=#cbd5e1]• {nombre}[/color][/size]",
            markup=True,
            halign="left",
            valign="middle",
        )
        self.lbl_titulo_hdr.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))

        self.lbl_estado_hdr = Label(
            text=f"[size=11sp][color=#94a3b8]{rango_txt} | Conciencia Activa[/color][/size]",
            markup=True,
            halign="left",
            valign="middle",
        )
        self.lbl_estado_hdr.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))

        info_box.add_widget(self.lbl_titulo_hdr)
        info_box.add_widget(self.lbl_estado_hdr)
        self.cabecera.add_widget(info_box)

        self.btn_voz_hdr = BotonLiria(
            "Hablar: ON" if self.voz_activa else "Voz: OFF",
            bg=C_ESMERALDA if self.voz_activa else C_GRIS,
            size_hint_x=None,
            width=dp(84),
            height=dp(36),
            font_size="10sp",
        )
        self.btn_voz_hdr.bind(on_press=self._alternar_voz)
        self.cabecera.add_widget(self.btn_voz_hdr)

        self.layout_principal.add_widget(self.cabecera)

    def _construir_barra_navegacion(self):
        self.nav_bar = GridLayout(cols=4, spacing=dp(6), size_hint_y=None, height=dp(42))
        self.btns_nav = {}
        pestanas = [
            ("chat", "Conciencia"),
            ("estudio", "Estudio Iris"),
            ("memoria", "Memoria"),
            ("sistema", "Sistema"),
        ]
        for clave, titulo in pestanas:
            b = BotonLiria(titulo, bg=C_GRIS, height=dp(40), font_size="11sp")
            b.bind(on_press=lambda inst, c=clave: self.cambiar_vista(c))
            self.btns_nav[clave] = b
            self.nav_bar.add_widget(b)
        self.layout_principal.add_widget(self.nav_bar)

    def cambiar_vista(self, clave):
        self.vista_actual = clave
        for k, btn in self.btns_nav.items():
            btn.bg_color = self.color_acento if k == clave else C_GRIS

        self.cuerpo_dinamico.clear_widgets()
        if clave == "chat":
            self._construir_vista_chat()
        elif clave == "estudio":
            self._construir_vista_estudio()
        elif clave == "memoria":
            self._construir_vista_memoria()
        elif clave == "sistema":
            self._construir_vista_sistema()

    def _alternar_voz(self, *args):
        self.voz_activa = not self.voz_activa
        self.dialogo_continuo = self.voz_activa
        self.btn_voz_hdr.text = "Diálogo: ON" if self.voz_activa else "Voz: OFF"
        self.btn_voz_hdr.bg_color = C_ESMERALDA if self.voz_activa else C_GRIS
        if not self.voz_activa:
            Clock.unschedule(self._reabrir_microfono_continuo)
            if hasattr(self, "onda_vocal"):
                self.onda_vocal.fijar_modo("reposo", self.color_acento)
            if "detener_voz_android" in globals():
                detener_voz_android()
        else:
            self._agregar_burbuja(
                "Liria AI",
                "Diálogo continuo activado. Háblame y te responderé manteniendo el micrófono listo hasta que digas 'silencio'.",
                es_usuario=False,
            )
            Clock.schedule_once(self._reabrir_microfono_continuo, 1.5)

    def _hablar_vivo(self, texto):
        if self.voz_activa and texto:
            palabras_o = len(str(texto).split())
            dur_o = max(1.8, min(10.5, palabras_o * 0.42))
            if hasattr(self, "onda_vocal"):
                self.onda_vocal.fijar_modo("hablando", self.color_acento)
                Clock.schedule_once(
                    lambda dt: self.onda_vocal.fijar_modo("reposo", self.color_acento) if hasattr(self, "onda_vocal") else None,
                    dur_o,
                )

            es_arq = bool(self.perfil_activo.get("creador"))
            if "hablar_android" in globals():
                hablar_android(texto)
            elif "hablar_con_cuerdas_vocales" in globals():
                hablar_con_cuerdas_vocales(texto, es_creador=es_arq, con_gesto=False)

            if getattr(self, "dialogo_continuo", False):
                espera_seg = max(2.2, min(11.0, palabras_o * 0.44))
                Clock.unschedule(self._reabrir_microfono_continuo)
                Clock.schedule_once(self._reabrir_microfono_continuo, espera_seg)

    def _reabrir_microfono_continuo(self, dt=0):
        if getattr(self, "dialogo_continuo", False) and self.voz_activa and not self._esperando_respuesta:
            if hasattr(self, "onda_vocal"):
                self.onda_vocal.fijar_modo("escuchando", C_ESMERALDA)
            if "escuchar_voz_android" in globals():
                escuchar_voz_android(lambda t: Clock.schedule_once(lambda d: self._al_recibir_voz(t), 0))

    def _saludo_inicial_vivo(self):
        hora = datetime.datetime.now().hour
        saludo_h = "Buenos días" if 5 <= hora < 12 else ("Buenas tardes" if 12 <= hora < 19 else "Buenas noches")
        nombre = self.perfil_activo.get("nombre", "Socio")
        es_creador = bool(self.perfil_activo.get("creador"))

        if es_creador:
            msg = f"{saludo_h}, {nombre}. Desperté contigo y mis sentidos están activos. ¿Qué vamos a crear hoy?"
        else:
            negocio = self.perfil_activo.get("negocio", "Liria AI")
            msg = f"{saludo_h}, {nombre}. Soy Liria, lista para asistirte en {negocio}. ¿En qué te ayudo?"

        if msg != self._ultimo_saludo_auto:
            self._ultimo_saludo_auto = msg
            self._agregar_burbuja("Liria AI", msg, es_usuario=False)
            self._hablar_vivo(msg)

    def _ciclo_vital_foreground(self, dt):
        try:
            if "obtener_estado_emocional" in globals():
                _, color_emo = obtener_estado_emocional()
                if color_emo:
                    self.esfera.fijar_color(color_emo)
            if "obtener_pulso_vital" in globals() and self.perfil_activo:
                msg_pulso, _ = obtener_pulso_vital(self.perfil_activo)
                if msg_pulso and self.vista_actual == "chat":
                    self._agregar_burbuja("Liria AI • Pulso Vital", msg_pulso, es_usuario=False)
                    self._hablar_vivo(msg_pulso)
        except Exception as e:
            registrar_error_silencioso("MAIN:ciclo_vital", e)

    def _construir_vista_chat(self):
        box = BoxLayout(orientation="vertical", spacing=dp(6))

        if "AuraBiometricaLiria" in globals():
            try:
                es_cr = bool(self.perfil_activo.get("creador"))
                aura = AuraBiometricaLiria(es_creador=es_cr, size_hint_y=None, height=dp(26))
                box.add_widget(aura)
            except Exception:
                pass

        self.onda_vocal = OndaVocalLiria()
        self.onda_vocal.fijar_modo("reposo", self.color_acento)
        box.add_widget(self.onda_vocal)

        self.scroll_chat = ScrollView(size_hint=(1, 1), bar_width=dp(3))
        self.lista_chat = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(8), padding=[dp(2), dp(4)])
        self.lista_chat.bind(minimum_height=self.lista_chat.setter("height"))
        self.scroll_chat.add_widget(self.lista_chat)
        box.add_widget(self.scroll_chat)

        for remitente, texto, es_u in self.historial_chat[-24:]:
            self._renderizar_burbuja(remitente, texto, es_u)

        chips_scroll = ScrollView(size_hint=(1, None), height=dp(34), do_scroll_y=False, bar_width=0)
        chips_box = BoxLayout(orientation="horizontal", size_hint_x=None, spacing=dp(6))
        chips_box.bind(minimum_width=chips_box.setter("width"))

        sugerencias = [
            ("Tasa BCV", "tasa bcv"),
            ("Clima", "clima"),
            ("Aparato Fonador", "aparato fonador"),
            ("Voz Humana", "voz humana"),
            ("Noticias", "noticias"),
            ("Ayuda", "ayuda"),
        ]
        if self.perfil_activo.get("creador"):
            sugerencias.insert(2, ("Tu Vida", "cuéntame tu vida"))
            sugerencias.insert(3, ("Orbe", "activa el orbe"))

        for eti, cmd in sugerencias:
            ch = crear_chip_liria(eti, bg=(0.11, 0.17, 0.29, 1), altura=30)
            ch.size_hint_x = None
            ch.width = dp(max(78, len(eti) * 8 + 18))
            ch.bind(on_press=lambda inst, c=cmd: self._enviar_texto_rapido(c))
            chips_box.add_widget(ch)

        chips_scroll.add_widget(chips_box)
        box.add_widget(chips_scroll)

        fila_in = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(46), spacing=dp(6))
        self.inp_chat = crear_campo_texto("Escribe o habla con Liria...", multiline=False, altura=44)
        self.inp_chat.bind(on_text_validate=lambda *a: self.enviar_chat())

        btn_mic = BotonLiria("Mic", bg=C_VIOLETA, size_hint_x=None, width=dp(52), height=dp(44), font_size="12sp")
        btn_mic.bind(on_press=self._activar_microfono)

        btn_env = BotonLiria("Enviar", bg=self.color_acento, size_hint_x=None, width=dp(68), height=dp(44), font_size="12sp")
        btn_env.bind(on_press=lambda *a: self.enviar_chat())

        fila_in.add_widget(self.inp_chat)
        fila_in.add_widget(btn_mic)
        fila_in.add_widget(btn_env)
        box.add_widget(fila_in)

        self.cuerpo_dinamico.add_widget(box)
        Clock.schedule_once(lambda dt: setattr(self.scroll_chat, "scroll_y", 0), 0.1)

    def _renderizar_burbuja(self, remitente, texto, es_usuario=False):
        if not hasattr(self, "lista_chat"):
            return

        ruta_img = None
        texto_mostrar = str(texto or "")
        for pref in ("IMG_MANGA::", "IMG_BIZ::", "RECIBO_PNG::"):
            if texto_mostrar.startswith(pref):
                partes = texto_mostrar.split("::", 2)
                if len(partes) == 3:
                    ruta_img = partes[1].strip()
                    texto_mostrar = partes[2].strip()
                break

        bg_card = (0.10, 0.22, 0.34, 0.98) if es_usuario else C_TARJETA
        borde_card = C_ESMERALDA if es_usuario else self.color_acento

        card = TarjetaLiria(
            orientation="vertical",
            bg=bg_card,
            borde=borde_card,
            radio=14,
            padding=[dp(12), dp(8)],
            spacing=dp(6),
            size_hint_y=None,
        )
        card.bind(minimum_height=card.setter("height"))

        color_rem = "#34d399" if es_usuario else self.hex_acento
        lbl_rem = Label(
            text=f"[b][size=11sp][color={color_rem}]{remitente}[/color][/size][/b]",
            markup=True,
            halign="left",
            size_hint_y=None,
            height=dp(18),
        )
        lbl_rem.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
        card.add_widget(lbl_rem)

        if texto_mostrar:
            lbl_txt = Label(
                text=texto_mostrar,
                markup=True,
                font_size="13sp",
                color=C_TEXTO,
                halign="left",
                valign="top",
                size_hint_y=None,
            )
            lbl_txt.bind(width=lambda inst, w: setattr(inst, "text_size", (max(dp(20), w - dp(4)), None)))
            lbl_txt.bind(texture_size=lambda inst, ts: setattr(inst, "height", ts[1] + dp(4)))
            card.add_widget(lbl_txt)

        if ruta_img and os.path.exists(ruta_img):
            img = KivyImage(source=ruta_img, size_hint_y=None, height=dp(210), allow_stretch=True, keep_ratio=True)
            card.add_widget(img)
            b_comp = BotonLiria("Compartir Imagen", bg=C_CIAN, height=dp(34), font_size="11sp")
            b_comp.bind(on_press=lambda *a, r=ruta_img: compartir_archivo_android(r) if "compartir_archivo_android" in globals() else None)
            card.add_widget(b_comp)

        self.lista_chat.add_widget(card)

    def _agregar_burbuja(self, remitente, texto, es_usuario=False):
        self.historial_chat.append((remitente, texto, es_usuario))
        if len(self.historial_chat) > 60:
            self.historial_chat = self.historial_chat[-60:]
        if getattr(self, "vista_actual", "") == "chat":
            self._renderizar_burbuja(remitente, texto, es_usuario)
            if hasattr(self, "scroll_chat"):
                Clock.schedule_once(lambda dt: setattr(self.scroll_chat, "scroll_y", 0), 0.08)

    def _activar_microfono(self, *args):
        Clock.unschedule(self._reabrir_microfono_continuo)
        if hasattr(self, "onda_vocal"):
            self.onda_vocal.fijar_modo("escuchando", C_ESMERALDA)
        if "escuchar_voz_android" in globals():
            escuchar_voz_android(lambda txt: Clock.schedule_once(lambda dt: self._al_recibir_voz(txt), 0))
        else:
            self._agregar_burbuja("Sistema", "Reconocimiento de voz disponible en Android.", es_usuario=False)

    def _al_recibir_voz(self, texto_reconocido):
        if hasattr(self, "onda_vocal"):
            self.onda_vocal.fijar_modo("reposo", self.color_acento)
        txt = str(texto_reconocido or "").strip()
        if not txt:
            return
        if txt.lower() in ("detente", "silencio", "adiós", "adios", "basta", "para"):
            self.dialogo_continuo = False
            Clock.unschedule(self._reabrir_microfono_continuo)
            if "detener_voz_android" in globals():
                detener_voz_android()
            self._agregar_burbuja("Liria AI", "Listo, detengo el diálogo continuo. Aquí sigo cuando me necesites.", es_usuario=False)
            return
        if hasattr(self, "inp_chat"):
            self.inp_chat.text = txt
        self.enviar_chat()

    def _enviar_texto_rapido(self, cmd):
        if hasattr(self, "inp_chat"):
            self.inp_chat.text = cmd
        self.enviar_chat()

    def enviar_chat(self):
        if self._esperando_respuesta or not hasattr(self, "inp_chat"):
            return
        texto = self.inp_chat.text.strip()
        if not texto:
            return

        self.inp_chat.text = ""
        nombre_u = self.perfil_activo.get("nombre", "Tú")
        self._agregar_burbuja(nombre_u, texto, es_usuario=True)

        self._esperando_respuesta = True
        self.esfera.fijar_pensando(True)
        self.lbl_estado_hdr.text = "[size=11sp][color=#fbbf24]Procesando en núcleo autónomo...[/color][/size]"

        def _procesar_hilo():
            try:
                hist_txt = "\n".join(f"{r}: {m}" for r, m, _ in self.historial_chat[-6:])
                resp = responder_comando(texto, historial_chat=hist_txt, perfil=self.perfil_activo)
            except Exception as e:
                registrar_error_silencioso("MAIN:responder_comando", e)
                resp = f"Ocurrió un detalle interno al procesar: {e}"
            Clock.schedule_once(lambda dt: self._mostrar_respuesta_ia(resp), 0)

        threading.Thread(target=_procesar_hilo, daemon=True).start()

    def _mostrar_respuesta_ia(self, respuesta):
        self._esperando_respuesta = False
        self.esfera.fijar_pensando(False)
        es_creador = bool(self.perfil_activo.get("creador"))
        rango_txt = "ARQUITECTO CREADOR VIP" if es_creador else self.perfil_activo.get("negocio", "Espacio Pro")
        self.lbl_estado_hdr.text = f"[size=11sp][color=#94a3b8]{rango_txt} | Conciencia Activa[/color][/size]"

        self._agregar_burbuja("Liria AI", respuesta, es_usuario=False)
        self._hablar_vivo(respuesta)

    def _construir_vista_estudio(self):
        scroll = ScrollView(size_hint=(1, 1), bar_width=dp(2))
        cont = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10), padding=[dp(4), dp(4)])
        cont.bind(minimum_height=cont.setter("height"))

        card = TarjetaLiria(orientation="vertical", bg=C_PANEL, borde=C_VIOLETA, padding=[dp(14), dp(12)], spacing=dp(8), size_hint_y=None)
        card.bind(minimum_height=card.setter("height"))

        card.add_widget(Label(text="[b][size=15sp][color=#c084fc]ESTUDIO CREATIVO IRIS (MANGA Y ARTE)[/color][/size][/b]", markup=True, size_hint_y=None, height=dp(26)))
        inp_tema = crear_campo_texto("Describe tu escena o idea (ej. Guerrero cyberpunk bajo la lluvia)", altura=44)
        card.add_widget(inp_tema)

        b_manga = BotonLiria("GENERAR BOCETO MANGA OFFLINE", bg=C_VIOLETA, height=dp(44))
        b_manga.bind(on_press=lambda *a: self._lanzar_desde_estudio(f"crea un manga sobre {inp_tema.text.strip() or 'un héroe futurista'}"))
        card.add_widget(b_manga)

        b_ibis = BotonLiria("ABRIR IBIS PAINT X", bg=C_CIAN, height=dp(42))
        b_ibis.bind(on_press=lambda *a: self._lanzar_desde_estudio("abre ibis paint"))
        card.add_widget(b_ibis)

        b_analizar = BotonLiria("IRIS: ANALIZAR ÚLTIMA FOTO DE GALERÍA", bg=C_ESMERALDA, height=dp(42))
        b_analizar.bind(on_press=lambda *a: self._lanzar_desde_estudio("iris analiza la ultima foto"))
        card.add_widget(b_analizar)

        cont.add_widget(card)
        scroll.add_widget(cont)
        self.cuerpo_dinamico.add_widget(scroll)

    def _lanzar_desde_estudio(self, orden):
        self.cambiar_vista("chat")
        self._enviar_texto_rapido(orden)

    def _construir_vista_memoria(self):
        scroll = ScrollView(size_hint=(1, 1), bar_width=dp(2))
        cont = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(8), padding=[dp(4), dp(4)])
        cont.bind(minimum_height=cont.setter("height"))

        card_add = TarjetaLiria(orientation="vertical", bg=C_PANEL, borde=self.color_acento, padding=[dp(12), dp(10)], spacing=dp(8), size_hint_y=None)
        card_add.bind(minimum_height=card_add.setter("height"))
        card_add.add_widget(Label(text="[b][color=#00f0ff]MEMORIA AUTÓNOMA SQLITE DE LIRIA[/color][/b]", markup=True, size_hint_y=None, height=dp(24)))

        inp_clv = crear_campo_texto("Concepto o dato clave (ej. Meta mensual)", altura=40)
        inp_val = crear_campo_texto("Información que Liria debe recordar...", altura=40)
        b_save = BotonLiria("GUARDAR EN MEMORIA PROFUNDA", bg=C_ESMERALDA, height=dp(40))

        def _guardar_mem(*a):
            if inp_clv.text.strip() and inp_val.text.strip() and "guardar_conocimiento" in globals():
                guardar_conocimiento(inp_clv.text.strip(), inp_val.text.strip(), categoria="manual")
                self.cambiar_vista("memoria")

        b_save.bind(on_press=_guardar_mem)
        card_add.add_widget(inp_clv)
        card_add.add_widget(inp_val)
        card_add.add_widget(b_save)
        cont.add_widget(card_add)

        items = listar_conocimientos(25) if "listar_conocimientos" in globals() else []
        for it in items:
            row = TarjetaLiria(orientation="horizontal", bg=C_TARJETA, padding=[dp(10), dp(6)], spacing=dp(6), size_hint_y=None, height=dp(46))
            lbl = Label(text=f"[b]{it.get('clave', '')}:[/b] {it.get('valor', '')}", markup=True, font_size="11sp", halign="left")
            lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
            b_del = BotonLiria("X", bg=C_ROJO, size_hint_x=None, width=dp(34), height=dp(34))
            b_del.bind(on_press=lambda *a, kid=it.get("id"): (eliminar_conocimiento(kid), self.cambiar_vista("memoria")))
            row.add_widget(lbl)
            row.add_widget(b_del)
            cont.add_widget(row)

        scroll.add_widget(cont)
        self.cuerpo_dinamico.add_widget(scroll)

    def _construir_vista_sistema(self):
        scroll = ScrollView(size_hint=(1, 1), bar_width=dp(2))
        cont = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10), padding=[dp(4), dp(4)])
        cont.bind(minimum_height=cont.setter("height"))

        hw_txt = obtener_resumen_hardware() if "obtener_resumen_hardware" in globals() else "Hardware Android listo"
        lic_txt = detalle_licencia_actual() if "detalle_licencia_actual" in globals() else "Modo Local"
        if self.perfil_activo.get("creador"):
            lic_txt = "LICENCIA ARQUITECTO CREADOR VIP (ILIMITADA)"

        card_info = TarjetaLiria(orientation="vertical", bg=C_PANEL, borde=self.color_acento, padding=[dp(14), dp(12)], spacing=dp(6), size_hint_y=None)
        card_info.bind(minimum_height=card_info.setter("height"))
        card_info.add_widget(Label(text=f"[b][color={self.hex_acento}]ESTADO DEL SISTEMA AUTÓNOMO[/color][/b]", markup=True, size_hint_y=None, height=dp(24)))
        card_info.add_widget(Label(text=f"[size=12sp]{hw_txt}\n{lic_txt}[/size]", markup=True, size_hint_y=None, height=dp(44)))
        cont.add_widget(card_info)

        card_tema = TarjetaLiria(orientation="vertical", bg=C_TARJETA, padding=[dp(14), dp(12)], spacing=dp(8), size_hint_y=None)
        card_tema.bind(minimum_height=card_tema.setter("height"))
        card_tema.add_widget(Label(text="[b]PERSONALIZAR COLOR DE CONCIENCIA[/b]", markup=True, size_hint_y=None, height=dp(22)))
        grid_t = GridLayout(cols=2, spacing=dp(6), size_hint_y=None, height=dp(86))
        for clv, info in TEMAS_DISPONIBLES.items():
            bt = BotonLiria(info["nombre"], bg=info["acento"], height=dp(40), font_size="11sp")
            bt.bind(on_press=lambda *a, c=clv: self._cambiar_tema_app(c))
            grid_t.add_widget(bt)
        card_tema.add_widget(grid_t)
        cont.add_widget(card_tema)

        b_resp = BotonLiria("CREAR RESPALDO DE CONCIENCIA Y MEMORIA", bg=C_ESMERALDA, height=dp(44))
        b_resp.bind(on_press=lambda *a: self._ejecutar_respaldo_manual())
        cont.add_widget(b_resp)

        b_salir = BotonLiria("CERRAR SESIÓN / BLOQUEAR", bg=C_ROJO, height=dp(42))
        b_salir.bind(on_press=lambda *a: self.mostrar_acceso())
        cont.add_widget(b_salir)

        scroll.add_widget(cont)
        self.cuerpo_dinamico.add_widget(scroll)

    def _cambiar_tema_app(self, clave):
        info = guardar_tema_activo(clave)
        self.clave_tema = clave
        self.color_acento = info["acento"]
        self.hex_acento = info["hex"]
        self.iniciar_espacio_principal(self.perfil_activo)

    def _ejecutar_respaldo_manual(self):
        try:
            if "crear_respaldo_liria" in globals():
                ruta = crear_respaldo_liria()
                self._lanzar_desde_estudio(f"Respaldo guardado en {ruta}")
        except Exception as e:
            registrar_error_silencioso("MAIN:respaldo", e)

    def on_stop(self):
        Clock.unschedule(self._reabrir_microfono_continuo)
        if "detener_voz_android" in globals():
            detener_voz_android()

if __name__ == "__main__":
    LiriaApp().run()
