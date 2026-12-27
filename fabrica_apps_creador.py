import os, re, threading
from kivy.uix.modalview import ModalView
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.clock import Clock
from kivy.metrics import dp
from rutas_sistema import ruta_datos
from interfaz_pro_ui import TarjetaModerna, BotonPro, C_CIAN, C_ESMERALDA, C_VIOLETA, C_ROJO, C_DORADO
from doble_biometria_creador import CEDULA_OFICIAL_CREADOR, VAULT_CEDULA_FILE
from estudio_aaa_creador import crear_videojuego_aaa, crear_anime_top1, crear_manga_top1_liria

def _es_trabajador():
    try:
        from perfiles_trabajo import es_trabajador_cobro
        return es_trabajador_cobro()
    except Exception:
        return False

def _enviar_a_chat_seguro(app_instancia, mensaje):
    if hasattr(app_instancia, "agregar_chat"):
        try:
            app_instancia.agregar_chat("Liria VIP", str(mensaje))
        except TypeError:
            app_instancia.agregar_chat(str(mensaje))

    if isinstance(mensaje, str) and mensaje.startswith("IMG_MANGA::"):
        partes = mensaje.split("::", 2)
        if len(partes) == 3 and os.path.exists(partes[1]) and hasattr(app_instancia, "_abrir_visor"):
            Clock.schedule_once(
                lambda dt, r=partes[1]: app_instancia._abrir_visor(r, getattr(app_instancia, "_compartir_archivo", None)),
                0.35
            )

def _ejecutar_comando_seguro(app_instancia, cmd):
    if hasattr(app_instancia, "accion_rapida"):
        app_instancia.accion_rapida(cmd)
    elif hasattr(app_instancia, "ejecutar_texto_directo"):
        app_instancia.ejecutar_texto_directo(cmd)

def construir_nueva_aplicacion(nombre_app, descripcion):
    slug = re.sub(r"[^a-zA-Z0-9]", "_", nombre_app.strip().lower()).strip("_") or "mi_app_pro"
    titulo = nombre_app.strip().title() or "Mi App Pro"
    desc = descripcion.strip() or "Aplicación móvil inteligente creada por Jean Loundry"

    base_dir = ruta_datos("Apps_Creadas")
    try:
        if os.path.exists("/sdcard/Download") and os.access("/sdcard/Download", os.W_OK):
            base_dir = "/sdcard/Download/Liria_AI/Apps_Creadas"
    except Exception:
        pass

    app_dir = os.path.join(base_dir, slug)
    os.makedirs(app_dir, exist_ok=True)

    codigo_main = f'''from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.metrics import dp

class {slug.title().replace("_", "")}App(App):
    def build(self):
        root = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(12))
        root.add_widget(Label(text="{titulo}", font_size="22sp", bold=True, size_hint_y=None, height=dp(40)))
        root.add_widget(Label(text="{desc}", font_size="14sp", size_hint_y=None, height=dp(40)))
        self.entrada = TextInput(hint_text="Escribe datos aquí...", multiline=False, size_hint_y=None, height=dp(46))
        root.add_widget(self.entrada)
        self.salida = Label(text="Listo para operar.", font_size="15sp")
        root.add_widget(self.salida)
        btn = Button(text="EJECUTAR ACCIÓN", size_hint_y=None, height=dp(48), background_color=(0.0, 0.75, 0.55, 1), bold=True)
        btn.bind(on_press=self.procesar)
        root.add_widget(btn)
        return root

    def procesar(self, *args):
        txt = self.entrada.text.strip()
        self.salida.text = f"Procesado en {titulo}: {{txt}}" if txt else "Ingresa un dato primero."

if __name__ == "__main__":
    {slug.title().replace("_", "")}App().run()
'''

    spec_txt = f'''[app]
title = {titulo}
package.name = {slug}
package.domain = org.liria.creador
source.dir = .
source.include_exts = py,png,jpg,kv,json
version = 1.0.0
requirements = python3,kivy==2.2.1
orientation = portrait
android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE,READ_MEDIA_IMAGES
android.api = 34
android.minapi = 24
[buildozer]
log_level = 2
'''

    with open(os.path.join(app_dir, "main.py"), "w", encoding="utf-8") as f:
        f.write(codigo_main)
    with open(os.path.join(app_dir, "buildozer.spec"), "w", encoding="utf-8") as f:
        f.write(spec_txt)

    return (
        f"APLICACIÓN CREADA CON ÉXITO:\n"
        f"- Nombre: {titulo}\n"
        f"- Carpeta lista para APK: {app_dir}"
    )

def abrir_panel_creador_supremo(app_instancia):
    if _es_trabajador() or os.path.exists(ruta_datos("pase_trabajador_activo.json")) or os.path.exists(ruta_datos("pase_promo_activo.json")):
        _enviar_a_chat_seguro(app_instancia, "Seguridad: Acceso exclusivo del Creador.")
        return

    modal = ModalView(size_hint=(0.96, 0.92), background_color=(0, 0, 0, 0.88))
    raiz = TarjetaModerna(orientation="vertical", padding=dp(12), spacing=dp(8), bg=(0.04, 0.06, 0.11, 0.99), borde=C_DORADO, radio=18)
    raiz.add_widget(Label(text="ESTUDIO SUPREMO DEL CREADOR", font_size="18sp", bold=True, color=C_DORADO, size_hint_y=None, height=dp(30)))

    scroll = ScrollView(size_hint=(1, 1))
    cont = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10), padding=(0, dp(4)))
    cont.bind(minimum_height=cont.setter("height"))

    tiene_r = os.path.exists(ruta_datos("liria_creator_face.npz")) or os.path.exists("liria_creator_face.npz")
    tiene_c = os.path.exists(VAULT_CEDULA_FILE)
    card_bio = TarjetaModerna(orientation="vertical", padding=dp(10), spacing=dp(6), size_hint_y=None, height=dp(135), bg=(0.08, 0.11, 0.19, 1), borde=C_CIAN, radio=14)
    card_bio.add_widget(Label(text=f"1. BIOMETRÍA (Rostro: {'OK' if tiene_r else 'Pendiente'} | CI {CEDULA_OFICIAL_CREADOR}: {'OK' if tiene_c else 'Pendiente'})", font_size="12sp", bold=True, color=C_CIAN, size_hint_y=None, height=dp(24)))
    g_bio = GridLayout(cols=2, spacing=dp(6), size_hint_y=None, height=dp(70))
    for txt_b, cmd_b, col_b in [("Escanear Rostro", "registrar rostro creador", C_CIAN), ("Escanear Cédula", "escanear mi cedula", C_ESMERALDA)]:
        b = BotonPro(text=txt_b, color_base=col_b, font_size="12sp")
        b.bind(on_press=lambda inst, c=cmd_b: (modal.dismiss(), _ejecutar_comando_seguro(app_instancia, c)))
        g_bio.add_widget(b)
    card_bio.add_widget(g_bio)
    cont.add_widget(card_bio)

    card_app = TarjetaModerna(orientation="vertical", padding=dp(10), spacing=dp(6), size_hint_y=None, height=dp(170), bg=(0.08, 0.11, 0.19, 1), borde=C_VIOLETA, radio=14)
    card_app.add_widget(Label(text="2. FÁBRICA DE APLICACIONES", font_size="12sp", bold=True, color=C_VIOLETA, size_hint_y=None, height=dp(24)))
    inp_nom = TextInput(hint_text="Nombre de la nueva App", multiline=False, size_hint_y=None, height=dp(38), font_size="13sp")
    inp_desc = TextInput(hint_text="¿Qué debe hacer esta App?", multiline=False, size_hint_y=None, height=dp(38), font_size="13sp")
    btn_crear_app = BotonPro(text="CREAR APLICACIÓN Y CÓDIGO APK", color_base=C_VIOLETA, font_size="13sp", size_hint_y=None, height=dp(42))

    def _hacer_app(*a):
        try:
            res = construir_nueva_aplicacion(inp_nom.text, inp_desc.text)
        except Exception as e:
            res = f"Aviso al crear app: {e}"
        modal.dismiss()
        _enviar_a_chat_seguro(app_instancia, res)

    btn_crear_app.bind(on_press=_hacer_app)
    for w in (inp_nom, inp_desc, btn_crear_app):
        card_app.add_widget(w)
    cont.add_widget(card_app)

    card_aaa = TarjetaModerna(orientation="vertical", padding=dp(10), spacing=dp(6), size_hint_y=None, height=dp(135), bg=(0.08, 0.11, 0.19, 1), borde=C_DORADO, radio=14)
    card_aaa.add_widget(Label(text="3. ESTUDIO AAA (JUEGOS, ANIME Y MANGA)", font_size="12sp", bold=True, color=C_DORADO, size_hint_y=None, height=dp(24)))
    g_aaa = GridLayout(cols=3, spacing=dp(5), size_hint_y=None, height=dp(70))

    def _lanzar_aaa(titulo_carga, fn_generar):
        modal.dismiss()
        _enviar_a_chat_seguro(app_instancia, f"Iniciando producción en Estudio AAA: {titulo_carga}...")
        def _worker():
            try:
                res = fn_generar()
            except Exception as e:
                res = f"Detalle en Estudio AAA ({titulo_carga}): {e}"
            Clock.schedule_once(lambda dt: _enviar_a_chat_seguro(app_instancia, res), 0)
        threading.Thread(target=_worker, daemon=True).start()

    for txt_a, titulo_c, fn_a, col_a in [
        ("Juego AAA", "Juego AAA Liria Legends", lambda: crear_videojuego_aaa("Liria Legends"), C_ROJO),
        ("Anime Top 1", "Anime Crónicas de Liria", lambda: crear_anime_top1("Crónicas de Liria"), C_VIOLETA),
        ("Manga Top 1", "Manga Liria Código Infinito", lambda: crear_manga_top1_liria("Liria Código Infinito"), C_ESMERALDA),
    ]:
        ba = BotonPro(text=txt_a, color_base=col_a, font_size="11sp")
        ba.bind(on_press=lambda inst, tc=titulo_c, f=fn_a: _lanzar_aaa(tc, f))
        g_aaa.add_widget(ba)
    card_aaa.add_widget(g_aaa)
    cont.add_widget(card_aaa)

    scroll.add_widget(cont)
    raiz.add_widget(scroll)
    btn_salir = BotonPro(text="CERRAR ESTUDIO DEL CREADOR", color_base=(0.25, 0.30, 0.40, 1), size_hint_y=None, height=dp(42))
    btn_salir.bind(on_press=lambda *a: modal.dismiss())
    raiz.add_widget(btn_salir)
    modal.add_widget(raiz)
    modal.open()

