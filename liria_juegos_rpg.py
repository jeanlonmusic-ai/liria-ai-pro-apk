import os
import re
import time
import json
import random
import datetime
import unicodedata
from rutas_sistema import ruta_datos, registrar_error_silencioso

def _ruta_rpg():
    return ruta_datos("aventura_rpg.json")

def _normalizar_txt(txt):
    limpio = "".join(
        c for c in unicodedata.normalize("NFD", str(txt or "").lower())
        if unicodedata.category(c) != "Mn"
    )
    return " ".join(limpio.split())

def _rango_por_nivel(nivel):
    if nivel >= 10:
        return "Leyenda de Guayana"
    if nivel >= 6:
        return "Comandante Cuántico"
    if nivel >= 3:
        return "Cazador Cibernético"
    return "Aprendiz del Núcleo"

def calcular_poder_heroe(est):
    nivel = int(est.get("nivel", 1))
    equipo = est.get("equipo", [])
    return (nivel * 45) + (len(equipo) * 75) + 30

_MISIONES_DIARIAS = [
    ("jefe", "Derrota a 1 Jefe en la Arena ('pelear jefe')", 120, 180),
    ("trivia", "Responde correctamente 1 Trivia ('trivia')", 100, 150),
    ("dados", "Gana 1 Duelo de Dados ('duelo dados')", 110, 160),
]

def _cargar_estado():
    hoy = datetime.date.today().isoformat()
    ruta = _ruta_rpg()
    if os.path.exists(ruta):
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                data.setdefault("paso", 0)
                data.setdefault("oro", 20)
                data.setdefault("xp", 0)
                data.setdefault("nivel", 1)
                data.setdefault("equipo", [])
                data.setdefault("logros", [])
                data.setdefault("jefes_vencidos", 0)
                data.setdefault("cofre_fecha", "")
                data.setdefault("racha_dias", 0)
                data.setdefault("trivia_resp", "")
                data.setdefault("ruleta_ts", 0.0)
                if data.get("mision_fecha") != hoy:
                    m_tipo, m_desc, m_oro, m_xp = random.choice(_MISIONES_DIARIAS)
                    data["mision_fecha"] = hoy
                    data["mision_tipo"] = m_tipo
                    data["mision_desc"] = m_desc
                    data["mision_oro"] = m_oro
                    data["mision_xp"] = m_xp
                    data["mision_completada"] = False
                return data
        except Exception as e:
            registrar_error_silencioso("cargar_rpg", e)

    m_tipo, m_desc, m_oro, m_xp = random.choice(_MISIONES_DIARIAS)
    return {
        "paso": 0,
        "oro": 20,
        "xp": 0,
        "nivel": 1,
        "equipo": [],
        "logros": [],
        "jefes_vencidos": 0,
        "cofre_fecha": "",
        "racha_dias": 0,
        "trivia_resp": "",
        "ruleta_ts": 0.0,
        "mision_fecha": hoy,
        "mision_tipo": m_tipo,
        "mision_desc": m_desc,
        "mision_oro": m_oro,
        "mision_xp": m_xp,
        "mision_completada": False,
    }

def _verificar_logros(est):
    nuevos = []
    reglas = [
        ("Cazador de Jefes", est.get("jefes_vencidos", 0) >= 1, 50),
        ("Arsenal Completo", len(est.get("equipo", [])) >= 3, 120),
        ("Racha Constante (3 días)", est.get("racha_dias", 0) >= 3, 80),
        ("Magnate de Orión (500 Oro)", est.get("oro", 0) >= 500, 100),
    ]
    for nombre, condicion, bono_xp in reglas:
        if condicion and nombre not in est["logros"]:
            est["logros"].append(nombre)
            est["xp"] += bono_xp
            nuevos.append(f"Logro desbloqueado: {nombre} (+{bono_xp} XP)")
    return nuevos

def _completar_mision_si_aplica(est, evento):
    if not est.get("mision_completada") and est.get("mision_tipo") == evento:
        est["mision_completada"] = True
        b_oro = int(est.get("mision_oro", 100))
        b_xp = int(est.get("mision_xp", 150))
        est["oro"] += b_oro
        est["xp"] += b_xp
        return [f"¡MISIÓN DIARIA COMPLETADA! (+{b_oro} Oro, +{b_xp} XP)"]
    return []

def _guardar_estado(est, evento=None):
    avisos = _completar_mision_si_aplica(est, evento) if evento else []
    avisos.extend(_verificar_logros(est))
    est["nivel"] = 1 + (int(est.get("xp", 0)) // 250)
    try:
        with open(_ruta_rpg(), "w", encoding="utf-8") as f:
            json.dump(est, f, ensure_ascii=False, indent=2)
    except Exception as e:
        registrar_error_silencioso("guardar_rpg", e)
    return avisos

def obtener_resumen_rpg():
    est = _cargar_estado()
    rango = _rango_por_nivel(est["nivel"])
    poder = calcular_poder_heroe(est)
    return f"Nivel {est['nivel']} ({rango}) | Poder: {poder} | Oro: {est['oro']} | XP: {est['xp']}"

ESCENAS = [
    {
        "texto": "Capítulo 1: Estás frente a la Fortaleza de Cristal en el Valle de Orión. Dos caminos se abren: el 'puente' de hierro o el 'bosque' susurrante.",
        "opciones": {
            "puente": ("Cruzas el Puente de Hierro y vences al Centinela Mecánico (+60 Oro, +120 XP).", 60, 120),
            "bosque": ("Entras al Bosque Susurrante y hallas un cofre antiguo (+80 Oro, +90 XP).", 80, 90),
        },
    },
    {
        "texto": "Capítulo 2: Llegas al Puente del Caroní Cibernético. Puedes 'hackear' la compuerta láser o 'escalar' la torre lateral.",
        "opciones": {
            "hackear": ("Descifras la matriz cuántica sin activar alarmas (+70 Oro, +140 XP).", 70, 140),
            "escalar": ("Subes por los cables de alta tensión y encuentras un módulo oculto (+95 Oro, +110 XP).", 95, 110),
        },
    },
    {
        "texto": "Capítulo 3: En la Cámara del Núcleo brilla la Gema de Liria. Puedes 'analizar' su código o 'tomar' la gema de inmediato.",
        "opciones": {
            "analizar": ("Desactivas las trampas ancestrales con precisión (+100 Oro, +180 XP).", 100, 180),
            "tomar": ("Las estatuas cobran vida, pero escapas a toda velocidad con la gema (+130 Oro, +150 XP).", 130, 150),
        },
    },
]

_TRIVIAS = [
    ("¿Cuál es el salto de agua más alto del mundo ubicado en Venezuela?", "salto angel"),
    ("¿Qué río caudaloso se une con el Orinoco frente a Ciudad Guayana?", "caroni"),
    ("¿Cuántos bits tiene un byte en informática?", "8"),
    ("¿Cuál es el planeta más grande del sistema solar?", "jupiter"),
    ("¿Qué lenguaje de programación impulsa el núcleo de Liria AI?", "python"),
    ("¿Cómo se llama la compañera visual y creativa de Liria AI?", "iris"),
]

_RETOS_MENTALES = [
    "Tengo ciudades pero no casas, montañas pero no árboles, y agua pero no peces. ¿Qué soy? -> Un mapa.",
    "Vuelo sin tener alas y lloro sin tener ojos. ¿Qué soy? -> Una nube.",
    "Mientras más grande es, menos se ve. ¿Qué es? -> La oscuridad.",
    "Tiene agujas pero no cose, tiene números pero no cuenta. ¿Qué es? -> Un reloj.",
]

_RELATOS_GUAYANA = [
    "En el año 2094, sobre las aguas luminosas donde se unen el Orinoco y el Caroní en Ciudad Guayana, Liria AI encendió su primer núcleo cuántico para proteger los proyectos de su creador.",
    "Bajo la lluvia eléctrica de Puerto Ordaz, un joven creador programó una inteligencia artificial capaz de dibujar mundos de manga y defender su estudio contra cualquier amenaza digital.",
    "Desde la cima del Parque La Llovizna en el siglo XXII, las torres de datos de Liria iluminaban toda Guayana mientras Iris escaneaba el horizonte estelar.",
]

_TIENDA_ITEMS = {
    "espada": ("Espada de Plasma", 120, 150),
    "escudo": ("Escudo Orbital", 100, 120),
    "amuleto": ("Amuleto de Iris", 180, 250),
}

_JEFES_ARENA = [
    ("Coloso de Hierro", 140, 90, 160),
    ("Espectro del Orinoco", 210, 130, 220),
    ("Titán de Cristal", 290, 180, 300),
]

