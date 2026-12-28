import os
import re
import ast
import uuid
import shutil
import string
import secrets
import datetime
import operator
from rutas_sistema import ruta_datos

_OPS_SEGUROS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

def _evaluar_aritmetica_segura(expr):
    limpia = str(expr or "").replace(",", ".").replace("x", "*").replace("X", "*").replace("÷", "/").strip()
    if not re.match(r"^[0-9+\-*/().\s^]+$", limpia):
        return None
    limpia = limpia.replace("^", "**")

    def _eval_nodo(nodo):
        if isinstance(nodo, ast.Constant) and isinstance(nodo.value, (int, float)):
            return float(nodo.value)
        if isinstance(nodo, ast.BinOp) and type(nodo.op) in _OPS_SEGUROS:
            izq = _eval_nodo(nodo.left)
            der = _eval_nodo(nodo.right)
            if isinstance(nodo.op, ast.Pow) and abs(der) > 100:
                raise ValueError("Exponente demasiado grande")
            return _OPS_SEGUROS[type(nodo.op)](izq, der)
        if isinstance(nodo, ast.UnaryOp) and type(nodo.op) in _OPS_SEGUROS:
            return _OPS_SEGUROS[type(nodo.op)](_eval_nodo(nodo.operand))
        raise ValueError("Expresión no permitida")

    arbol = ast.parse(limpia, mode="eval")
    return _eval_nodo(arbol.body)

def _evaluar_fortaleza_clave(clave):
    pts = 0
    if len(clave) >= 12:
        pts += 2
    elif len(clave) >= 8:
        pts += 1
    if any(c.isupper() for c in clave):
        pts += 1
    if any(c.islower() for c in clave):
        pts += 1
    if any(c.isdigit() for c in clave):
        pts += 1
    if any(c in "!@#$%&*-_+=?." for c in clave):
        pts += 1

    if pts >= 5:
        nivel = "MUY ALTA (Blindada)"
    elif pts >= 4:
        nivel = "ALTA"
    elif pts >= 3:
        nivel = "MEDIA (Mejorable)"
    else:
        nivel = "DÉBIL (Fácil de adivinar)"
    return f"[Núcleo Orion • Auditoría de Clave]: Seguridad [b]{nivel}[/b] ({len(clave)} caracteres)."

def _fecha_hora_venezuela():
    dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    meses = [
        "enero", "febrero", "marzo", "abril", "mayo", "junio",
        "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
    ]
    ahora = datetime.datetime.now()
    hora_12 = ahora.strftime("%I:%M %p").lstrip("0")
    dia_nom = dias[ahora.weekday()]
    mes_nom = meses[ahora.month - 1]
    return f"[Núcleo Orion • Reloj Local]: [b]{dia_nom}, {ahora.day} de {mes_nom} de {ahora.year}[/b] — [b]{hora_12}[/b]."

def consultar_red_orion(texto):
    t = str(texto or "").strip()
    low = t.lower()

    # 1. Identidad, Reloj y Ayuda del Núcleo Orion
    if any(p in low for p in ("tu creador", "quien te creo", "quién te creó", "su creador", "quien te desarrollo")):
        return "[Núcleo Orion]: Mi creador es [b]Jean Loundry Terán Malavé[/b], desde Puerto Ordaz, Estado Bolívar, Venezuela."

    if any(p in low for p in ("que hora es", "qué hora es", "que fecha es", "qué fecha es", "fecha de hoy", "dia es hoy", "día es hoy")):
        return _fecha_hora_venezuela()

    if any(p in low for p in ("ayuda orion", "comandos orion", "utilidades orion")):
        return (
            "[b][color=#00f0ff]UTILIDADES NÚCLEO ORION (OFFLINE):[/color][/b]\n"
            "• Seguridad: 'genera contraseña de 16', 'genera pin', 'genera uuid', 'evaluar clave [texto]'\n"
            "• Comercio: '15% de 250', 'iva de 100', 'ganancia 30% sobre 40', 'descuento 20% a 85'\n"
            "• Matemáticas: 'calcula (120 * 3) + 45' o 'regla de tres 5 es 120 cuanto es 8'\n"
            "• Tiempo y Fiscal: 'que hora es', 'dias para 31/12/2026', 'validar rif J-12345678-9'\n"
            "• Conversiones: kg/lb, km/millas, °C/°F, metros/pies, litros/galones, MB/GB/TB\n"
            "• Sistema: 'espacio libre' o 'estado tecnico'"
        )

    # 2. Seguridad Criptográfica y Validación Fiscal VE
    if any(p in low for p in ("genera contraseña", "genera contrasena", "clave segura", "password segura", "generar password")):
        m_len = re.search(r"(\d{1,2})", low)
        longitud = max(8, min(32, int(m_len.group(1)))) if m_len else 16
        alfabeto = string.ascii_letters + string.digits + "!@#$%&*-_"
        pwd = "".join(secrets.choice(alfabeto) for _ in range(longitud))
        return f"[Núcleo Orion • Seguridad ({longitud} caracteres)]:\n[b]{pwd}[/b]"

    if any(p in low for p in ("genera pin", "generar pin", "pin aleatorio")):
        m_len = re.search(r"(\d{1,2})", low)
        digitos = max(4, min(12, int(m_len.group(1)))) if m_len else 6
        pin = "".join(secrets.choice(string.digits) for _ in range(digitos))
        return f"[Núcleo Orion • PIN Seguro]: [b]{pin}[/b]"

    if any(p in low for p in ("genera uuid", "generar uuid", "codigo unico", "código único")):
        return f"[Núcleo Orion • UUID]: [b]{str(uuid.uuid4()).upper()}[/b]"

    m_eval = re.match(r"^(?:evaluar|auditar|revisar)\s+(?:clave|contraseña|contrasena|password)\s+(.+)$", t, re.IGNORECASE)
    if m_eval:
        return _evaluar_fortaleza_clave(m_eval.group(1).strip())

    m_rif = re.search(r"(?:validar|revisar|verificar)\s+(?:rif|cedula|cédula)\s+([vejgpVEJGP]-?\d{6,9}(?:-?\d)?)", t)
    if m_rif:
        doc = m_rif.group(1).upper().replace(" ", "")
        if re.match(r"^[VEJGP]-?\d{8}-?\d$", doc):
            limpio = re.sub(r"[^A-Z0-9]", "", doc)
            formateado = f"{limpio[0]}-{limpio[1:9]}-{limpio[9]}"
            return f"[Núcleo Orion • Fiscal VE]: Formato RIF válido → [b]{formateado}[/b]."
        if re.match(r"^[VE]-?\d{6,9}$", doc):
            limpio = re.sub(r"[^A-Z0-9]", "", doc)
            return f"[Núcleo Orion • Identidad VE]: Formato Cédula válido → [b]{limpio[0]}-{limpio[1:]}[/b]."
        return f"[Núcleo Orion • Fiscal VE]: El formato [b]{doc}[/b] no coincide con Cédula ni RIF venezolano."

    m_dias = re.search(r"dias\s+(?:faltan\s+)?para\s+(\d{1,2})[/-](\d{1,2})[/-](\d{4})", low)
    if m_dias:
        try:
            d, m, y = int(m_dias.group(1)), int(m_dias.group(2)), int(m_dias.group(3))
            objetivo = datetime.date(y, m, d)
            hoy = datetime.date.today()
            diff = (objetivo - hoy).days
            if diff > 0:
                return f"[Núcleo Orion • Calendario]: Faltan [b]{diff} día(s)[/b] para el {objetivo.strftime('%d/%m/%Y')}."
            if diff == 0:
                return f"[Núcleo Orion • Calendario]: ¡La fecha {objetivo.strftime('%d/%m/%Y')} es [b]HOY[/b]!"
            return f"[Núcleo Orion • Calendario]: Esa fecha pasó hace [b]{abs(diff)} día(s)[/b]."
        except Exception:
            return "[Núcleo Orion • Calendario]: Fecha inválida. Usa el formato DD/MM/AAAA."
    # 3. Cálculos Comerciales (Porcentajes, IVA 16%, Margen, Descuentos, Regla de Tres)
    m_pct = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:%|por\s*ciento)\s+de\s+(\d+(?:[.,]\d+)?)", low)
    if m_pct:
        pct = float(m_pct.group(1).replace(",", "."))
        base = float(m_pct.group(2).replace(",", "."))
        res = base * (pct / 100.0)
        return f"[Núcleo Orion • Cálculo]: El [b]{pct:g}%[/b] de {base:,.2f} es [b]{res:,.2f}[/b] (Total +%: {base + res:,.2f} | Total -%: {base - res:,.2f})."

    m_desc = re.search(r"descuento\s+(?:del\s+)?(\d+(?:[.,]\d+)?)\s*%?\s+(?:a|de|sobre)\s+(\d+(?:[.,]\d+)?)", low)
    if m_desc:
        pct = float(m_desc.group(1).replace(",", "."))
        precio = float(m_desc.group(2).replace(",", "."))
        ahorro = precio * (pct / 100.0)
        return f"[Núcleo Orion • Descuento ({pct:g}%)]:\n• Precio original: {precio:,.2f}\n• Rebaja: [b]-{ahorro:,.2f}[/b]\n• Total a cobrar: [b]{precio - ahorro:,.2f}[/b]"

    m_iva = re.search(r"(?:iva\s+de|mas\s+iva|más\s+iva)\s+(\d+(?:[.,]\d+)?)", low)
    if m_iva:
        base = float(m_iva.group(1).replace(",", "."))
        iva = base * 0.16
        return f"[Núcleo Orion • IVA Venezuela 16%]:\n• Base: {base:,.2f}\n• IVA (16%): [b]{iva:,.2f}[/b]\n• Total con IVA: [b]{base + iva:,.2f}[/b]"

    m_gan = re.search(r"ganancia\s+(?:del\s+)?(\d+(?:[.,]\d+)?)\s*%?\s+(?:sobre|a|de)\s+(\d+(?:[.,]\d+)?)", low)
    if m_gan:
        margen = float(m_gan.group(1).replace(",", "."))
        costo = float(m_gan.group(2).replace(",", "."))
        utilidad = costo * (margen / 100.0)
        return f"[Núcleo Orion • Rentabilidad]:\n• Costo: {costo:,.2f}\n• Ganancia ({margen:g}%): [b]+{utilidad:,.2f}[/b]\n• Precio de venta: [b]{costo + utilidad:,.2f}[/b]"

    m_r3 = re.search(r"regla\s+de\s+tres.*?(\d+(?:[.,]\d+)?)\s+(?:es|son|=)\s+(\d+(?:[.,]\d+)?).*?(?:cuanto\s+es|cuánto\s+es|para)\s+(\d+(?:[.,]\d+)?)", low)
    if m_r3:
        a = float(m_r3.group(1).replace(",", "."))
        b = float(m_r3.group(2).replace(",", "."))
        c = float(m_r3.group(3).replace(",", "."))
        if a != 0:
            x = (b * c) / a
            return f"[Núcleo Orion • Regla de Tres]: Si {a:g} → {b:g}, entonces {c:g} → [b]{x:,.2f}[/b]."

    # 4. Calculadora Matemática Segura
    m_calc = re.match(r"^(?:calcula|calcular|cuanto es|cuánto es)\s+([0-9+\-*/().\s,xX÷^]+)\??$", low)
    if m_calc:
        try:
            val = _evaluar_aritmetica_segura(m_calc.group(1))
            if val is not None:
                return f"[Núcleo Orion • Calculadora]: [b]{val:,.4f}".rstrip("0").rstrip(".") + "[/b]"
        except Exception:
            pass

    # 5. Conversiones de Unidades (Peso, Distancia, Longitud, Volumen, Temperatura, Datos)
    m_kg = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:kg|kilos|kilogramos)\s*(?:a|en)\s*(?:lb|libras)", low)
    if m_kg:
        v = float(m_kg.group(1).replace(",", "."))
        return f"[Núcleo Orion]: {v:g} kg equivalen a [b]{v * 2.20462:.2f} libras[/b]."

    m_lb = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:lb|libras)\s*(?:a|en)\s*(?:kg|kilos|kilogramos)", low)
    if m_lb:
        v = float(m_lb.group(1).replace(",", "."))
        return f"[Núcleo Orion]: {v:g} libras equivalen a [b]{v / 2.20462:.2f} kg[/b]."

    m_km = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:km|kilometros|kilómetros)\s*(?:a|en)\s*(?:mi|millas)", low)
    if m_km:
        v = float(m_km.group(1).replace(",", "."))
        return f"[Núcleo Orion]: {v:g} km equivalen a [b]{v * 0.621371:.2f} millas[/b]."

    m_mi = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:mi|millas)\s*(?:a|en)\s*(?:km|kilometros|kilómetros)", low)
    if m_mi:
        v = float(m_mi.group(1).replace(",", "."))
        return f"[Núcleo Orion]: {v:g} millas equivalen a [b]{v / 0.621371:.2f} km[/b]."

    m_mt = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:m|mts|metros)\s*(?:a|en)\s*(?:ft|pies)", low)
    if m_mt:
        v = float(m_mt.group(1).replace(",", "."))
        return f"[Núcleo Orion]: {v:g} metros equivalen a [b]{v * 3.28084:.2f} pies[/b]."

    m_ft = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:ft|pies)\s*(?:a|en)\s*(?:m|mts|metros)", low)
    if m_ft:
        v = float(m_ft.group(1).replace(",", "."))
        return f"[Núcleo Orion]: {v:g} pies equivalen a [b]{v / 3.28084:.2f} metros[/b]."

    m_lt = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:l|lts|litros)\s*(?:a|en)\s*(?:gal|galones)", low)
    if m_lt:
        v = float(m_lt.group(1).replace(",", "."))
        return f"[Núcleo Orion]: {v:g} litros equivalen a [b]{v * 0.264172:.2f} galones[/b]."

    m_gal = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:gal|galones)\s*(?:a|en)\s*(?:l|lts|litros)", low)
    if m_gal:
        v = float(m_gal.group(1).replace(",", "."))
        return f"[Núcleo Orion]: {v:g} galones equivalen a [b]{v / 0.264172:.2f} litros[/b]."

    m_cf = re.search(r"(-?\d+(?:[.,]\d+)?)\s*(?:°?c|celsius|centigrados|centígrados)\s*(?:a|en)\s*(?:°?f|fahrenheit)", low)
    if m_cf:
        v = float(m_cf.group(1).replace(",", "."))
        return f"[Núcleo Orion]: {v:g} °C equivalen a [b]{(v * 9 / 5) + 32:.1f} °F[/b]."

    m_fc = re.search(r"(-?\d+(?:[.,]\d+)?)\s*(?:°?f|fahrenheit)\s*(?:a|en)\s*(?:°?c|celsius|centigrados|centígrados)", low)
    if m_fc:
        v = float(m_fc.group(1).replace(",", "."))
        return f"[Núcleo Orion]: {v:g} °F equivalen a [b]{(v - 32) * 5 / 9:.1f} °C[/b]."

    m_mb_gb = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:mb|megas)\s*(?:a|en)\s*(?:gb|gigas)", low)
    if m_mb_gb:
        v = float(m_mb_gb.group(1).replace(",", "."))
        return f"[Núcleo Orion]: {v:g} MB equivalen a [b]{v / 1024:.2f} GB[/b]."

    m_gb_mb = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:gb|gigas)\s*(?:a|en)\s*(?:mb|megas)", low)
    if m_gb_mb:
        v = float(m_gb_mb.group(1).replace(",", "."))
        return f"[Núcleo Orion]: {v:g} GB equivalen a [b]{v * 1024:,.0f} MB[/b]."

    m_tb_gb = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:tb|teras)\s*(?:a|en)\s*(?:gb|gigas)", low)
    if m_tb_gb:
        v = float(m_tb_gb.group(1).replace(",", "."))
        return f"[Núcleo Orion]: {v:g} TB equivalen a [b]{v * 1024:,.0f} GB[/b]."

    # 6. Estado de Almacenamiento y Archivos Activos
    if any(p in low for p in ("espacio libre", "almacenamiento", "estado tecnico", "estado técnico", "memoria disco")):
        try:
            base = ruta_datos(".")
            total, usado, libre = shutil.disk_usage(base)
            archivos = len(os.listdir(base)) if os.path.isdir(base) else 0
            return (
                f"[Núcleo Orion • Almacenamiento]:\n"
                f"• Espacio libre: [b]{libre / (1024**3):.2f} GB[/b] de {total / (1024**3):.1f} GB\n"
                f"• Archivos en bóveda local: [b]{archivos}[/b]"
            )
        except Exception as e:
            return f"[Núcleo Orion]: No se pudo consultar el disco ({e})."

    return None
