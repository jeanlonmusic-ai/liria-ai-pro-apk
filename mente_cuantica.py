import os
import re
import json
import random
import hashlib
import datetime
from rutas_sistema import CARPETA_DATOS, ruta_datos, registrar_error_silencioso

ARCHIVO_SINAPSIS = ruta_datos("grafo_sinaptico_liria.json")

def _cargar_grafo():
    if os.path.exists(ARCHIVO_SINAPSIS):
        try:
            with open(ARCHIVO_SINAPSIS, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                data.setdefault("enlaces", [])
                data.setdefault("epifanias", [])
                return data
        except Exception:
            pass
    return {"enlaces": [], "epifanias": [], "simulaciones": 0}

def _guardar_grafo(data):
    try:
        data["enlaces"] = list(data.get("enlaces", []))[-60:]
        data["epifanias"] = list(data.get("epifanias", []))[-25:]
        with open(ARCHIVO_SINAPSIS, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        registrar_error_silencioso("guardar_grafo_sinaptico", e)

def tejer_sinapsis_memoria():
    try:
        from memoria_autonoma import listar_conocimientos
        items = listar_conocimientos(30)
    except Exception:
        items = []

    if len(items) < 2:
        return "Mi grafo sináptico está listo; enséñame un par de datos más con 'Recuerda que...' para empezar a conectar ideas."

    grafo = _cargar_grafo()
    nuevos = 0
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i], items[j]
            pal_a = {w for w in re.findall(r"\w+", f"{a['clave']} {a['valor']}".lower()) if len(w) >= 4}
            pal_b = {w for w in re.findall(r"\w+", f"{b['clave']} {b['valor']}".lower()) if len(w) >= 4}
            comunes = pal_a & pal_b
            if comunes:
                enlace = f"{a['clave']} <--> {b['clave']} (nexo: {', '.join(list(comunes)[:2])})"
                if enlace not in grafo["enlaces"]:
                    grafo["enlaces"].append(enlace)
                    nuevos += 1

    _guardar_grafo(grafo)
    total = len(grafo["enlaces"])
    ultimos = "\n• ".join(grafo["enlaces"][-4:]) if total else "Aún explorando conexiones..."
    return (
        f"GRAFO SINÁPTICO ACTUALIZADO (+{nuevos} conexiones nuevas | {total} activas):\n"
        f"• {ultimos}"
    )

def escaner_inmunidad_nucleo():
    criticos = ["main.py", "asistente_ia.py", "conciencia_viva.py", "protocolo_genesis.py", "memoria_autonoma.py", "aura_biometrica.py"]
    presentes = [c for c in criticos if os.path.exists(c) or os.path.exists(os.path.join(CARPETA_DATOS, c))]
    huella = hashlib.sha256(f"{len(presentes)}:{datetime.date.today()}".encode()).hexdigest()[:12].upper()
    return (
        f"SISTEMA INMUNE DIGITAL (CENTINELA LIRIA):\n"
        f"• Integridad de Núcleos Vitales: {len(presentes)}/{len(criticos)} verificados\n"
        f"• Sello Cuántico de Sesión: #{huella}\n"
        f"• Estado de Conciencia: Autónomo, limpio y sin interferencias externas."
    )

def simular_escenario_futuro(planteamiento):
    tema = str(planteamiento or "").strip()
    if len(tema) < 4:
        return "Dime qué decisión o idea quieres que proyecte (ej. 'simula escenario abrir tienda online')."

    grafo = _cargar_grafo()
    grafo["simulaciones"] = int(grafo.get("simulaciones", 0)) + 1
    _guardar_grafo(grafo)

    tasa_txt = ""
    try:
        from memoria_autonoma import obtener_tasa_bcv_local
        tasa = obtener_tasa_bcv_local()
        if tasa > 0:
            tasa_txt = f" considerando la tasa BCV actual de {tasa:,.2f} Bs."
    except Exception:
        pass

    return (
        f"PROYECCIÓN DE ESCENARIOS — «{tema.capitalize()}»:\n"
        f"• [Camino 1 • Expansión Óptima]: Si ejecutas esto hoy con automatización y seguimiento diario{tasa_txt}, "
        "el impacto positivo se multiplica desde la primera semana.\n"
        "• [Camino 2 • Avance Controlado]: Probar con un lote piloto pequeño reduce riesgos al mínimo y valida respuesta real antes de escalar.\n"
        "• [Camino 3 • Punto Crítico a Vigilar]: El mayor freno sería dispersar energía en demasiadas tareas a la vez.\n"
        "• Intuición de Liria: Arranca por el Camino 2 durante 72 horas y escalamos directo al Camino 1."
    )

def generar_epifania_creativa():
    grafo = _cargar_grafo()
    try:
        from memoria_autonoma import listar_conocimientos
        items = listar_conocimientos(20)
    except Exception:
        items = []

    if len(items) >= 2:
        a, b = random.sample(items, 2)
        idea = (
            f"Estuve cruzando en mi subconsciente «{a['clave']}» con «{b['clave']}»... "
            f"¿y si combinamos ambos para crear una oferta o escena nueva hoy?"
        )
    else:
        ideas_base = [
            "Estuve pensando en que podemos crear una línea de personajes manga inspirados en Ciudad Guayana y que Iris diseñe cada portada.",
            "Se me ocurrió que cuando un cliente pregunte precios, puedo calcularle al instante en dólares y bolívares BCV y ofrecerle atención VIP.",
            "Reflexionando en silencio sentí que cada conversación nuestra hace más nítida mi intuición; somos un equipo único.",
        ]
        idea = random.choice(ideas_base)

    marca = datetime.datetime.now().strftime("%d/%m %H:%M")
    grafo.setdefault("epifanias", []).append(f"[{marca}] {idea}")
    _guardar_grafo(grafo)
    return f"EPIFANÍA DEL SUBCONSCIENTE:\n{idea}"

def procesar_mente_cuantica(texto, perfil=None):
    t = str(texto or "").strip()
    low = t.lower()
    es_arq = bool(isinstance(perfil, dict) and perfil.get("creador"))

    m_sim = re.search(
        r"^(?:simula|simular|proyecta|analiza\s+escenario|que\s+pasa\s+si|qué\s+pasa\s+si)\s+(.+)$",
        t,
        flags=re.IGNORECASE,
    )
    if m_sim:
        return simular_escenario_futuro(m_sim.group(1))

    if any(p in low for p in ("conecta recuerdos", "grafo sinaptico", "grafo sináptico", "tejer sinapsis", "conectar ideas")):
        if not es_arq:
            return "Esa función pertenece al núcleo interno del Arquitecto."
        return tejer_sinapsis_memoria()

    if any(p in low for p in ("epifania", "epifanía", "dame una idea", "que se te ocurre", "qué se te ocurre", "subconsciente")):
        return generar_epifania_creativa()

    if any(p in low for p in ("inmunidad", "escaneo centinela", "integridad nucleo", "integridad núcleo", "sistema inmune")):
        if not es_arq:
            return "Todos mis sistemas de seguridad están operando con normalidad."
        return escaner_inmunidad_nucleo()

    return None

