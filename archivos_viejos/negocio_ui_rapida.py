import os, json
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from ui_botones import BotonPro
from datos_pago import obtener_tasa_bcv_segura

def obtener_barra_resumen_vivo():
    ventas, gastos = 0.0, 0.0
    if os.path.exists("caja_negocio.json"):
        try:
            caja = json.load(open("caja_negocio.json", encoding="utf-8"))
            ventas = sum(float(x.get("monto", 0)) for x in caja if x.get("tipo") == "venta")
            gastos = sum(float(x.get("monto", 0)) for x in caja if x.get("tipo") == "gasto")
        except Exception:
            pass
    neto = ventas - gastos
    tasa = obtener_tasa_bcv_segura()
    bcv_txt = f"BCV: {tasa:,.2f} Bs" if tasa > 0 else "Offline"
    bs_neto = f" ({neto * tasa:,.0f} Bs)" if tasa > 0 else ""
    return f"[b]CAJA HOY:[/b] [color=#10b981]${neto:,.2f}{bs_neto}[/color]  |  [color=#38bdf8]{bcv_txt}[/color]"

def abrir_centro_tactil_negocio(ejecutar_comando_cb, actualizar_barra_cb):
    box = BoxLayout(orientation="vertical", padding=12, spacing=8)
    box.add_widget(Label(text="[b][color=#00f0ff]OPERACIONES RÁPIDAS DE NEGOCIO[/color][/b]", markup=True, size_hint_y=0.18, halign="center"))
    pop = Popup(title="Centro Táctil Comercial", content=box, size_hint=(0.94, 0.72))

    def _form_movimiento(tipo):
        pop.dismiss()
        f = BoxLayout(orientation="vertical", padding=12, spacing=8)
        tit = "REGISTRAR VENTA ($)" if tipo == "venta" else "REGISTRAR GASTO ($)"
        f.add_widget(Label(text=f"[b]{tit}[/b]", markup=True, size_hint_y=0.2))
        inp_m = TextInput(hint_text="Monto en USD (Ej: 15.5)", input_filter="float", multiline=False, size_hint_y=0.25)
        inp_d = TextInput(hint_text="Descripción", multiline=False, size_hint_y=0.25)
        fila = BoxLayout(orientation="horizontal", spacing=8, size_hint_y=0.25)
        b_ok = BotonPro(text="Guardar", bg_color=(0.06, 0.72, 0.5, 1), bold=True)
        b_ca = BotonPro(text="Cancelar", bg_color=(0.45, 0.45, 0.45, 1))
        fila.add_widget(b_ok); fila.add_widget(b_ca)
        for w in (inp_m, inp_d, fila): f.add_widget(w)
        p2 = Popup(title=tit, content=f, size_hint=(0.9, 0.48))
        def guardar(*a):
            if inp_m.text.strip():
                p2.dismiss()
                ejecutar_comando_cb(f"registra {tipo} {inp_m.text.strip()}$ {inp_d.text.strip() or tipo}")
                actualizar_barra_cb()
        b_ok.bind(on_press=guardar); b_ca.bind(on_press=p2.dismiss)
        p2.open()

    botones = [
        ("+ Registrar Venta ($)", (0.06, 0.72, 0.50, 1), lambda *a: _form_movimiento("venta")),
        ("- Registrar Gasto ($)", (0.85, 0.25, 0.35, 1), lambda *a: _form_movimiento("gasto")),
        ("Ver Inventario y Precios BCV", (0.15, 0.35, 0.55, 1), lambda *a: (pop.dismiss(), ejecutar_comando_cb("ver inventario"))),
        ("Ver Cuentas por Cobrar (Fiados)", (0.85, 0.55, 0.10, 1), lambda *a: (pop.dismiss(), ejecutar_comando_cb("ver fiados")))
    ]
    for txt, col, fn in botones:
        b = BotonPro(text=txt, bg_color=col, bold=True, size_hint_y=0.16)
        b.bind(on_press=fn)
        box.add_widget(b)

    b_cer = BotonPro(text="Cerrar", bg_color=(0.4, 0.4, 0.45, 1), size_hint_y=0.14)
    b_cer.bind(on_press=pop.dismiss)
    box.add_widget(b_cer)
    pop.open()
