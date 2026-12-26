import os, threading, urllib.parse, webbrowser
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.core.clipboard import Clipboard
from kivy.utils import platform
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.image import Image as KivyImage
from kivy.graphics import Color, RoundedRectangle

from ui_botones import BotonPro
from pantalla_acceso import PantallaAccesoLiria
from fabrica_apps_creador import abrir_panel_creador_supremo
from datos_pago import (
    PAGO_DATA,
    obtener_texto_pago_completo,
    obtener_texto_copiar_pago,
    obtener_tasa_bcv_segura,
)
from licencias import (
    verificar_licencia,
    detalle_licencia_actual,
    usos_gratis_restantes,
    registrar_uso_gratis,
    activar_con_clave,
    obtener_id_dispositivo,
)
from asistente_ia import responder_comando
from negocio_ui_rapida import obtener_barra_resumen_vivo, abrir_centro_tactil_negocio
from android_nativo import hablar_android, escuchar_voz_android, compartir_archivo_android

Window.clearcolor = (0.04, 0.06, 0.11, 1)


class BurbujaChat(BoxLayout):
    def __init__(self, texto, es_usuario=False, ruta_img=None, **kwargs):
        super().__init__(orientation="vertical", size_hint_y=None, padding=(12, 8), spacing=6, **kwargs)
        bg = (0.11, 0.35, 0.68, 1) if es_usuario else (0.10, 0.14, 0.24, 1)
        borde = (0.25, 0.60, 0.98, 0.8) if es_usuario else (0.0, 0.85, 0.95, 0.55)

        with self.canvas.before:
            Color(*bg)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[16])
            Color(*borde)
            self.borde_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[16])
        self.bind(pos=self._sync, size=self._sync)

        prefijo = "[b][color=#93c5fd]Tú:[/color][/b]\n" if es_usuario else "[b][color=#00f0ff]Liria AI PRO:[/color][/b]\n"
        lbl = Label(
            text=prefijo + str(texto),
            markup=True,
            size_hint_y=None,
            halign="left",
            valign="top",
            color=(0.96, 0.98, 1, 1),
            font_size="15sp",
        )
        lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (max(50, w - 10), None)))
        lbl.bind(texture_size=lambda inst, ts: setattr(inst, "height", ts[1] + 6))
        self.add_widget(lbl)

        altura_extra = 0
        if ruta_img and os.path.exists(ruta_img):
            img_w = KivyImage(source=ruta_img, size_hint_y=None, height=260, allow_stretch=True, keep_ratio=True)
            self.add_widget(img_w)
            btn_comp = BotonPro(
                text="Compartir / Guardar Imagen",
                bg_color=(0.06, 0.68, 0.48, 1),
                size_hint_y=None,
                height=42,
                font_size="13sp",
            )
            btn_comp.bind(on_press=lambda *a: compartir_archivo_android(ruta_img))
            self.add_widget(btn_comp)
            altura_extra = 312

        def _recalc_h(*a):
            self.height = lbl.height + 20 + altura_extra

        lbl.bind(height=_recalc_h)
        Clock.schedule_once(_recalc_h, 0.05)

    def _sync(self, *a):
        self.rect.pos = self.pos
        self.rect.size = self.size
        self.borde_rect.pos = self.pos
        self.borde_rect.size = self.size
class LiriaAIProApp(App):
    def _pedir_permisos_android(self):
        if platform == "android":
            try:
                from android.permissions import request_permissions, Permission
                perms = [
                    Permission.INTERNET,
                    Permission.CAMERA,
                    Permission.RECORD_AUDIO,
                    Permission.READ_EXTERNAL_STORAGE,
                    Permission.WRITE_EXTERNAL_STORAGE,
                ]
                for extra in ("READ_MEDIA_IMAGES", "POST_NOTIFICATIONS"):
                    if hasattr(Permission, extra):
                        perms.append(getattr(Permission, extra))
                request_permissions(perms)
            except Exception:
                pass

    def build(self):
        self.title = "Liria AI 1000x PRO"
        self.voz_activa = True
        self.perfil_activo = {"nombre": "Socio", "negocio": "Liria AI", "creador": False}
        self._pedir_permisos_android()
        self.contenedor_app = BoxLayout(orientation="vertical")
        self.contenedor_app.add_widget(PantallaAccesoLiria(on_login_ok=self.iniciar_espacio_principal))
        return self.contenedor_app

    def iniciar_espacio_principal(self, perfil):
        self.perfil_activo = perfil or {"nombre": "Socio", "negocio": "Liria AI", "creador": False}
        self.contenedor_app.clear_widgets()

        raiz = BoxLayout(orientation="vertical", padding=10, spacing=8)

        # 1. Cabecera Superior
        top = BoxLayout(orientation="horizontal", size_hint_y=None, height=50, spacing=6)
        nombre_hdr = self.perfil_activo.get("nombre", "LIRIA AI 1000x").split()[0]
        self.lbl_titulo = Label(
            text=f"[b][color=#00f0ff]LIRIA AI[/color][/b] • {nombre_hdr}",
            markup=True,
            halign="left",
            valign="middle",
            font_size="15sp",
        )
        self.lbl_titulo.bind(size=lambda inst, s: setattr(inst, "text_size", s))
        top.add_widget(self.lbl_titulo)

        self.btn_voz = BotonPro(text="Voz: ON", bg_color=(0.15, 0.45, 0.75, 1), size_hint_x=0.22, font_size="11sp")
        self.btn_voz.bind(on_press=self._alternar_voz)
        top.add_widget(self.btn_voz)

        self.btn_pro = BotonPro(text="PRO / Pago", bg_color=(0.85, 0.58, 0.08, 1), size_hint_x=0.26, font_size="11sp")
        self.btn_pro.bind(on_press=lambda *a: self.abrir_modal_licencia())
        top.add_widget(self.btn_pro)

        if self.perfil_activo.get("creador"):
            btn_creador = BotonPro(text="Creador", bg_color=(0.55, 0.18, 0.85, 1), size_hint_x=0.24, font_size="11sp")
            btn_creador.bind(on_press=lambda *a: abrir_panel_creador_supremo(self))
            top.add_widget(btn_creador)

        raiz.add_widget(top)

        # 2. Barra Viva Comercial + Tasa BCV
        barra_box = BoxLayout(orientation="horizontal", size_hint_y=None, height=40, spacing=6)
        self.lbl_barra_viva = Label(
            text=obtener_barra_resumen_vivo(),
            markup=True,
            font_size="12sp",
            halign="left",
            valign="middle",
        )
        self.lbl_barra_viva.bind(size=lambda inst, s: setattr(inst, "text_size", s))
        barra_box.add_widget(self.lbl_barra_viva)

        btn_neg = BotonPro(text="Caja / Negocio", bg_color=(0.06, 0.65, 0.45, 1), size_hint_x=0.34, font_size="12sp")
        btn_neg.bind(
            on_press=lambda *a: abrir_centro_tactil_negocio(
                self.ejecutar_texto_directo, self._actualizar_barra_viva
            )
        )
        barra_box.add_widget(btn_neg)
        raiz.add_widget(barra_box)
        # 3. Área de Chat Desplazable
        self.scroll = ScrollView(do_scroll_x=False)
        self.chat_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=10, padding=(2, 6))
        self.chat_box.bind(minimum_height=self.chat_box.setter("height"))
        self.scroll.add_widget(self.chat_box)
        raiz.add_widget(self.scroll)

        # 4. Botones de Acceso Rápido
        rapidos = BoxLayout(orientation="horizontal", size_hint_y=None, height=38, spacing=6)
        acciones_rapidas = [
            ("Dashboard", (0.14, 0.36, 0.62, 1), "dashboard"),
            ("Tasa BCV", (0.12, 0.50, 0.68, 1), "tasa bcv"),
            b_wa.bind(on_press=lambda *a: webbrowser.open("https://" + f"wa.me/{PAGO_DATA['wa_num']}?text={urllib.parse.quote('Hola, envío comprobante para activar Liria AI 1000x PRO')}"))
            ("Antivirus", (0.78, 0.22, 0.30, 1), "limpiar virus"),
        ]
        for etq, col, cmd in acciones_rapidas:
            b = BotonPro(text=etq, bg_color=col, font_size="11sp")
            b.bind(on_press=lambda inst, c=cmd: self.ejecutar_texto_directo(c))
            rapidos.add_widget(b)
        raiz.add_widget(rapidos)

        # 5. Barra Inferior de Entrada + Micrófono + Enviar
        inf = BoxLayout(orientation="horizontal", size_hint_y=None, height=50, spacing=6)
        self.entrada = TextInput(
            hint_text="Escribe un comando o pregunta a Liria...",
            multiline=False,
            background_color=(0.12, 0.16, 0.26, 1),
            foreground_color=(1, 1, 1, 1),
            cursor_color=(0, 0.94, 1, 1),
            padding=(12, 12),
            font_size="15sp",
        )
        self.entrada.bind(on_text_validate=lambda *a: self.enviar_mensaje())
        inf.add_widget(self.entrada)

        btn_mic = BotonPro(text="Voz", bg_color=(0.20, 0.45, 0.85, 1), size_hint_x=0.18, font_size="13sp")
        btn_mic.bind(on_press=lambda *a: escuchar_voz_android(self._al_recibir_voz))
        inf.add_widget(btn_mic)

        btn_env = BotonPro(text="Enviar", bg_color=(0.06, 0.72, 0.50, 1), size_hint_x=0.22, font_size="13sp")
        btn_env.bind(on_press=lambda *a: self.enviar_mensaje())
        inf.add_widget(btn_env)
        raiz.add_widget(inf)

        self.contenedor_app.add_widget(raiz)

        # Mensaje inicial y actualización en segundo plano
        self._refrescar_estado_pro()
        es_pro, id_dev = verificar_licencia()
        if self.perfil_activo.get("creador"):
            estado_txt = "Modo Creador Supremo VIP (Acceso Total Ilimitado)"
        elif es_pro:
            estado_txt = f"Licencia Activa ({detalle_licencia_actual()})"
        else:
            estado_txt = f"Modo Prueba ({usos_gratis_restantes()} consultas gratis restantes)"

        self.agregar_chat(
            f"¡Hola {self.perfil_activo.get('nombre', 'Socio')}!\n"
            f"• ID de tu Equipo: {id_dev}\n"
            f"• Estado: {estado_txt}\n\n"
            f"Escribe 'ayuda' para ver todo lo que puedo hacer por ti y tu negocio.",
            es_usuario=False,
        )
        threading.Thread(target=self._precargar_bcv, daemon=True).start()

    def _precargar_bcv(self):
        obtener_tasa_bcv_segura()
        Clock.schedule_once(lambda *a: self._actualizar_barra_viva(), 0)

    def _actualizar_barra_viva(self, *a):
        self.lbl_barra_viva.text = obtener_barra_resumen_vivo()

    def _refrescar_estado_pro(self):
        es_pro, _ = verificar_licencia()
        if es_pro or self.perfil_activo.get("creador"):
            self.btn_pro.text = "PRO ACTIVO"
            self.btn_pro.bg_normal = (0.06, 0.68, 0.45, 1)
        else:
            self.btn_pro.text = f"PRO ({usos_gratis_restantes()})"
            self.btn_pro.bg_normal = (0.85, 0.58, 0.08, 1)
        self.btn_pro._actualizar_estado(self.btn_pro, "normal")

    def _alternar_voz(self, *a):
        self.voz_activa = not self.voz_activa
        self.btn_voz.text = "Voz: ON" if self.voz_activa else "Voz: OFF"

    def _al_recibir_voz(self, texto):
        if texto:
            Clock.schedule_once(lambda *a: self.ejecutar_texto_directo(texto), 0)

    def agregar_chat(self, texto, es_usuario=False):
        ruta_img = None
        texto_mostrar = str(texto)

        for prefijo in ("IMG_MANGA::", "IMG_BIZ::", "RECIBO_PNG::"):
            if texto_mostrar.startswith(prefijo):
                partes = texto_mostrar.split("::", 2)
                if len(partes) == 3:
                    ruta_img = partes[1]
                    texto_mostrar = partes[2]
                break

        if len(self.chat_box.children) >= 45:
            self.chat_box.remove_widget(self.chat_box.children[-1])

        burbuja = BurbujaChat(texto_mostrar, es_usuario=es_usuario, ruta_img=ruta_img)
        self.chat_box.add_widget(burbuja)
        Clock.schedule_once(lambda *a: setattr(self.scroll, "scroll_y", 0), 0.1)

        if not es_usuario and self.voz_activa:
            hablar_android(texto_mostrar[:280])

    def accion_rapida(self, texto):
        self.ejecutar_texto_directo(texto)

    def ejecutar_texto_directo(self, texto):
        self.entrada.text = texto
        self.enviar_mensaje()
    def enviar_mensaje(self):
        texto = self.entrada.text.strip()
        if not texto:
            return
        self.entrada.text = ""
        self.agregar_chat(texto, es_usuario=True)

        es_pro, _ = verificar_licencia()
        es_creador = bool(self.perfil_activo.get("creador"))
        es_clave = any(k in texto.upper() for k in ("LIRIA-VIP-", "LIRIA-M30-", "LIRIA-A12-", "LIRIA-PROMO-", "LIRIA-TRAB-", "LIRIA-BAJA-"))

        if not es_pro and not es_creador and not es_clave:
            restantes = usos_gratis_restantes()
            if restantes <= 0:
                self.agregar_chat(
                    "Has alcanzado el límite de consultas gratuitas. Activa tu Licencia PRO para uso ilimitado.",
                    es_usuario=False,
                )
                self.abrir_modal_licencia()
                return
            registrar_uso_gratis()
            self._refrescar_estado_pro()

        def _procesar_en_hilo():
            try:
                if es_clave and not any(w in texto.lower() for w in ("activar cliente", "activar promo", "crear pase", "autorizar")):
                    ok, msg = activar_con_clave(texto)
                    resp = msg
                else:
                    resp = responder_comando(texto)
            except Exception as e:
                resp = f"Ocurrió un detalle al procesar tu solicitud: {e}"

            def _ui_post(*a):
                self.agregar_chat(resp, es_usuario=False)
                self._refrescar_estado_pro()
                self._actualizar_barra_viva()

            Clock.schedule_once(_ui_post, 0)

        threading.Thread(target=_procesar_en_hilo, daemon=True).start()

    def abrir_modal_licencia(self):
        id_dev = obtener_id_dispositivo()
        box = BoxLayout(orientation="vertical", padding=12, spacing=8)

        lbl_id = Label(
            text=f"[b]ID DE TU EQUIPO:[/b] [color=#00f0ff]{id_dev}[/color]\n[color=#a7f3d0]{detalle_licencia_actual()}[/color]",
            markup=True,
            size_hint_y=None,
            height=48,
            halign="center",
        )
        box.add_widget(lbl_id)

        sc = ScrollView(size_hint_y=0.45)
        lbl_info = Label(
            text=obtener_texto_pago_completo(),
            size_hint_y=None,
            halign="left",
            valign="top",
            font_size="13sp",
        )
        lbl_info.bind(width=lambda inst, w: setattr(inst, "text_size", (max(50, w - 10), None)))
        lbl_info.bind(texture_size=lambda inst, ts: setattr(inst, "height", ts + 10))
        sc.add_widget(lbl_info)
        box.add_widget(sc)

        inp_clave = TextInput(
            hint_text="Pega aquí tu clave (Ej: LIRIA-VIP-XXXX-XXXX)",
            multiline=False,
            size_hint_y=None,
            height=44,
        )
        box.add_widget(inp_clave)

        lbl_estado = Label(text="", markup=True, size_hint_y=None, height=34, font_size="12sp")
        box.add_widget(lbl_estado)

        fila1 = BoxLayout(orientation="horizontal", size_hint_y=None, height=42, spacing=6)
        b_act = BotonPro(text="Activar Clave", bg_color=(0.06, 0.72, 0.50, 1), font_size="12sp")
        b_cop = BotonPro(text="Copiar Pago", bg_color=(0.15, 0.45, 0.80, 1), font_size="12sp")
        fila1.add_widget(b_act)
        fila1.add_widget(b_cop)
        box.add_widget(fila1)

        fila2 = BoxLayout(orientation="horizontal", size_hint_y=None, height=42, spacing=6)
        b_wa = BotonPro(text="Enviar Capture WA", bg_color=(0.12, 0.65, 0.32, 1), font_size="12sp")
        b_cer = BotonPro(text="Cerrar", bg_color=(0.40, 0.42, 0.48, 1), font_size="12sp")
        fila2.add_widget(b_wa)
        fila2.add_widget(b_cer)
        box.add_widget(fila2)

        pop = Popup(title="Activación y Planes Liria AI PRO", content=box, size_hint=(0.94, 0.86))

        def _on_activar(*a):
            ok, msg = activar_con_clave(inp_clave.text)
            col = "#34d399" if ok else "#f87171"
            lbl_estado.text = f"[color={col}]{msg}[/color]"
            if ok:
                self._refrescar_estado_pro()
                self.agregar_chat(msg, es_usuario=False)

        def _on_copiar(*a):
            Clipboard.copy(f"ID: {id_dev} | {obtener_texto_copiar_pago()}")
            lbl_estado.text = "[color=#38bdf8]Datos de pago e ID copiados al portapapeles.[/color]"

        def _on_wa(*a):
            num_wa = "".join(c for c in str(PAGO_DATA["wa_num"]) if c.isdigit())
            msg_wa = urllib.parse.quote(
                f"Hola, quiero activar mi Licencia Liria AI 1000x PRO.\nMi ID de equipo es: {id_dev}\nAdjunto mi comprobante de pago:"
            )
            webbrowser.open(f"https://wa.me{num_wa}?text={msg_wa}")

        b_act.bind(on_press=_on_activar)
        b_cop.bind(on_press=_on_copiar)
        b_wa.bind(on_press=_on_wa)
        b_cer.bind(on_press=pop.dismiss)
        pop.open()


if __name__ == "__main__":
    LiriaAIProApp().run()
