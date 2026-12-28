from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.metrics import dp
from tema_liria import (
    TarjetaLiria, BotonLiria, crear_campo_texto, crear_titulo_seccion,
    C_CIAN, C_ESMERALDA, C_VIOLETA, C_DORADO, C_ROJO, C_GRIS
)
from memoria_autonoma import (
    resumen_caja_hoy, registrar_movimiento_caja, listar_movimientos_recientes,
    guardar_conocimiento, listar_conocimientos, eliminar_conocimiento, obtener_tasa_bcv_local
)

class VistaNegocio(ScrollView):
    def __init__(self, app_ref, **kwargs):
        super().__init__(size_hint=(1, 1), bar_width=dp(3), **kwargs)
        self.app_ref = app_ref
        self.cont = BoxLayout(orientation="vertical", size_hint_y=None, padding=[dp(2), dp(4)], spacing=dp(10))
        self.cont.bind(minimum_height=self.cont.setter("height"))
        self.add_widget(self.cont)
        self.refrescar()

    def refrescar(self, *args):
        self.cont.clear_widgets()
        res = resumen_caja_hoy()
        tasa = res["tasa_bcv"]

        self.cont.add_widget(crear_titulo_seccion(
            "CENTRO COMERCIAL AUTÓNOMO",
            "Control de caja dual USD / Bolívares sin comandos",
            "#34d399"
        ))

        # Tarjeta Resumen Vivo
        card_res = TarjetaLiria(orientation="vertical", padding=dp(12), spacing=dp(6), size_hint_y=None, height=dp(124), borde=(0.06, 0.72, 0.50, 0.5))
        tasa_txt = f"{tasa:,.2f} Bs./$" if tasa > 0 else "Sin conexión (usando USD)"
        card_res.add_widget(Label(
            text=(
                f"[b][size=15sp][color=#10b981]Balance Hoy: ${res['balance_usd']:,.2f} USD[/color][/size][/b]\n"
                f"[size=13sp][color=#e2e8f0]Equivalente: {res['balance_bs']:,.2f} Bs.[/color][/size]\n"
                f"[size=11sp][color=#94a3b8]Ventas: ${res['ventas_usd']:,.2f}  |  Gastos: ${res['gastos_usd']:,.2f}  |  Tasa BCV: {tasa_txt}[/color][/size]"
            ),
            markup=True,
            halign="center",
            valign="middle",
        ))
        self.cont.add_widget(card_res)

        # Registro Rápido Venta / Gasto
        card_op = TarjetaLiria(orientation="vertical", padding=dp(12), spacing=dp(8), size_hint_y=None, height=dp(185))
        card_op.add_widget(Label(text="[b][color=#38bdf8]Registrar Movimiento Rápido[/color][/b]", markup=True, font_size="13sp", size_hint_y=None, height=dp(22), halign="left"))
        self.inp_concepto = crear_campo_texto("Concepto (ej. Venta mercancía, Pago servicio)")
        self.inp_monto = crear_campo_texto("Monto en USD (ej. 15.50)", solo_num=True)
        fila_btns = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(42), spacing=dp(8))
        b_venta = BotonLiria("+ Registrar Venta", bg=C_ESMERALDA)
        b_gasto = BotonLiria("- Registrar Gasto", bg=C_ROJO)
        b_venta.bind(on_press=lambda *a: self._guardar_op("VENTA"))
        b_gasto.bind(on_press=lambda *a: self._guardar_op("GASTO"))
        fila_btns.add_widget(b_venta)
        fila_btns.add_widget(b_gasto)

        self.lbl_feedback = Label(text="", markup=True, font_size="11sp", size_hint_y=None, height=dp(20))
        for w in (self.inp_concepto, self.inp_monto, fila_btns, self.lbl_feedback):
            card_op.add_widget(w)
        self.cont.add_widget(card_op)

        # Calculadora Rápida USD <-> Bs
        card_calc = TarjetaLiria(orientation="vertical", padding=dp(12), spacing=dp(8), size_hint_y=None, height=dp(135), borde=(0.88, 0.58, 0.12, 0.45))
        card_calc.add_widget(Label(text="[b][color=#fbbf24]Calculadora Instantánea USD <-> Bs.[/color][/b]", markup=True, font_size="13sp", size_hint_y=None, height=dp(22)))
        fila_c = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(42), spacing=dp(8))
        self.inp_calc = crear_campo_texto("Cantidad...", solo_num=True)
        b_a_bs = BotonLiria("USD -> Bs", bg=C_DORADO, size_hint_x=0.35)
        b_a_usd = BotonLiria("Bs -> USD", bg=C_CIAN, size_hint_x=0.35)
        b_a_bs.bind(on_press=lambda *a: self._convertir(True))
        b_a_usd.bind(on_press=lambda *a: self._convertir(False))
        fila_c.add_widget(self.inp_calc)
        fila_c.add_widget(b_a_bs)
        fila_c.add_widget(b_a_usd)
        self.lbl_calc = Label(text="[color=#94a3b8]Ingresa un monto para convertir con la tasa BCV.[/color]", markup=True, font_size="12sp", size_hint_y=None, height=dp(24))
        card_calc.add_widget(fila_c)
        card_calc.add_widget(self.lbl_calc)
        self.cont.add_widget(card_calc)

        # Últimos movimientos
        movs = listar_movimientos_recientes(8)
        if movs:
            self.cont.add_widget(crear_titulo_seccion("Últimos Movimientos", "", "#94a3b8"))
            for m in movs:
                es_v = m["tipo"] == "VENTA"
                col_h = "#34d399" if es_v else "#f87171"
                signo = "+" if es_v else "-"
                fila_m = TarjetaLiria(orientation="horizontal", padding=[dp(10), dp(6)], size_hint_y=None, height=dp(42), borde=(0.2, 0.28, 0.4, 0.4))
                lbl_m = Label(
                    text=f"[b][color={col_h}]{signo}${m['monto_usd']:,.2f}[/color][/b]  {m['concepto']}  [size=10sp][color=#64748b]({m['fecha'][-5:]})[/color][/size]",
                    markup=True,
                    font_size="12sp",
                    halign="left",
                    valign="middle"
                )
                lbl_m.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
                fila_m.add_widget(lbl_m)
                self.cont.add_widget(fila_m)

    def _guardar_op(self, tipo):
        try:
            monto = float(self.inp_monto.text.strip())
        except Exception:
            self.lbl_feedback.text = "[color=#f87171]Escribe un monto válido.[/color]"
            return
        if monto <= 0:
            return
        conc = self.inp_concepto.text.strip() or ("Venta directa" if tipo == "VENTA" else "Gasto operativo")
        registrar_movimiento_caja(tipo, conc, monto)
        self.inp_concepto.text = ""
        self.inp_monto.text = ""
        self.refrescar()
        self.app_ref.refrescar_barra()

    def _convertir(self, usd_a_bs):
        try:
            val = float(self.inp_calc.text.strip())
        except Exception:
            return
        tasa = obtener_tasa_bcv_local()
        if tasa <= 0:
            self.lbl_calc.text = "[color=#f87171]Sin tasa BCV en caché. Conéctate un segundo para actualizar.[/color]"
            return
        if usd_a_bs:
            self.lbl_calc.text = f"[b][color=#34d399]${val:,.2f} USD = {val * tasa:,.2f} Bs.[/color][/b] (Tasa: {tasa:,.2f})"
        else:
            self.lbl_calc.text = f"[b][color=#38bdf8]{val:,.2f} Bs. = ${val / tasa:,.2f} USD[/color][/b] (Tasa: {tasa:,.2f})"
class VistaEstudio(ScrollView):
    def __init__(self, app_ref, **kwargs):
        super().__init__(size_hint=(1, 1), bar_width=dp(3), **kwargs)
        self.app_ref = app_ref
        self.cont = BoxLayout(orientation="vertical", size_hint_y=None, padding=[dp(2), dp(4)], spacing=dp(10))
        self.cont.bind(minimum_height=self.cont.setter("height"))
        self.add_widget(self.cont)
        self.construir()

    def construir(self):
        self.cont.clear_widgets()
        self.cont.add_widget(crear_titulo_seccion(
            "ESTUDIO CREATIVO AUTÓNOMO",
            "Genera Manga en tinta B&N, Anime con doblaje o revisa tu galería",
            "#c084fc"
        ))

        # Tarjeta de Creación Directa Manga / Anime
        card_gen = TarjetaLiria(orientation="vertical", padding=dp(12), spacing=dp(8), size_hint_y=None, height=dp(210), borde=(0.48, 0.22, 0.82, 0.55))
        card_gen.add_widget(Label(text="[b][color=#e879f9]Nueva Producción Visual[/color][/b]", markup=True, font_size="13sp", size_hint_y=None, height=dp(22)))
        self.inp_tema = crear_campo_texto("Tema o título (ej. Duelo en Neo Caracas, Samurái Cibernético)")

        fila_tipos = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(46), spacing=dp(8))
        b_manga = BotonLiria("Crear Manga (B&N)", bg=C_ESMERALDA)
        b_anime = BotonLiria("Crear Anime (Color)", bg=C_VIOLETA)
        b_manga.bind(on_press=lambda *a: self._lanzar("crear manga"))
        b_anime.bind(on_press=lambda *a: self._lanzar("crear anime"))
        fila_tipos.add_widget(b_manga)
        fila_tipos.add_widget(b_anime)

        b_gal = BotonLiria("Abrir Galería de Obras Guardadas", bg=C_CIAN)
        b_gal.bind(on_press=lambda *a: self.app_ref._abrir_galeria(self.app_ref._compartir_archivo))

        card_gen.add_widget(self.inp_tema)
        card_gen.add_widget(fila_tipos)
        card_gen.add_widget(b_gal)
        self.cont.add_widget(card_gen)

        # Ideas rápidas de 1 toque
        card_ideas = TarjetaLiria(orientation="vertical", padding=dp(12), spacing=dp(8), size_hint_y=None, height=dp(150))
        card_ideas.add_widget(Label(text="[b][color=#38bdf8]Producciones Rápidas (1 Toque)[/color][/b]", markup=True, font_size="13sp", size_hint_y=None, height=dp(22)))
        grid = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, height=dp(92))
        presets = [
            ("Manga Cap. Nuevo", "crear capitulo manga"),
            ("Anime Duelo Neón", "crear anime duelo bajo la lluvia de neon"),
            ("Continuar Manga", "continua el manga"),
            ("Anime Acción", "crear anime batalla final de katanas"),
        ]
        for titulo_p, cmd_p in presets:
            bp = BotonLiria(titulo_p, bg=C_GRIS, height=dp(42), font_size="11sp")
            bp.bind(on_press=lambda inst, c=cmd_p: self.app_ref.ejecutar_desde_vista(c))
            grid.add_widget(bp)
        card_ideas.add_widget(grid)
        self.cont.add_widget(card_ideas)

        # Panel VIP exclusivo si el usuario es el Creador
        if self.app_ref.perfil_activo.get("creador"):
            card_vip = TarjetaLiria(orientation="vertical", padding=dp(12), spacing=dp(8), size_hint_y=None, height=dp(105), borde=(0.88, 0.58, 0.12, 0.65))
            card_vip.add_widget(Label(text="[b][color=#fbbf24]FÁBRICA SUPREMA DEL CREADOR (APPS & JUEGOS AAA)[/color][/b]", markup=True, font_size="12sp", size_hint_y=None, height=dp(22)))
            b_sup = BotonLiria("Abrir Estudio Supremo VIP", bg=C_DORADO)
            b_sup.bind(on_press=lambda *a: self.app_ref.abrir_vip_seguro())
            card_vip.add_widget(b_sup)
            self.cont.add_widget(card_vip)

    def _lanzar(self, prefijo):
        tema = self.inp_tema.text.strip()
        cmd = f"{prefijo} {tema}".strip()
        self.inp_tema.text = ""
        self.app_ref.ejecutar_desde_vista(cmd)
class VistaNucleo(ScrollView):
    def __init__(self, app_ref, **kwargs):
        super().__init__(size_hint=(1, 1), bar_width=dp(3), **kwargs)
        self.app_ref = app_ref
        self.cont = BoxLayout(orientation="vertical", size_hint_y=None, padding=[dp(2), dp(4)], spacing=dp(10))
        self.cont.bind(minimum_height=self.cont.setter("height"))
        self.add_widget(self.cont)
        self.refrescar()

    def refrescar(self, *args):
        self.cont.clear_widgets()
        self.cont.add_widget(crear_titulo_seccion(
            "NÚCLEO AUTÓNOMO Y MEMORIA",
            "Enséñale datos locales a Liria, gestiona permisos y respaldos",
            "#00f0ff"
        ))

        # Enseñar conocimiento nuevo a Liria
        card_mem = TarjetaLiria(orientation="vertical", padding=dp(12), spacing=dp(8), size_hint_y=None, height=dp(185))
        card_mem.add_widget(Label(text="[b][color=#38bdf8]Enseñar a Liria (Memoria Offline Permanente)[/color][/b]", markup=True, font_size="13sp", size_hint_y=None, height=dp(22)))
        self.inp_clave = crear_campo_texto("Pregunta o tema (ej. horario, precio delivery, clave wifi)")
        self.inp_valor = crear_campo_texto("Respuesta que Liria debe recordar")
        b_mem = BotonLiria("Guardar en Cerebro Local", bg=C_ESMERALDA)
        b_mem.bind(on_press=self._guardar_dato)
        card_mem.add_widget(self.inp_clave)
        card_mem.add_widget(self.inp_valor)
        card_mem.add_widget(b_mem)
        self.cont.add_widget(card_mem)

        # Herramientas del Sistema
        card_sys = TarjetaLiria(orientation="vertical", padding=dp(12), spacing=dp(8), size_hint_y=None, height=dp(145))
        card_sys.add_widget(Label(text="[b][color=#fbbf24]Control del Sistema y Seguridad[/color][/b]", markup=True, font_size="13sp", size_hint_y=None, height=dp(22)))
        grid_s = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, height=dp(92))
        acciones_sys = [
            ("Crear Respaldo", lambda *a: self.app_ref.ejecutar_desde_vista("crear respaldo"), C_CIAN),
            ("Pedir Permisos", lambda *a: self.app_ref._inicializar_servicios_seguros(0), C_VIOLETA),
            ("Licencia PRO", lambda *a: self.app_ref.abrir_modal_licencia(), C_DORADO),
            ("Superpoderes", lambda *a: self.app_ref.abrir_menu_poderes(), C_GRIS),
        ]
        for nom_s, fn_s, col_s in acciones_sys:
            bs = BotonLiria(nom_s, bg=col_s, height=dp(42), font_size="11sp")
            bs.bind(on_press=fn_s)
            grid_s.add_widget(bs)
        card_sys.add_widget(grid_s)
        self.cont.add_widget(card_sys)

        # Lista de conocimientos aprendidos
        datos = listar_conocimientos(12)
        if datos:
            self.cont.add_widget(crear_titulo_seccion("Conocimientos Guardados", "Toca [X] para olvidar un dato", "#94a3b8"))
            for d in datos:
                fila = TarjetaLiria(orientation="horizontal", padding=[dp(10), dp(6)], spacing=dp(6), size_hint_y=None, height=dp(44), borde=(0.2, 0.3, 0.45, 0.4))
                lbl = Label(
                    text=f"[b][color=#38bdf8]{d['clave']}:[/color][/b] {d['valor']}",
                    markup=True,
                    font_size="11sp",
                    halign="left",
                    valign="middle"
                )
                lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
                b_del = BotonLiria("X", bg=C_ROJO, size_hint_x=None, width=dp(36), height=dp(32), font_size="11sp")
                b_del.bind(on_press=lambda inst, rid=d["id"]: (eliminar_conocimiento(rid), self.refrescar()))
                fila.add_widget(lbl)
                fila.add_widget(b_del)
                self.cont.add_widget(fila)

    def _guardar_dato(self, *args):
        k = self.inp_clave.text.strip()
        v = self.inp_valor.text.strip()
        if k and v:
            guardar_conocimiento(k, v, categoria="manual")
            self.inp_clave.text = ""
            self.inp_valor.text = ""
            self.refrescar()
