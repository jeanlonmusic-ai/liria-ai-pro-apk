import os
import re
import ast
import threading
from kivy.clock import Clock
from kivy.uix.modalview import ModalView
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.metrics import dp
from rutas_sistema import ruta_datos, registrar_error_silencioso

try:
    from tema_liria import TarjetaLiria, BotonLiria, C_CIAN, C_ESMERALDA, C_VIOLETA, C_DORADO, C_GRIS
    _TEMA_OK = True
except Exception:
    _TEMA_OK = False

def _carpeta_salida(sub):
    for base in ("/sdcard/Download/Liria_AI", ruta_datos("salidas_liria")):
        try:
            dest = os.path.join(base, sub)
            os.makedirs(dest, exist_ok=True)
            prueba = os.path.join(dest, ".write_test")
            with open(prueba, "w", encoding="utf-8") as f:
                f.write("ok")
            os.remove(prueba)
            return dest
        except Exception:
            continue
    dest_fb = ruta_datos(sub)
    os.makedirs(dest_fb, exist_ok=True)
    return dest_fb

def _slug_seguro(texto, defecto="proyecto_liria"):
    slug = re.sub(r"[^a-zA-Z0-9]", "_", str(texto or "").strip().lower())
    slug = re.sub(r"_+", "_", slug).strip("_") or defecto
    if slug[0].isdigit():
        slug = f"app_{slug}"
    return slug
def _escribir_archivos_compilacion(ruta, nom, slug):
    spec_txt = (
        f"[app]\ntitle = {nom}\npackage.name = {slug}\npackage.domain = org.liria.creador\n"
        f"source.dir = .\nversion = 1.0\nrequirements = python3,kivy\norientation = portrait\n"
        f"android.api = 34\nandroid.minapi = 24\nandroid.archs = arm64-v8a\n"
    )
    wf_dir = os.path.join(ruta, ".github", "workflows")
    os.makedirs(wf_dir, exist_ok=True)
    wf_yml = (
        "name: Build APK\non: [push, workflow_dispatch]\njobs:\n  build:\n    runs-on: ubuntu-latest\n"
        "    steps:\n      - uses: actions/checkout@v4\n"
        "      - uses: actions/setup-python@v5\n        with:\n          python-version: '3.11'\n"
        "      - run: pip install buildozer cython\n      - run: buildozer -v android debug\n"
        "      - uses: actions/upload-artifact@v4\n        with:\n          name: apk-release\n          path: bin/*.apk\n"
    )
    with open(os.path.join(ruta, "buildozer.spec"), "w", encoding="utf-8") as f:
        f.write(spec_txt)
    with open(os.path.join(wf_dir, "build_apk.yml"), "w", encoding="utf-8") as f:
        f.write(wf_yml)

def construir_nueva_aplicacion(titulo, descripcion="Aplicación móvil autónoma generada por Liria AI"):
    slug = _slug_seguro(titulo, "liria_custom_app")
    nom = str(titulo or "").strip().title() or "Liria Custom App PRO"
    clase_app = "".join(p.capitalize() for p in slug.split("_")) + "App"
    ruta = os.path.join(_carpeta_salida("Apps_Creadas"), slug)
    os.makedirs(ruta, exist_ok=True)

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
        self.db_path = os.path.join(self.user_data_dir, "registros.json")
        self.items = self._cargar()
        root = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        root.add_widget(Label(text="[b][color=#00f0ff]{nom.upper()}[/color][/b]", markup=True, font_size="18sp", size_hint_y=None, height=dp(44)))
        root.add_widget(Label(text="{descripcion}", font_size="12sp", color=(0.75, 0.82, 0.92, 1), size_hint_y=None, height=dp(30)))
        self.inp = TextInput(hint_text="Escribe un registro o nota...", multiline=False, size_hint_y=None, height=dp(46))
        root.add_widget(self.inp)
        btn = Button(text="GUARDAR REGISTRO", size_hint_y=None, height=dp(46), background_normal="", background_color=(0.06, 0.72, 0.50, 1), bold=True)
        btn.bind(on_press=self.agregar)
        root.add_widget(btn)
        sc = ScrollView()
        self.lista = Label(text=self._formatear(), halign="left", valign="top", size_hint_y=None)
        self.lista.bind(width=lambda i, w: setattr(i, "text_size", (w - dp(10), None)))
        self.lista.bind(texture_size=lambda i, ts: setattr(i, "height", ts[1] + dp(10)))
        sc.add_widget(self.lista)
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
        return "\\n".join(f"• {{x}}" for x in reversed(self.items[-30:])) if self.items else "Sin registros aún."

    def agregar(self, *args):
        txt = self.inp.text.strip()
        if txt:
            self.items.append(txt)
            self.inp.text = ""
            try:
                with open(self.db_path, "w", encoding="utf-8") as f:
                    json.dump(self.items[-100:], f, ensure_ascii=False)
            except Exception:
                pass
            self.lista.text = self._formatear()

if __name__ == "__main__":
    {clase_app}().run()
'''
    readme_txt = f"# {nom}\n\nGenerado automáticamente por **Liria AI 1000x PRO** (`jeanlonmusic-ai`).\n"
    try:
        with open(os.path.join(ruta, "main.py"), "w", encoding="utf-8") as f:
            f.write(codigo_main)
        with open(os.path.join(ruta, "README.md"), "w", encoding="utf-8") as f:
            f.write(readme_txt)
        _escribir_archivos_compilacion(ruta, nom, slug)
        return f"APLICACIÓN '{nom}' FABRICADA EN: {ruta} (incluye main.py, buildozer.spec y GitHub Actions listo)."
    except Exception as e:
        registrar_error_silencioso("construir_nueva_aplicacion", e)
        return f"Error al generar aplicación: {e}"

def crear_habilidad_liria_vip(nombre_habilidad, respuesta_base="Habilidad personalizada ejecutada con éxito."):
    slug = _slug_seguro(nombre_habilidad, "poder_personalizado")
    carpeta_hab = ruta_datos("habilidades_liria")
    os.makedirs(carpeta_hab, exist_ok=True)
    ruta_py = os.path.join(carpeta_hab, f"poder_{slug}.py")
    palabra_clave = slug.replace("_", " ")
    resp_segura = str(respuesta_base or "").replace('"', "'")
    codigo = (
        f'def procesar_{slug}(texto, perfil=None):\n'
        f'    if "{palabra_clave}" in str(texto or "").lower():\n'
        f'        return "{resp_segura}"\n'
        f'    return None\n'
    )
    try:
        ast.parse(codigo)
        with open(ruta_py, "w", encoding="utf-8") as f:
            f.write(codigo)
        return f"HABILIDAD INTEGRADA: '{palabra_clave}' verificada y creada en {ruta_py}."
    except Exception as e:
        registrar_error_silencioso("crear_habilidad_liria_vip", e)
        return f"Error al crear habilidad: {e}"
def crear_videojuego_aaa(titulo, genero="Battle Royale Táctico + MOBA 5v5"):
    slug = _slug_seguro(titulo, "liria_legends_warfare")
    nom = str(titulo or "").strip().title() or "Liria Legends: Cyber Warfare"
    clase_juego = "".join(p.capitalize() for p in slug.split("_")) + "Game"
    ruta = os.path.join(_carpeta_salida("Videojuegos_AAA"), slug)
    os.makedirs(ruta, exist_ok=True)

    gdd = (
        f"# DOCUMENTO MAESTRO DE DISEÑO (GDD) - {nom.upper()}\n"
        f"Creador: jeanlonmusic-ai | Género: {genero}\n"
        f"- Modo 1: Extracción Táctica FPS/TPS (60 FPS).\n"
        f"- Modo 2: Arena MOBA 5v5 con 3 líneas y jefes épicos.\n"
    )
    motor_py = f'''from kivy.app import App
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.metrics import dp

Window.clearcolor = (0.04, 0.05, 0.10, 1)

class {clase_juego}(App):
    def build(self):
        self.hp_jugador = 1000
        self.hp_rival = 1000
        self.kills = 0
        root = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        self.hud = Label(text="{nom.upper()}\\nHP: 1000 | Enemigo: 1000 | Bajas: 0", font_size="16sp", bold=True)
        root.add_widget(self.hud)
        self.log = Label(text="Arena lista. Elige tu ataque:", font_size="14sp")
        root.add_widget(self.log)
        for txt, dmg, col in [
            ("DISPARO TÁCTICO", 220, (0.0, 0.72, 0.85, 1)),
            ("HABILIDAD DEFINITIVA", 410, (0.58, 0.25, 0.88, 1)),
            ("ESCUDO Y CURACIÓN", -180, (0.08, 0.72, 0.45, 1)),
        ]:
            b = Button(text=txt, size_hint_y=None, height=dp(48), background_normal="", background_color=col, bold=True)
            b.bind(on_press=lambda inst, d=dmg: self.turno(d))
            root.add_widget(b)
        return root

    def turno(self, dmg):
        if dmg < 0:
            self.hp_jugador = min(1000, self.hp_jugador - dmg)
            accion = f"Curación (+{{-dmg}} HP)"
        else:
            self.hp_rival = max(0, self.hp_rival - dmg)
            accion = f"Ataque (-{{dmg}} HP)"
            if self.hp_rival == 0:
                self.kills += 1
                self.hp_rival = 1000 + (self.kills * 150)
                accion += " -> ¡ENEMIGO ELIMINADO!"
        self.hud.text = f"{nom.upper()}\\nHP: {{self.hp_jugador}} | Enemigo: {{self.hp_rival}} | Bajas: {{self.kills}}"
        self.log.text = accion

if __name__ == "__main__":
    {clase_juego}().run()
'''
    try:
        with open(os.path.join(ruta, "GDD_Master.md"), "w", encoding="utf-8") as f:
            f.write(gdd)
        with open(os.path.join(ruta, "main.py"), "w", encoding="utf-8") as f:
            f.write(motor_py)
        _escribir_archivos_compilacion(ruta, nom, slug)
        return f"VIDEOJUEGO AAA '{nom}' CREADO en {ruta} (con GDD y compilador APK)."
    except Exception as e:
        registrar_error_silencioso("crear_videojuego_aaa", e)
        return f"Error al crear videojuego: {e}"
def crear_anime_top1(titulo, tematica="Acción Sobrenatural y Ciencia Ficción"):
    nom = str(titulo or "").strip().title() or "Crónicas de Liria: Ascensión"
    try:
        from liria_anime_studio_50x import generar_anime_rapido
        return generar_anime_rapido(nom, formato="vertical")
    except Exception as e:
        registrar_error_silencioso("crear_anime_top1", e)
        return f"Aviso Anime Top 1: {e}"

def crear_manga_top1_liria(titulo, estilo="Shonen / Seinen Oscuro"):
    nom = str(titulo or "").strip().title() or "Liria: Código Infinito"
    try:
        from liria_mangaka_memoria import crear_o_mejorar_capitulo
        ruta_pag, dir_cap = crear_o_mejorar_capitulo(num_capitulo=1, num_paginas=1, tema_custom=nom)
        if ruta_pag and os.path.exists(ruta_pag):
            return f"IMG_MANGA::{ruta_pag}::Manga Top 1 '{nom}' creado en {dir_cap}."
    except Exception as e:
        registrar_error_silencioso("crear_manga_top1_liria", e)
        return f"Aviso Manga Top 1: {e}"
    return f"MANGA TOP 1 '{nom}' generado."

def listar_proyectos_creados():
    base = "/sdcard/Download/Liria_AI" if os.path.exists("/sdcard/Download/Liria_AI") else ruta_datos("salidas_liria")
    apps = os.listdir(os.path.join(base, "Apps_Creadas")) if os.path.isdir(os.path.join(base, "Apps_Creadas")) else []
    juegos = os.listdir(os.path.join(base, "Videojuegos_AAA")) if os.path.isdir(os.path.join(base, "Videojuegos_AAA")) else []
    return (
        f"INVENTARIO DE FÁBRICA VIP ({base}):\n"
        f"• Apps Fabricadas ({len(apps)}): {', '.join(apps[-5:]) if apps else 'Ninguna aún'}\n"
        f"• Videojuegos AAA ({len(juegos)}): {', '.join(juegos[-5:]) if juegos else 'Ninguno aún'}"
    )

def procesar_fabrica_creador(texto):
    low = str(texto or "").strip().lower()
    if low in ("mis proyectos", "proyectos creados", "ver fabrica vip"):
        return listar_proyectos_creados()
    m_app = re.search(r"(?:fabrica|crea|construye)\s+(?:una\s+)?(?:app|aplicacion|aplicación)\s+(?:llamada\s+|de\s+)?(.+)$", low)
    if m_app:
        return construir_nueva_aplicacion(m_app.group(1).strip())
    m_juego = re.search(r"(?:crea|fabrica|diseña)\s+(?:un\s+)?(?:videojuego|juego)\s+(?:llamado\s+|de\s+)?(.+)$", low)
    if m_juego:
        return crear_videojuego_aaa(m_juego.group(1).strip())
    return None
def _btn_vip(texto, col_t, col_f, alto=46):
    if _TEMA_OK:
        return BotonLiria(texto, bg=col_t, height=dp(alto))
    return Button(text=texto, size_hint_y=None, height=dp(alto), background_normal="", background_color=col_f, bold=True)

def abrir_panel_creador_supremo(app_instancia):
    modal = ModalView(size_hint=(0.95, 0.82), background_color=(0.03, 0.05, 0.10, 0.95))
    if _TEMA_OK:
        cont = TarjetaLiria(orientation="vertical", bg=(0.06, 0.10, 0.18, 0.98), borde=(0.66, 0.33, 0.97, 0.55), radio=16, padding=dp(14), spacing=dp(8))
    else:
        cont = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(8))

    sc = ScrollView(size_hint=(1, 1))
    box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10))
    box.bind(minimum_height=box.setter("height"))

    box.add_widget(Label(
        text="[b][color=#c084fc]ESTUDIO SUPREMO DEL CREADOR VIP[/color][/b]\n[size=11sp][color=#cbd5e1]Fábrica de Apps, Juegos AAA, Habilidades e Iris[/color][/size]",
        markup=True, font_size="15sp", halign="center", size_hint_y=None, height=dp(48)
    ))

    inp_titulo = TextInput(
        hint_text="Título de App, Juego, Habilidad, Manga o Anime...",
        multiline=False, size_hint_y=None, height=dp(44),
        background_normal="", background_active="",
        background_color=(0.10, 0.15, 0.25, 1), foreground_color=(1, 1, 1, 1),
    )
    box.add_widget(inp_titulo)

    def _lanzar_en_hilo(fn_creadora, etiqueta):
        titulo_usr = inp_titulo.text.strip() or "Proyecto Liria VIP"
        modal.dismiss()
        if hasattr(app_instancia, "cambiar_vista"):
            app_instancia.cambiar_vista("chat")
        if hasattr(app_instancia, "_mostrar_pensando"):
            app_instancia._mostrar_pensando()

        def _tarea():
            try:
                res = fn_creadora(titulo_usr)
            except Exception as e:
                res = f"Error en {etiqueta}: {e}"
            if hasattr(app_instancia, "_mostrar_respuesta"):
                Clock.schedule_once(lambda dt: app_instancia._mostrar_respuesta(res), 0)
            elif hasattr(app_instancia, "agregar_chat"):
                Clock.schedule_once(lambda dt: app_instancia.agregar_chat("Estudio VIP", res), 0)

        threading.Thread(target=_tarea, daemon=True).start()

    b_app = _btn_vip("1. FABRICAR NUEVA APP PYTHON/APK", C_CIAN if _TEMA_OK else (0.0, 0.72, 0.85, 1), (0.0, 0.72, 0.85, 1))
    b_app.bind(on_press=lambda *a: _lanzar_en_hilo(construir_nueva_aplicacion, "Fábrica de Apps"))
    box.add_widget(b_app)

    b_juego = _btn_vip("2. CREAR VIDEOJUEGO AAA + GDD", C_ESMERALDA if _TEMA_OK else (0.08, 0.72, 0.45, 1), (0.08, 0.72, 0.45, 1))
    b_juego.bind(on_press=lambda *a: _lanzar_en_hilo(crear_videojuego_aaa, "Fábrica de Videojuegos"))
    box.add_widget(b_juego)

    b_hab = _btn_vip("3. CREAR HABILIDAD/PLUGIN PARA LIRIA", C_CIAN if _TEMA_OK else (0.10, 0.55, 0.75, 1), (0.10, 0.55, 0.75, 1))
    b_hab.bind(on_press=lambda *a: _lanzar_en_hilo(crear_habilidad_liria_vip, "Creador de Habilidades"))
    box.add_widget(b_hab)

    b_manga = _btn_vip("4. GENERAR MANGA TOP 1 (IRIS)", C_VIOLETA if _TEMA_OK else (0.55, 0.25, 0.85, 1), (0.55, 0.25, 0.85, 1))
    b_manga.bind(on_press=lambda *a: _lanzar_en_hilo(crear_manga_top1_liria, "Estudio Manga"))
    box.add_widget(b_manga)

    b_anime = _btn_vip("5. GENERAR ANIME TOP 1 VERTICAL", C_DORADO if _TEMA_OK else (0.85, 0.60, 0.12, 1), (0.85, 0.60, 0.12, 1))
    b_anime.bind(on_press=lambda *a: _lanzar_en_hilo(crear_anime_top1, "Estudio Anime"))
    box.add_widget(b_anime)

    b_inv = _btn_vip("6. VER INVENTARIO DE PROYECTOS", C_ESMERALDA if _TEMA_OK else (0.12, 0.58, 0.42, 1), (0.12, 0.58, 0.42, 1))
    b_inv.bind(on_press=lambda *a: (modal.dismiss(), getattr(app_instancia, "agregar_chat", lambda *x: None)("Estudio VIP", listar_proyectos_creados())))
    box.add_widget(b_inv)

    b_bio = _btn_vip("7. ABRIR BÓVEDA BIOMÉTRICA CREADOR", C_VIOLETA if _TEMA_OK else (0.35, 0.28, 0.65, 1), (0.35, 0.28, 0.65, 1))
    def _abrir_bio(*a):
        modal.dismiss()
        try:
            from doble_biometria_creador import abrir_asistente_doble_biometria
            abrir_asistente_doble_biometria(app_instancia)
        except Exception as e:
            if hasattr(app_instancia, "agregar_chat"):
                app_instancia.agregar_chat("Bóveda", f"Aviso biometría: {e}")
    b_bio.bind(on_press=_abrir_bio)
    box.add_widget(b_bio)

    sc.add_widget(box)
    cont.add_widget(sc)

    b_cerrar = _btn_vip("CERRAR PANEL VIP", C_GRIS if _TEMA_OK else (0.25, 0.30, 0.38, 1), (0.25, 0.30, 0.38, 1), 42)
    b_cerrar.bind(on_press=lambda *a: modal.dismiss())
    cont.add_widget(b_cerrar)

    modal.add_widget(cont)
    modal.open()
