# -*- coding: utf-8 -*-
import os
import sys
import time
import inspect
import threading
import traceback

os.environ.setdefault("KIVY_AUDIO", "sdl2")

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.screenmanager import ScreenManager, Screen, FadeTransition

try:
    from rutas_sistema import registrar_error_silencioso, asegurar_directorios_base
    asegurar_directorios_base()
except Exception:
    def registrar_error_silencioso(origen, detalle):
        print(f"[{origen}] {detalle}")

try:
    import tema_liria as tema
    COLOR_FONDO = getattr(tema, "COLOR_FONDO", (0.04, 0.05, 0.09, 1))
    COLOR_TARJETA = getattr(tema, "COLOR_TARJETA", (0.09, 0.11, 0.18, 1))
    COLOR_ACENTO = getattr(tema, "COLOR_ACENTO", (0.0, 0.85, 0.95, 1))
    COLOR_ACENTO_2 = getattr(tema, "COLOR_ACENTO_2", (0.58, 0.25, 0.95, 1))
    COLOR_TEXTO = getattr(tema, "COLOR_TEXTO", (0.95, 0.97, 1.0, 1))
    COLOR_TEXTO_SEC = getattr(tema, "COLOR_TEXTO_SEC", (0.65, 0.72, 0.82, 1))
except Exception:
    COLOR_FONDO = (0.04, 0.05, 0.09, 1)
    COLOR_TARJETA = (0.09, 0.11, 0.18, 1)
    COLOR_ACENTO = (0.0, 0.85, 0.95, 1)
    COLOR_ACENTO_2 = (0.58, 0.25, 0.95, 1)
    COLOR_TEXTO = (0.95, 0.97, 1.0, 1)
    COLOR_TEXTO_SEC = (0.65, 0.72, 0.82, 1)

Window.clearcolor = COLOR_FONDO
Window.softinput_mode = "below_target"
def _invocar_asistente(modulo, texto):
    nombres_prioritarios = (
        "responder_usuario",
        "procesar_mensaje",
        "procesar_comando",
        "procesar_entrada",
        "generar_respuesta",
        "responder",
        "procesar",
        "consultar_liria",
        "hablar_con_liria",
        "chat",
        "consultar",
        "ejecutar",
    )
    for nombre in nombres_prioritarios:
        fn = getattr(modulo, nombre, None)
        if callable(fn):
            return fn(texto)

    for nombre, fn in inspect.getmembers(modulo, inspect.isfunction):
        if nombre.startswith("_") or fn.__module__ != modulo.__name__:
            continue
        try:
            sig = inspect.signature(fn)
            params = [
                p for p in sig.parameters.values()
                if p.default is inspect.Parameter.empty
                and p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
            ]
            if len(params) == 1:
                return fn(texto)
        except Exception:
            continue

    disponibles = [n for n, f in inspect.getmembers(modulo, inspect.isfunction) if not n.startswith("_")]
    return f"Funciones en asistente_ia: {', '.join(disponibles) if disponibles else 'ninguna'}"
class BotonEstilizado(Button):
    def __init__(self, bg_color=COLOR_ACENTO, radius=14, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.bg_color = bg_color
        self.radius = dp(radius)
        with self.canvas.before:
            self._color_inst = Color(*self.bg_color)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self.radius])
        self.bind(pos=self._actualizar_graficos, size=self._actualizar_graficos)

    def _actualizar_graficos(self, *args):
        self._rect.pos = self.pos
        self._rect.size = self.size

    def cambiar_color(self, nuevo_color):
        self.bg_color = nuevo_color
        self._color_inst.rgba = nuevo_color

class BurbujaChat(BoxLayout):
    def __init__(self, texto, es_usuario=False, **kwargs):
        super().__init__(orientation="horizontal", size_hint_y=None, padding=[dp(8), dp(4)], **kwargs)
        self.es_usuario = es_usuario

        if es_usuario:
            self.add_widget(BoxLayout(size_hint_x=0.18))

        contenedor = BoxLayout(
            orientation="vertical",
            size_hint_x=0.82,
            size_hint_y=None,
            padding=[dp(12), dp(10)],
            spacing=dp(4)
        )

        color_fondo = (0.14, 0.24, 0.42, 1) if es_usuario else (0.08, 0.11, 0.19, 1)
        color_borde = COLOR_ACENTO if not es_usuario else (0.35, 0.65, 1.0, 0.8)

        with contenedor.canvas.before:
            Color(*color_fondo)
            rect = RoundedRectangle(pos=contenedor.pos, size=contenedor.size, radius=[dp(16)])
            Color(*color_borde)
            borde = Line(
                rounded_rectangle=(contenedor.x, contenedor.y, contenedor.width, contenedor.height, dp(16)),
                width=1.1
            )

        def _sync_rect(inst, val):
            rect.pos = inst.pos
            rect.size = inst.size
            borde.rounded_rectangle = (inst.x, inst.y, inst.width, inst.height, dp(16))

        contenedor.bind(pos=_sync_rect, size=_sync_rect)
        encabezado = Label(
            text="Tú" if es_usuario else "Liria AI 1000x",
            font_size=dp(11),
            bold=True,
            color=COLOR_ACENTO if not es_usuario else (0.6, 0.85, 1.0, 1),
            size_hint_y=None,
            height=dp(16),
            halign="right" if es_usuario else "left",
            valign="middle"
        )
        encabezado.bind(size=encabezado.setter("text_size"))

        cuerpo = Label(
            text=str(texto),
            font_size=dp(14),
            color=COLOR_TEXTO,
            size_hint_y=None,
            halign="left",
            valign="top",
            markup=False
        )

        def _ajustar_altura(inst, val):
            inst.text_size = (inst.width, None)
            inst.texture_update()
            inst.height = max(dp(22), inst.texture_size[1] + dp(4))
            contenedor.height = encabezado.height + inst.height + dp(24)
            self.height = contenedor.height + dp(8)

        cuerpo.bind(width=_ajustar_altura, text=_ajustar_altura)

        contenedor.add_widget(encabezado)
        contenedor.add_widget(cuerpo)
        self.add_widget(contenedor)

        if not es_usuario:
            self.add_widget(BoxLayout(size_hint_x=0.18))
class PantallaPrincipal(Screen):
    def __init__(self, app_ref, **kwargs):
        super().__init__(**kwargs)
        self.app_ref = app_ref
        self.procesando = False
        self.burbuja_pensando = None

        raiz = BoxLayout(orientation="vertical", spacing=0)

        barra_top = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(56),
            padding=[dp(14), dp(8)],
            spacing=dp(8)
        )
        with barra_top.canvas.before:
            Color(*COLOR_TARJETA)
            self._top_rect = RoundedRectangle(pos=barra_top.pos, size=barra_top.size, radius=[0])
        barra_top.bind(
            pos=lambda i, v: setattr(self._top_rect, "pos", v),
            size=lambda i, v: setattr(self._top_rect, "size", v)
        )

        lbl_titulo = Label(
            text="LIRIA AI 1000x PRO",
            font_size=dp(17),
            bold=True,
            color=COLOR_ACENTO,
            halign="left",
            valign="middle"
        )
        lbl_titulo.bind(size=lbl_titulo.setter("text_size"))

        self.btn_voz = BotonEstilizado(
            text="Voz: ON",
            font_size=dp(12),
            bold=True,
            color=(0.02, 0.05, 0.08, 1),
            bg_color=COLOR_ACENTO,
            size_hint_x=None,
            width=dp(86),
            radius=12
        )
        self.btn_voz.bind(on_release=self.alternar_voz)

        btn_probar_voz = BotonEstilizado(
            text="Test Audio",
            font_size=dp(12),
            bold=True,
            color=COLOR_TEXTO,
            bg_color=COLOR_ACENTO_2,
            size_hint_x=None,
            width=dp(88),
            radius=12
        )
        btn_probar_voz.bind(on_release=self.probar_audio_inmediato)

        barra_top.add_widget(lbl_titulo)
        barra_top.add_widget(btn_probar_voz)
        barra_top.add_widget(self.btn_voz)
        raiz.add_widget(barra_top)
        self.sm_interno = ScreenManager(transition=FadeTransition(duration=0.15))
        self.sm_interno.add_widget(self._crear_vista_chat())
        self.sm_interno.add_widget(self._crear_vista_negocio())
        self.sm_interno.add_widget(self._crear_vista_estudio())
        self.sm_interno.add_widget(self._crear_vista_nucleo())
        raiz.add_widget(self.sm_interno)

        barra_nav = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(52),
            padding=[dp(6), dp(6)],
            spacing=dp(6)
        )
        with barra_nav.canvas.before:
            Color(0.06, 0.08, 0.14, 1)
            self._nav_rect = RoundedRectangle(pos=barra_nav.pos, size=barra_nav.size, radius=[0])
        barra_nav.bind(
            pos=lambda i, v: setattr(self._nav_rect, "pos", v),
            size=lambda i, v: setattr(self._nav_rect, "size", v)
        )

        self.botones_nav = {}
        tabs = [
            ("liria", "Liria"),
            ("negocio", "Negocio"),
            ("estudio", "Estudio"),
            ("nucleo", "Núcleo")
        ]
        for clave, etiqueta in tabs:
            btn = BotonEstilizado(
                text=etiqueta,
                font_size=dp(13),
                bold=True,
                color=(0.02, 0.05, 0.08, 1) if clave == "liria" else COLOR_TEXTO,
                bg_color=COLOR_ACENTO if clave == "liria" else COLOR_TARJETA,
                radius=10
            )
            btn.bind(on_release=lambda inst, c=clave: self.cambiar_pestana(c))
            self.botones_nav[clave] = btn
            barra_nav.add_widget(btn)

        raiz.add_widget(barra_nav)
        self.add_widget(raiz)

    def _crear_vista_chat(self):
        scr = Screen(name="liria")
        layout = BoxLayout(orientation="vertical", padding=[dp(8), dp(6)], spacing=dp(6))

        self.scroll_chat = ScrollView(do_scroll_x=False, bar_width=dp(4))
        self.lista_mensajes = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(8),
            padding=[dp(4), dp(8)]
        )
        self.lista_mensajes.bind(minimum_height=self.lista_mensajes.setter("height"))
        self.scroll_chat.add_widget(self.lista_mensajes)
        layout.add_widget(self.scroll_chat)

        caja_input = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(48),
            spacing=dp(8)
        )
        self.entrada_texto = TextInput(
            hint_text="Escribe o habla con Liria...",
            multiline=False,
            font_size=dp(14),
            foreground_color=COLOR_TEXTO,
            background_color=(0.10, 0.13, 0.22, 1),
            cursor_color=COLOR_ACENTO,
            padding=[dp(12), dp(12)]
        )
        self.entrada_texto.bind(on_text_validate=self.enviar_mensaje)

        btn_enviar = BotonEstilizado(
            text="Enviar",
            font_size=dp(14),
            bold=True,
            color=(0.02, 0.05, 0.08, 1),
            bg_color=COLOR_ACENTO,
            size_hint_x=None,
            width=dp(82),
            radius=12
        )
        btn_enviar.bind(on_release=self.enviar_mensaje)

        caja_input.add_widget(self.entrada_texto)
        caja_input.add_widget(btn_enviar)
        layout.add_widget(caja_input)
        scr.add_widget(layout)
        return scr
    def _crear_vista_negocio(self):
        scr = Screen(name="negocio")
        layout = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))

        lbl = Label(
            text="Módulo Comercial y Tasa BCV",
            font_size=dp(16),
            bold=True,
            color=COLOR_ACENTO,
            size_hint_y=None,
            height=dp(30)
        )
        layout.add_widget(lbl)

        self.lbl_info_negocio = Label(
            text="Consulta precios, tasa BCV o registra ventas directamente desde el chat de Liria.",
            font_size=dp(13),
            color=COLOR_TEXTO_SEC,
            halign="center",
            valign="top"
        )
        self.lbl_info_negocio.bind(size=self.lbl_info_negocio.setter("text_size"))
        layout.add_widget(self.lbl_info_negocio)

        btn_bcv = BotonEstilizado(
            text="Consultar Tasa BCV Ahora",
            size_hint_y=None,
            height=dp(46),
            color=(0.02, 0.05, 0.08, 1),
            bg_color=COLOR_ACENTO
        )
        btn_bcv.bind(on_release=lambda x: self._accion_rapida("tasa bcv hoy"))
        layout.add_widget(btn_bcv)
        layout.add_widget(BoxLayout())
        scr.add_widget(layout)
        return scr

    def _crear_vista_estudio(self):
        scr = Screen(name="estudio")
        layout = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))

        lbl = Label(
            text="Estudio Creativo Iris (Manga / Anime)",
            font_size=dp(16),
            bold=True,
            color=COLOR_ACENTO_2,
            size_hint_y=None,
            height=dp(30)
        )
        layout.add_widget(lbl)

        desc = Label(
            text="Generador de guiones, escenas anime y diseño visual asistido por Iris.",
            font_size=dp(13),
            color=COLOR_TEXTO_SEC,
            halign="center",
            valign="top"
        )
        desc.bind(size=desc.setter("text_size"))
        layout.add_widget(desc)

        btn_escena = BotonEstilizado(
            text="Crear Escena Anime",
            size_hint_y=None,
            height=dp(46),
            color=COLOR_TEXTO,
            bg_color=COLOR_ACENTO_2
        )
        btn_escena.bind(on_release=lambda x: self._accion_rapida("crea una escena manga anime epica"))
        layout.add_widget(btn_escena)
        layout.add_widget(BoxLayout())
        scr.add_widget(layout)
        return scr

    def _crear_vista_nucleo(self):
        scr = Screen(name="nucleo")
        layout = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))

        lbl = Label(
            text="Núcleo Neuronal & Diagnóstico",
            font_size=dp(16),
            bold=True,
            color=COLOR_ACENTO,
            size_hint_y=None,
            height=dp(30)
        )
        layout.add_widget(lbl)

        self.lbl_estado_nucleo = Label(
            text="Estado de Audio: Listo\nMotor Neuronal: Activo",
            font_size=dp(13),
            color=COLOR_TEXTO,
            halign="left",
            valign="top"
        )
        self.lbl_estado_nucleo.bind(size=self.lbl_estado_nucleo.setter("text_size"))
        layout.add_widget(self.lbl_estado_nucleo)

        btn_entrenar = BotonEstilizado(
            text="Entrenar Red Neuronal",
            size_hint_y=None,
            height=dp(44),
            color=(0.02, 0.05, 0.08, 1),
            bg_color=COLOR_ACENTO
        )
        btn_entrenar.bind(on_release=lambda x: self._accion_rapida("entrenar asistente"))
        layout.add_widget(btn_entrenar)

        btn_logs = BotonEstilizado(
            text="Ver Log de Errores",
            size_hint_y=None,
            height=dp(44),
            color=COLOR_TEXTO,
            bg_color=(0.22, 0.14, 0.28, 1)
        )
        btn_logs.bind(on_release=lambda x: self._accion_rapida("ver log errores"))
        layout.add_widget(btn_logs)

        layout.add_widget(BoxLayout())
        scr.add_widget(layout)
        return scr
    def _accion_rapida(self, comando):
        self.cambiar_pestana("liria")
        self.entrada_texto.text = comando
        self.enviar_mensaje()

    def cambiar_pestana(self, nombre):
        self.sm_interno.current = nombre
        for clave, btn in self.botones_nav.items():
            if clave == nombre:
                btn.cambiar_color(COLOR_ACENTO)
                btn.color = (0.02, 0.05, 0.08, 1)
            else:
                btn.cambiar_color(COLOR_TARJETA)
                btn.color = COLOR_TEXTO

    def alternar_voz(self, *args):
        self.app_ref.voz_activa = not self.app_ref.voz_activa
        if self.app_ref.voz_activa:
            self.btn_voz.text = "Voz: ON"
            self.btn_voz.cambiar_color(COLOR_ACENTO)
            self.btn_voz.color = (0.02, 0.05, 0.08, 1)
            self.app_ref.emitir_voz_liria("Voz activada.")
        else:
            self.btn_voz.text = "Voz: OFF"
            self.btn_voz.cambiar_color((0.35, 0.15, 0.20, 1))
            self.btn_voz.color = COLOR_TEXTO
            try:
                import android_nativo
                android_nativo.detener_voz()
            except Exception:
                pass

    def probar_audio_inmediato(self, *args):
        mensaje_prueba = "Hola, soy Liria. Mi sistema de voz ya está funcionando correctamente."
        self.agregar_burbuja(mensaje_prueba, es_usuario=False)
        self.app_ref.emitir_voz_liria(mensaje_prueba)

    def agregar_burbuja(self, texto, es_usuario=False):
        burbuja = BurbujaChat(texto=texto, es_usuario=es_usuario)
        self.lista_mensajes.add_widget(burbuja)
        Clock.schedule_once(lambda dt: setattr(self.scroll_chat, "scroll_y", 0), 0.05)
        return burbuja

    def enviar_mensaje(self, *args):
        texto = self.entrada_texto.text.strip()
        if not texto or self.procesando:
            return
        self.entrada_texto.text = ""
        self.agregar_burbuja(texto, es_usuario=True)

        self.procesando = True
        self.burbuja_pensando = self.agregar_burbuja("Procesando...", es_usuario=False)
        threading.Thread(target=self._procesar_en_hilo, args=(texto,), daemon=True).start()

    def _procesar_en_hilo(self, texto):
        respuesta = ""
        try:
            import asistente_ia
            respuesta = _invocar_asistente(asistente_ia, texto)
        except Exception as e:
            detalle = traceback.format_exc()
            registrar_error_silencioso("MAIN_CHAT", detalle)
            respuesta = f"Ocurrió un detalle interno al procesar: {e}"

        Clock.schedule_once(lambda dt: self._mostrar_respuesta_ui(respuesta), 0)

    def _mostrar_respuesta_ui(self, respuesta):
        if self.burbuja_pensando is not None:
            try:
                self.lista_mensajes.remove_widget(self.burbuja_pensando)
            except Exception:
                pass
            self.burbuja_pensando = None

        self.procesando = False
        texto_final = str(respuesta or "Listo.")
        self.agregar_burbuja(texto_final, es_usuario=False)
        self.app_ref.emitir_voz_liria(texto_final)

class LiriaApp(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.voz_activa = True
        self.pantalla_principal = None

    def build(self):
        self.title = "Liria AI 1000x PRO"
        sm = ScreenManager(transition=FadeTransition(duration=0.2))
        self.pantalla_principal = PantallaPrincipal(app_ref=self, name="principal")
        sm.add_widget(self.pantalla_principal)
        return sm

    def on_start(self):
        try:
            import android_nativo
            android_nativo.inicializar_tts()
            android_nativo.motor_voz.asegurar_volumen_multimedia()
        except Exception as e:
            registrar_error_silencioso("ON_START_TTS", str(e))

        saludo = "Sistema Liria AI 1000x PRO en línea. ¿En qué te ayudo hoy?"
        Clock.schedule_once(lambda dt: self._bienvenida_inicial(saludo), 0.8)

    def _bienvenida_inicial(self, saludo):
        if self.pantalla_principal:
            self.pantalla_principal.agregar_burbuja(saludo, es_usuario=False)
            self.emitir_voz_liria(saludo)

    def emitir_voz_liria(self, texto):
        if not self.voz_activa or not texto:
            return
        try:
            import android_nativo
            android_nativo.hablar(texto, interrumpir=True)
        except Exception as e:
            registrar_error_silencioso("VOZ_NATIVA", str(e))

if __name__ == "__main__":
    LiriaApp().run()
