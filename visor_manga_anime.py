import os, glob
from kivy.uix.modalview import ModalView
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.image import Image
from kivy.uix.button import Button
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.core.audio import SoundLoader
from kivy.clock import Clock
from kivy.metrics import dp
from rutas_sistema import ruta_datos

def _carpetas_creaciones():
    rutas = []
    for base in ("/sdcard/Download/Liria_AI", ruta_datos("")):
        if base and os.path.exists(base):
            for sub in ("Mangas_Liria", "Anime_Studio_Liria", "Manga_Top1", "Anime_Top1"):
                p = os.path.join(base, sub)
                if os.path.exists(p):
                    rutas.append(p)
    return rutas

def _buscar_paginas_hermanas(ruta_actual):
    if not ruta_actual or not os.path.exists(ruta_actual):
        return []
    carpeta = os.path.dirname(ruta_actual)
    nombre = os.path.basename(ruta_actual)

    if nombre.startswith("pagina_"):
        archivos = sorted(glob.glob(os.path.join(carpeta, "pagina_*.png")))
    elif nombre.startswith("Escena_"):
        pref = "_".join(nombre.split("_")[:-1])
        archivos = sorted(glob.glob(os.path.join(carpeta, f"{pref}_*.png")))
    elif nombre.startswith("Manga_"):
        archivos = sorted(glob.glob(os.path.join(carpeta, "Manga_*.png")))
    else:
        archivos = [ruta_actual]

    return archivos if archivos else [ruta_actual]

def _buscar_audio_asociado(ruta_img):
    if not ruta_img:
        return None
    carpeta = os.path.dirname(ruta_img)
    nombre = os.path.basename(ruta_img)
    if nombre.startswith("Escena_"):
        mp3 = os.path.join(carpeta, nombre.replace("Escena_", "Voz_").replace(".png", ".mp3"))
        if os.path.exists(mp3):
            return mp3
    return None

def _estilo_panel(widget, bg=(0.06, 0.09, 0.16, 1), borde=(0.0, 0.85, 0.95, 0.45), radio=14):
    with widget.canvas.before:
        Color(*bg)
        rect = RoundedRectangle(pos=widget.pos, size=widget.size, radius=[dp(radio)])
        Color(*borde)
        line = Line(rounded_rectangle=(widget.x, widget.y, widget.width, widget.height, dp(radio)), width=1.2)
    def _upd(*a):
        rect.pos = widget.pos
        rect.size = widget.size
        line.rounded_rectangle = (widget.x, widget.y, widget.width, widget.height, dp(radio))
    widget.bind(pos=_upd, size=_upd)

def _btn_pro(texto, bg, size_hint_x=1, height=dp(44), font_size="12sp"):
    b = Button(
        text=texto,
        size_hint_x=size_hint_x,
        size_hint_y=None,
        height=height,
        background_normal="",
        background_color=(0, 0, 0, 0),
        color=(1, 1, 1, 1),
        bold=True,
        font_size=font_size,
    )
    _estilo_panel(b, bg=bg, borde=(1, 1, 1, 0.22), radio=11)
    return b
def abrir_visor_interno(ruta_archivo, compartir_cb=None):
    if not ruta_archivo or not os.path.exists(ruta_archivo):
        return

    es_video = ruta_archivo.lower().endswith(".mp4")
    nombre_archivo = os.path.basename(ruta_archivo)
    es_anime_escenas = nombre_archivo.startswith("Escena_") or ("Anime" in ruta_archivo)
    paginas = [ruta_archivo] if es_video else _buscar_paginas_hermanas(ruta_archivo)

    estado = {
        "idx": paginas.index(ruta_archivo) if ruta_archivo in paginas else 0,
        "sonido": None,
        "auto_play": es_anime_escenas and len(paginas) > 1,
        "timer": None
    }

    etiqueta_modo = "ANIME STUDIO" if (es_video or es_anime_escenas) else "MANGA STUDIO"
    etiqueta_unidad = "Escena" if (es_video or es_anime_escenas) else "Pág."

    modal = ModalView(size_hint=(0.98, 0.97), background_color=(0.01, 0.02, 0.05, 0.96))
    raiz = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
    _estilo_panel(raiz, bg=(0.05, 0.07, 0.13, 0.99), borde=(0.0, 0.88, 1.0, 0.5), radio=18)

    top = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(46), spacing=dp(8))
    lbl_info = Label(
        text=f"[b][color=#00f0ff]{etiqueta_modo}[/color][/b]  [color=#94a3b8]|  {etiqueta_unidad} {estado['idx'] + 1} de {len(paginas)}[/color]\n[size=11sp][color=#cbd5e1]{nombre_archivo[:34]}[/color][/size]",
        markup=True,
        font_size="13sp",
        halign="left",
        valign="middle"
    )
    lbl_info.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
    btn_cerrar = _btn_pro("Cerrar [X]", bg=(0.78, 0.18, 0.26, 1), size_hint_x=0.30, height=dp(42))
    top.add_widget(lbl_info)
    top.add_widget(btn_cerrar)
    raiz.add_widget(top)

    marco_media = BoxLayout(orientation="vertical", padding=dp(6), size_hint=(1, 1))
    _estilo_panel(marco_media, bg=(0.02, 0.03, 0.07, 1), borde=(0.22, 0.30, 0.45, 0.5), radio=12)

    vid_ref = {"widget": None}
    if es_video:
        try:
            from kivy.uix.video import Video
            vid = Video(source=ruta_archivo, state="play", options={"eos": "loop"}, allow_stretch=True)
            vid_ref["widget"] = vid
            marco_media.add_widget(vid)
        except Exception as e:
            marco_media.add_widget(Label(text=f"No se pudo reproducir el video aquí:\n{e}", halign="center"))
    else:
        img_visor = Image(source=paginas[estado["idx"]], allow_stretch=True, keep_ratio=True)
        marco_media.add_widget(img_visor)

    raiz.add_widget(marco_media)

    def _detener_timer():
        if estado["timer"] is not None:
            try:
                estado["timer"].cancel()
            except Exception:
                pass
            estado["timer"] = None

    def _detener_audio():
        if estado["sonido"] is not None:
            try:
                estado["sonido"].stop()
                estado["sonido"].unload()
            except Exception:
                pass
            estado["sonido"] = None

    def _reproducir_audio_pagina():
        _detener_audio()
        if es_video:
            return
        ruta_mp3 = _buscar_audio_asociado(paginas[estado["idx"]])
        if ruta_mp3:
            try:
                snd = SoundLoader.load(ruta_mp3)
                if snd:
                    estado["sonido"] = snd
                    snd.play()
            except Exception:
                pass

    def _actualizar_vista():
        if es_video:
            return
        ruta_actual = paginas[estado["idx"]]
        img_visor.source = ruta_actual
        img_visor.reload()
        lbl_info.text = f"[b][color=#00f0ff]{etiqueta_modo}[/color][/b]  [color=#94a3b8]|  {etiqueta_unidad} {estado['idx'] + 1} de {len(paginas)}[/color]\n[size=11sp][color=#cbd5e1]{os.path.basename(ruta_actual)[:34]}[/color][/size]"
        _reproducir_audio_pagina()
    def _avanzar_auto(dt):
        if not estado["auto_play"] or len(paginas) <= 1:
            return
        estado["idx"] = (estado["idx"] + 1) % len(paginas)
        _actualizar_vista()

    def _iniciar_auto():
        _detener_timer()
        if estado["auto_play"] and len(paginas) > 1:
            estado["timer"] = Clock.schedule_interval(_avanzar_auto, 4.2)

    controles = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(46), spacing=dp(6))

    if not es_video:
        btn_ant = _btn_pro("< Anterior", bg=(0.15, 0.22, 0.35, 1), height=dp(44), font_size="11sp")
        texto_play = "Pausar" if estado["auto_play"] else ("Animar" if es_anime_escenas else "Doblaje")
        btn_audio = _btn_pro(texto_play, bg=(0.38, 0.22, 0.75, 1), height=dp(44), font_size="11sp")
        btn_sig = _btn_pro("Siguiente >", bg=(0.15, 0.22, 0.35, 1), height=dp(44), font_size="11sp")

        def _ir_ant(*a):
            estado["auto_play"] = False
            _detener_timer()
            if len(paginas) > 1:
                estado["idx"] = (estado["idx"] - 1) % len(paginas)
                _actualizar_vista()

        def _ir_sig(*a):
            estado["auto_play"] = False
            _detener_timer()
            if len(paginas) > 1:
                estado["idx"] = (estado["idx"] + 1) % len(paginas)
                _actualizar_vista()

        def _accion_central(*a):
            if len(paginas) > 1:
                estado["auto_play"] = not estado["auto_play"]
                if estado["auto_play"]:
                    btn_audio.text = "Pausar"
                    _reproducir_audio_pagina()
                    _iniciar_auto()
                else:
                    btn_audio.text = "Animar"
                    _detener_timer()
            else:
                _reproducir_audio_pagina()

        btn_ant.bind(on_press=_ir_ant)
        btn_audio.bind(on_press=_accion_central)
        btn_sig.bind(on_press=_ir_sig)
        controles.add_widget(btn_ant)
        controles.add_widget(btn_audio)
        controles.add_widget(btn_sig)

    if compartir_cb:
        btn_comp = _btn_pro("Compartir", bg=(0.06, 0.68, 0.48, 1), height=dp(44), font_size="11sp")
        btn_comp.bind(on_press=lambda *a: compartir_cb(paginas[estado["idx"]]))
        controles.add_widget(btn_comp)

    raiz.add_widget(controles)

    def _cerrar_todo(*a):
        _detener_timer()
        _detener_audio()
        if vid_ref["widget"] is not None:
            try:
                vid_ref["widget"].state = "stop"
            except Exception:
                pass
        modal.dismiss()

    btn_cerrar.bind(on_press=_cerrar_todo)
    modal.bind(on_dismiss=lambda *a: (_detener_timer(), _detener_audio()))
    modal.add_widget(raiz)
    modal.open()
    _reproducir_audio_pagina()
    _iniciar_auto()

def abrir_galeria_liria(compartir_cb=None):
    archivos = []
    for carpeta in _carpetas_creaciones():
        for root_dir, _, files in os.walk(carpeta):
            for f in files:
                if f.lower().endswith((".png", ".jpg", ".mp4")):
                    archivos.append(os.path.join(root_dir, f))

    archivos.sort(key=lambda x: os.path.getmtime(x), reverse=True)
    archivos = archivos[:36]

    modal = ModalView(size_hint=(0.97, 0.93), background_color=(0.01, 0.02, 0.05, 0.96))
    raiz = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
    _estilo_panel(raiz, bg=(0.05, 0.07, 0.13, 0.99), borde=(0.0, 0.88, 1.0, 0.5), radio=18)

    top = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(44), spacing=dp(8))
    lbl_g = Label(text=f"[b][color=#00f0ff]GALERÍA DE OBRAS[/color][/b]  [color=#94a3b8]({len(archivos)})[/color]", markup=True, font_size="15sp", halign="left")
    lbl_g.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
    b_x = _btn_pro("Cerrar [X]", bg=(0.78, 0.18, 0.26, 1), size_hint_x=0.30, height=dp(40))
    b_x.bind(on_press=lambda *a: modal.dismiss())
    top.add_widget(lbl_g)
    top.add_widget(b_x)
    raiz.add_widget(top)

    sc = ScrollView()
    grid = GridLayout(cols=2, spacing=dp(10), size_hint_y=None, padding=dp(4))
    grid.bind(minimum_height=grid.setter("height"))

    if not archivos:
        grid.add_widget(Label(text="Aún no tienes mangas ni animes guardados.\nPídele uno a Liria en el chat.", size_hint_y=None, height=dp(90), halign="center"))
    else:
        for ruta in archivos:
            card = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(215), padding=dp(6), spacing=dp(6))
            _estilo_panel(card, bg=(0.08, 0.11, 0.19, 1), borde=(0.20, 0.30, 0.48, 0.6), radio=12)
            if ruta.lower().endswith((".png", ".jpg")):
                im = Image(source=ruta, allow_stretch=True, keep_ratio=True)
                card.add_widget(im)
            else:
                card.add_widget(Label(text="[VIDEO ANIME MP4]", bold=True, color=(0, 0.94, 1, 1)))

            nom_corto = os.path.basename(ruta)[:20]
            btn_ver = _btn_pro(f"Abrir | {nom_corto}", bg=(0.14, 0.46, 0.82, 1), height=dp(36), font_size="11sp")
            btn_ver.bind(on_press=lambda *a, r=ruta: (modal.dismiss(), abrir_visor_interno(r, compartir_cb)))
            card.add_widget(btn_ver)
            grid.add_widget(card)

    sc.add_widget(grid)
    raiz.add_widget(sc)
    modal.add_widget(raiz)
    modal.open()
