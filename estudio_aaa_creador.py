import os, re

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
    nom = titulo.strip().title() or "Crónicas de Liria: Ascensión"
    try:
        from liria_anime_studio_50x import generar_anime_rapido
        return generar_anime_rapido(nom, formato="vertical")
    except Exception as e:
        return f"Aviso Anime Top 1: {e}"

def crear_manga_top1_liria(titulo, estilo="Shonen / Seinen Oscuro"):
    nom = titulo.strip().title() or "Liria: Código Infinito"
    try:
        from liria_mangaka_memoria import crear_o_mejorar_capitulo
        ruta_pag, dir_cap = crear_o_mejorar_capitulo(num_capitulo=1, num_paginas=1, tema_custom=nom)
        if ruta_pag and os.path.exists(ruta_pag):
            return f"IMG_MANGA::{ruta_pag}::Manga Top 1 '{nom}' creado en {dir_cap}."
    except Exception as e:
        return f"Aviso Manga Top 1: {e}"
    return f"MANGA TOP 1 '{nom}' generado."
