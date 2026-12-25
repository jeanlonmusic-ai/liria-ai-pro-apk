import os, re, datetime

def _carpeta_salida(sub):
    base = "/sdcard/Download/Liria_AI" if os.path.exists("/sdcard/Download") else "salidas_liria"
    dest = os.path.join(base, sub)
    os.makedirs(dest, exist_ok=True)
    return dest

def crear_videojuego_aaa(titulo, genero="Battle Royale Táctico + MOBA 5v5"):
    slug = re.sub(r"[^a-zA-Z0-9]", "_", titulo.strip().lower()).strip("_") or "liria_legends_warfare"
    nom = titulo.strip().title() or "Liria Legends: Cyber Warfare"
    ruta = os.path.join(_carpeta_salida("Videojuegos_AAA"), slug)
    os.makedirs(ruta, exist_ok=True)
    gdd = f"# DOCUMENTO MAESTRO DE DISEÑO (GDD) - {nom.upper()}\nCreador: Jean Loundry | Género: {genero}\n- Modo 1: Extracción Táctica FPS/TPS (60 FPS).\n- Modo 2: Arena MOBA 5v5 con 3 líneas y jefes épicos.\n"
    open(os.path.join(ruta, "GDD_Master.md"), "w", encoding="utf-8").write(gdd)
    motor_py = f'''from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.metrics import dp

class {slug.title().replace("_", "")}Game(App):
    def build(self):
        self.hp_jugador = 1000
        self.hp_rival = 1000
        self.kills = 0
        root = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        self.hud = Label(text="{nom.upper()}\\nHP: 1000 | Enemigo: 1000 | Bajas: 0", font_size="16sp", bold=True)
        root.add_widget(self.hud)
        self.log = Label(text="Arena lista. Elige tu ataque:", font_size="14sp")
        root.add_widget(self.log)
        for txt, dmg in [("DISPARO TÁCTICO", 220), ("HABILIDAD DEFINITIVA", 410), ("ESCUDO Y CURACIÓN", -180)]:
            b = Button(text=txt, size_hint_y=None, height=dp(48), bold=True)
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
    {slug.title().replace("_", "")}Game().run()
'''
    open(os.path.join(ruta, "main.py"), "w", encoding="utf-8").write(motor_py)
    return f"VIDEOJUEGO AAA '{nom}' CREADO en {ruta}"

def crear_anime_top1(titulo, tematica="Acción Sobrenatural y Ciencia Ficción"):
    slug = re.sub(r"[^a-zA-Z0-9]", "_", titulo.strip().lower()).strip("_") or "anime_top1_liria"
    nom = titulo.strip().title() or "Crónicas de Liria: Ascensión"
    ruta = os.path.join(_carpeta_salida("Anime_Top1"), slug)
    os.makedirs(ruta, exist_ok=True)
    guion = f"# PRODUCCIÓN ANIME TOP 1: {nom.upper()}\nDirector: Jean Loundry | Género: {tematica}\n## EPISODIO 1: EL DESPERTAR DEL NÚCLEO\n"
    open(os.path.join(ruta, "Episodio_01_Guion_Master.md"), "w", encoding="utf-8").write(guion)
    return f"PRODUCCIÓN ANIME TOP 1 '{nom}' CREADA en {ruta}"

def crear_manga_top1_liria(titulo, estilo="Shonen / Seinen Oscuro"):
    slug = re.sub(r"[^a-zA-Z0-9]", "_", titulo.strip().lower()).strip("_") or "manga_top1_liria"
    nom = titulo.strip().title() or "Liria: Código Infinito"
    ruta = os.path.join(_carpeta_salida("Manga_Top1"), slug)
    os.makedirs(ruta, exist_ok=True)
    cap = f"# MANGA TOP 1: {nom.upper()} (CAPÍTULO 1)\nAutor: Jean Loundry & Liria AI | Estilo: {estilo}\n"
    open(os.path.join(ruta, "Capitulo_01_Storyboard.md"), "w", encoding="utf-8").write(cap)
    return f"MANGA TOP 1 '{nom}' CREADO en {ruta}"
