import os
import re
import ast
import threading
from kivy.uix.modalview import ModalView
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.clock import Clock
from kivy.metrics import dp
from rutas_sistema import ruta_datos, registrar_error_silencioso
from interfaz_pro_ui import TarjetaModerna, BotonPro, C_CIAN, C_ESMERALDA, C_VIOLETA, C_ROJO, C_DORADO

try:
    from doble_biometria_creador import CEDULA_OFICIAL_CREADOR
except Exception:
    CEDULA_OFICIAL_CREADOR = "31636471"

try:
    from estudio_aaa_creador import crear_videojuego_aaa, crear_anime_top1, crear_manga_top1_liria
except Exception as e:
    registrar_error_silencioso("IMPORT:estudio_aaa_creador", e)
    crear_videojuego_aaa = lambda t="Liria Legends": f"Módulo Estudio AAA no disponible ({t})."
    crear_anime_top1 = lambda t="Crónicas de Liria": f"Módulo Anime AAA no disponible ({t})."
    crear_manga_top1_liria = lambda t="Liria Código Infinito": f"Módulo Manga AAA no disponible ({t})."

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

    if getattr(app_instancia, "voz_activa", False) and hasattr(app_instancia, "_hablar_seguro"):
        try:
            app_instancia._hablar_seguro(str(mensaje))
        except Exception:
            pass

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

def _carpeta_apps_fabricadas():
    base_dir = ruta_datos("Apps_Creadas")
    try:
        if os.path.exists("/sdcard/Download") and os.access("/sdcard/Download", os.W_OK):
            base_dir = "/sdcard/Download/Liria_AI/Apps_Creadas"
    except Exception:
        pass
    os.makedirs(base_dir, exist_ok=True)
    return base_dir

def construir_nueva_aplicacion(nombre_app, descripcion="Aplicación móvil inteligente creada por jeanlonmusic-ai"):
    slug = re.sub(r"[^a-zA-Z0-9]", "_", str(nombre_app or "").strip().lower())
    slug = re.sub(r"_+", "_", slug).strip("_") or "mi_app_pro"
    if slug[0].isdigit():
        slug = f"app_{slug}"

    titulo = str(nombre_app or "").strip().title() or "Mi App Pro"
    desc = str(descripcion or "").strip() or "Aplicación móvil inteligente creada por jeanlonmusic-ai"
    clase_app = "".join(p.capitalize() for p in slug.split("_")) + "App"

    app_dir = os.path.join(_carpeta_apps_fabricadas(), slug)
    os.makedirs(app_dir, exist_ok=True)

    codigo_main = f'''import os, json
from kivy.app import App
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.metrics import dp

Window.clearcolor = (0.04, 0.06, 0.11, 1)

class {clase_app}(App):
    def build(self):
        self.db_path = os.path.join(self.user_data_dir, "datos_app.json")
        self.historial = self._cargar()
        root = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(10))
        root.add_widget(Label(text="[b][color=#00f0ff]{titulo.upper()}[/color][/b]", markup=True, font_size="20sp", size_hint_y=None, height=dp(42)))
        root.add_widget(Label(text="{desc}", font_size="13sp", color=(0.75, 0.82, 0.92, 1), size_hint_y=None, height=dp(32)))
        self.entrada = TextInput(hint_text="Escribe datos aquí...", multiline=False, size_hint_y=None, height=dp(46))
        root.add_widget(self.entrada)
        fila = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(46), spacing=dp(8))
        btn = Button(text="EJECUTAR Y GUARDAR", background_normal="", background_color=(0.0, 0.75, 0.55, 1), bold=True)
        btn.bind(on_press=self.procesar)
        btn_clr = Button(text="LIMPIAR", size_hint_x=0.35, background_normal="", background_color=(0.75, 0.22, 0.28, 1), bold=True)
        btn_clr.bind(on_press=self.limpiar)
        fila.add_widget(btn)
        fila.add_widget(btn_clr)
        root.add_widget(fila)
        sc = ScrollView()
        self.salida = Label(text=self._formatear(), font_size="14sp", halign="left", valign="top", size_hint_y=None)
        self.salida.bind(width=lambda i, w: setattr(i, "text_size", (w - dp(10), None)))
        self.salida.bind(texture_size=lambda i, ts: setattr(i, "height", ts[1] + dp(10)))
        sc.add_widget(self.salida)
        root.add_widget(sc)
        return root

    def _cargar(self):
        if os.path.exists(self.db_path):
            try:
                with open(self.db_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return []

    def _formatear(self):
        return "\\n".join(f"• {{x}}" for x in reversed(self.historial[-30:])) if self.historial else "Listo para operar."

    def _guardar(self):
        try:
            with open(self.db_path, "w", encoding="utf-8") as f:
                json.dump(self.historial[-50:], f, ensure_ascii=False)
        except Exception:
            pass

    def limpiar(self, *args):
        self.historial = []
        self._guardar()
        self.salida.text = "Historial limpiado."

    def procesar(self, *args):
        txt = self.entrada.text.strip()
        if not txt:
            self.salida.text = "Ingresa un dato primero."
            return
        self.historial.append(f"Procesado en {titulo}: {{txt}}")
        self.entrada.text = ""
        self._guardar()
        self.salida.text = self._formatear()

if __name__ == "__main__":
    {clase_app}().run()
'''

    spec_txt = f'''[app]
title = {titulo}
package.name = {slug}
package.domain = org.liria.creador
source.dir = .
source.include_exts = py,png,jpg,kv,json
version = 1.0.0
requirements = python3,kivy==2.3.0
orientation = portrait
android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE,READ_MEDIA_IMAGES
android.api = 34
android.minapi = 24
android.archs = arm64-v8a
[buildozer]
log_level = 2
'''

    wf_dir = os.path.join(app_dir, ".github", "workflows")
    os.makedirs(wf_dir, exist_ok=True)
    wf_yml = (
        "name: Build APK\non: [push, workflow_dispatch]\njobs:\n  build:\n    runs-on: ubuntu-latest\n"
        "    steps:\n      - uses: actions/checkout@v4\n"
        "      - uses: actions/setup-python@v5\n        with:\n          python-version: '3.11'\n"
        "      - run: pip install buildozer cython\n      - run: buildozer -v android debug\n"
        "      - uses: actions/upload-artifact@v4\n        with:\n          name: apk-release\n          path: bin/*.apk\n"
    )
    readme_txt = f"# {titulo}\n\n{desc}\n\nGenerado por **Liria AI 1000x PRO** (`jeanlonmusic-ai`).\n"

    with open(os.path.join(app_dir, "main.py"), "w", encoding="utf-8") as f:
        f.write(codigo_main)
    with open(os.path.join(app_dir, "buildozer.spec"), "w", encoding="utf-8") as f:
        f.write(spec_txt)
    with open(os.path.join(app_dir, "README.md"), "w", encoding="utf-8") as f:
        f.write(readme_txt)
    with open(os.path.join(wf_dir, "build_apk.yml"), "w", encoding="utf-8") as f:
        f.write(wf_yml)

    return (
        f"APLICACIÓN CREADA CON ÉXITO:\n"
        f"- Nombre: {titulo}\n"
        f"- Carpeta lista para APK (GitHub Actions incluido): {app_dir}"
    )

def crear_habilidad_integrada(nombre_cmd, respuesta_cmd):
    slug = re.sub(r"[^a-zA-Z0-9]", "_", str(nombre_cmd or "").strip().lower())
    slug = re.sub(r"_+", "_", slug).strip("_") or "poder_vip"
    if slug[0].isdigit():
        slug = f"poder_{slug}"
    clave = slug.replace("_", " ")
    resp_limpia = str(respuesta_cmd or "Comando VIP ejecutado.").replace('"', "'").strip()
    carpeta = ruta_datos("habilidades_liria")
    os.makedirs(carpeta, exist_ok=True)
    ruta_py = os.path.join(carpeta, f"poder_{slug}.py")
    codigo = (
        f'def procesar_{slug}(texto, perfil=None):\n'
        f'    if "{clave}" in str(texto or "").lower():\n'
        f'        return "{resp_limpia}"\n'
        f'    return None\n'
    )
    ast.parse(codigo)
    with open(ruta_py, "w", encoding="utf-8") as f:
        f.write(codigo)
    return f"HABILIDAD INTEGRADA EN LIRIA: Di o escribe '{clave}' en el chat para activarla."

def listar_apps_fabricadas():
    carpeta = _carpeta_apps_fabricadas()
    creadas = sorted(os.listdir(carpeta)) if os.path.isdir(carpeta) else []
    if not creadas:
        return f"Aún no has fabricado aplicaciones en {carpeta}."
    return f"APPS FABRICADAS ({len(creadas)}) en {carpeta}:\n" + "\n".join(f"• {c}" for c in creadas[-10:])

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

    tiene_r = os.path.exists(ruta_datos("liria_creator_face.npz")) or os.path.exists("/sdcard/Download/Liria_AI/creador_bio.key")
    tiene_c = os.path.exists(ruta_datos("liria_creator_cedula.npz")) or os.path.exists("/sdcard/Download/Liria_AI/creador_ced.key")

    card_bio = TarjetaModerna(orientation="vertical", padding=dp(10), spacing=dp(6), size_hint_y=None, height=dp(135), bg=(0.08, 0.11, 0.19, 1), borde=C_CIAN, radio=14)
    card_bio.add_widget(Label(text=f"1. BIOMETRÍA (Rostro: {'OK' if tiene_r else 'Pendiente'} | CI {CEDULA_OFICIAL_CREADOR}: {'OK' if tiene_c else 'Pendiente'})", font_size="12sp", bold=True, color=C_CIAN, size_hint_y=None, height=dp(24)))
    g_bio = GridLayout(cols=2, spacing=dp(6), size_hint_y=None, height=dp(70))
    for txt_b, cmd_b, col_b in [("Escanear Rostro", "registrar rostro creador", C_CIAN), ("Escanear Cédula", "escanear mi cedula", C_ESMERALDA)]:
        b = BotonPro(text=txt_b, color_base=col_b, font_size="12sp")
        b.bind(on_press=lambda inst, c=cmd_b: (modal.dismiss(), _ejecutar_comando_seguro(app_instancia, c)))
        g_bio.add_widget(b)
    card_bio.add_widget(g_bio)
    cont.add_widget(card_bio)

    card_app = TarjetaModerna(orientation="vertical", padding=dp(10), spacing=dp(6), size_hint_y=None, height=dp(185), bg=(0.08, 0.11, 0.19, 1), borde=C_VIOLETA, radio=14)
    card_app.add_widget(Label(text="2. FÁBRICA DE APPS Y HABILIDADES IA", font_size="12sp", bold=True, color=C_VIOLETA, size_hint_y=None, height=dp(24)))
    inp_nom = TextInput(hint_text="Nombre de App, Habilidad o Proyecto AAA", multiline=False, size_hint_y=None, height=dp(38), font_size="13sp")
    inp_desc = TextInput(hint_text="Descripción o respuesta de la habilidad...", multiline=False, size_hint_y=None, height=dp(38), font_size="13sp")

    fila_btns_app = GridLayout(cols=3, size_hint_y=None, height=dp(44), spacing=dp(5))
    btn_crear_app = BotonPro(text="Crear App", color_base=C_VIOLETA, font_size="11sp")
    btn_crear_hab = BotonPro(text="+ Habilidad", color_base=C_ESMERALDA, font_size="11sp")
    btn_ver_apps = BotonPro(text="Mis Apps", color_base=C_CIAN, font_size="11sp")

    def _hacer_app(*a):
        nom_val = inp_nom.text
        desc_val = inp_desc.text
        modal.dismiss()
        def _worker_app():
            try:
                res = construir_nueva_aplicacion(nom_val, desc_val)
            except Exception as e:
                res = f"Aviso al crear app: {e}"
            Clock.schedule_once(lambda dt: _enviar_a_chat_seguro(app_instancia, res), 0)
        threading.Thread(target=_worker_app, daemon=True).start()

    def _hacer_hab(*a):
        nom_val = inp_nom.text
        desc_val = inp_desc.text
        modal.dismiss()
        try:
            res = crear_habilidad_integrada(nom_val, desc_val)
        except Exception as e:
            res = f"Aviso al crear habilidad: {e}"
        _enviar_a_chat_seguro(app_instancia, res)

    btn_crear_app.bind(on_press=_hacer_app)
    btn_crear_hab.bind(on_press=_hacer_hab)
    btn_ver_apps.bind(on_press=lambda *a: (modal.dismiss(), _enviar_a_chat_seguro(app_instancia, listar_apps_fabricadas())))
    for b_item in (btn_crear_app, btn_crear_hab, btn_ver_apps):
        fila_btns_app.add_widget(b_item)

    for w in (inp_nom, inp_desc, fila_btns_app):
        card_app.add_widget(w)
    cont.add_widget(card_app)

    card_aaa = TarjetaModerna(orientation="vertical", padding=dp(10), spacing=dp(6), size_hint_y=None, height=dp(135), bg=(0.08, 0.11, 0.19, 1), borde=C_DORADO, radio=14)
    card_aaa.add_widget(Label(text="3. ESTUDIO AAA (JUEGOS, ANIME Y MANGA)", font_size="12sp", bold=True, color=C_DORADO, size_hint_y=None, height=dp(24)))
    g_aaa = GridLayout(cols=3, spacing=dp(5), size_hint_y=None, height=dp(70))

    def _lanzar_aaa(tipo_prod, defecto_titulo, fn_generar):
        titulo_custom = inp_nom.text.strip() or defecto_titulo
        modal.dismiss()
        _enviar_a_chat_seguro(app_instancia, f"Iniciando producción en Estudio AAA: {tipo_prod} ({titulo_custom})...")
        def _worker():
            try:
                res = fn_generar(titulo_custom)
            except Exception as e:
                res = f"Detalle en Estudio AAA ({titulo_custom}): {e}"
            Clock.schedule_once(lambda dt: _enviar_a_chat_seguro(app_instancia, res), 0)
        threading.Thread(target=_worker, daemon=True).start()

    for txt_a, tipo_p, def_t, fn_a, col_a in [
        ("Juego AAA", "Juego AAA", "Liria Legends", crear_videojuego_aaa, C_ROJO),
        ("Anime Top 1", "Anime Top 1", "Crónicas de Liria", crear_anime_top1, C_VIOLETA),
        ("Manga Top 1", "Manga Top 1", "Liria Código Infinito", crear_manga_top1_liria, C_ESMERALDA),
    ]:
        ba = BotonPro(text=txt_a, color_base=col_a, font_size="11sp")
        ba.bind(on_press=lambda inst, tp=tipo_p, dt=def_t, f=fn_a: _lanzar_aaa(tp, dt, f))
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

