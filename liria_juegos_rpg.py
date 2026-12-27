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

def _pie_avisos(avisos):
    return ("\n" + "\n".join(avisos)) if avisos else ""

def procesar_juegos_rpg(texto):
    limpio = str(texto or "").strip()
    if not limpio:
        return None
    low = _normalizar_txt(limpio)
    est = _cargar_estado()

    if any(p in low for p in ("ayuda juegos", "comandos rpg", "menu juegos", "que juegos tienes")):
        m_estado = "Completada" if est.get("mision_completada") else est.get("mision_desc", "")
        return (
            "CENTRO DE JUEGOS LIRIA RPG:\n"
            f"• Misión de Hoy: {m_estado}\n"
            "• 'inicia aventura' -> Historia interactiva por capítulos\n"
            "• 'pelear jefe' -> Combate contra jefes usando tu equipo\n"
            "• 'tienda rpg' -> Compra Espada, Escudo o Amuleto\n"
            "• 'duelo dados' o 'jugar piedra' / 'papel' / 'tijera'\n"
            "• 'girar ruleta' | 'cofre diario' | 'trivia' | 'reto mental'\n"
            "• 'mi perfil rpg' -> Consulta tu nivel, poder, equipo y logros"
        )

    resp_esperada = _normalizar_txt(est.get("trivia_resp", ""))
    if resp_esperada:
        if "pista" in low:
            return f"PISTA TRIVIA: Empieza por '{resp_esperada[0].upper()}' y tiene {len(resp_esperada)} caracteres."
        if resp_esperada in low:
            est["trivia_resp"] = ""
            est["oro"] += 45
            est["xp"] += 90
            avisos = _guardar_estado(est, evento="trivia")
            rango = _rango_por_nivel(est["nivel"])
            return f"¡CORRECTO! Ganaste +45 Oro y +90 XP.\nTotal: {est['oro']} Oro | Nivel {est['nivel']} ({rango}).{_pie_avisos(avisos)}"

    if any(p in low for p in ("inicia aventura", "jugar rol", "aventura rpg", "nuevo juego")):
        est["paso"] = 0
        est["oro"] = max(20, est.get("oro", 20))
        _guardar_estado(est)
        return (
            f"AVENTURA RPG INICIADA (Nivel {est['nivel']} | Oro: {est['oro']} | XP: {est['xp']})\n"
            f"{ESCENAS[0]['texto']}\n"
            "Escribe una de las palabras clave en comillas para avanzar."
        )

    paso = int(est.get("paso", 0))
    if 0 <= paso < len(ESCENAS):
        for clave, (desenlace, d_oro, d_xp) in ESCENAS[paso]["opciones"].items():
            if clave in low:
                est["paso"] = paso + 1
                est["oro"] += d_oro
                est["xp"] += d_xp
                avisos = _guardar_estado(est)
                if est["paso"] < len(ESCENAS):
                    sig = f"{ESCENAS[est['paso']]['texto']}\n(Elige tu siguiente acción)"
                else:
                    rango = _rango_por_nivel(est["nivel"])
                    sig = (
                        f"¡MISIÓN COMPLETADA! Nivel {est['nivel']} ({rango}) | Oro: {est['oro']} | XP: {est['xp']}.\n"
                        "Escribe 'inicia aventura', 'tienda rpg' o 'pelear jefe' para seguir."
                    )
                return f"{desenlace}\n\n{sig}{_pie_avisos(avisos)}"

    if any(p in low for p in ("pelear jefe", "batalla boss", "arena rpg", "retar jefe")):
        jefe_nom, poder_req, rew_oro, rew_xp = random.choice(_JEFES_ARENA)
        poder_jugador = calcular_poder_heroe(est) + random.randint(0, 65)
        if poder_jugador >= poder_req:
            est["oro"] += rew_oro
            est["xp"] += rew_xp
            est["jefes_vencidos"] = est.get("jefes_vencidos", 0) + 1
            avisos = _guardar_estado(est, evento="jefe")
            return (
                f"¡VICTORIA EN LA ARENA! Derrotaste a {jefe_nom} (Tu poder: {poder_jugador} vs {poder_req}).\n"
                f"Botín: +{rew_oro} Oro y +{rew_xp} XP | Total: {est['oro']} Oro.{_pie_avisos(avisos)}"
            )
        return (
            f"Combate cerrado contra {jefe_nom} (Tu poder: {poder_jugador} vs {poder_req}).\n"
            "Sube de nivel o compra equipo en 'tienda rpg' para vencerlo."
        )

    for jugada in ("piedra", "papel", "tijera"):
        if f"jugar {jugada}" in low or low == jugada:
            cpu = random.choice(("piedra", "papel", "tijera"))
            gana = (jugada == "piedra" and cpu == "tijera") or (jugada == "papel" and cpu == "piedra") or (jugada == "tijera" and cpu == "papel")
            if jugada == cpu:
                return f"PPT CUÁNTICO: Elegiste {jugada.upper()} y Liria eligió {cpu.upper()}. ¡Empate!"
            if gana:
                est["oro"] += 20
                est["xp"] += 35
                avisos = _guardar_estado(est)
                return f"PPT CUÁNTICO: {jugada.upper()} vence a {cpu.upper()}. ¡Ganaste +20 Oro y +35 XP! (Total: {est['oro']} Oro).{_pie_avisos(avisos)}"
            return f"PPT CUÁNTICO: {cpu.upper()} vence a {jugada.upper()}. ¡Inténtalo de nuevo!"

    if "duelo dados" in low or ("apostar" in low and "dados" in low):
        m_ap = re.search(r"(\d+)", low)
        apuesta = max(10, min(200, int(m_ap.group(1)))) if m_ap else 25
        if est["oro"] < apuesta:
            return f"Necesitas al menos {apuesta} Oro para este duelo (tienes {est['oro']})."
        tuyo = random.randint(1, 6) + random.randint(1, 6)
        liria_d = random.randint(1, 6) + random.randint(1, 6)
        if tuyo > liria_d:
            est["oro"] += apuesta
            est["xp"] += 35
            avisos = _guardar_estado(est, evento="dados")
            return f"DUELO DE DADOS: Sacaste {tuyo} vs Liria {liria_d}. ¡GANASTE +{apuesta} Oro! (Total: {est['oro']}).{_pie_avisos(avisos)}"
        if tuyo < liria_d:
            est["oro"] -= apuesta
            _guardar_estado(est)
            return f"DUELO DE DADOS: Sacaste {tuyo} vs Liria {liria_d}. Liria gana esta ronda (-{apuesta} Oro | Total: {est['oro']})."
        return f"DUELO DE DADOS: Empate técnico ({tuyo} a {liria_d}). Conservas tus {est['oro']} Oro."
    if any(p in low for p in ("tienda rpg", "ver tienda", "mercado rpg")):
        inv = ", ".join(est["equipo"]) if est["equipo"] else "Ninguno aún"
        return (
            f"TIENDA RPG (Tu Oro: {est['oro']}):\n"
            "• 'comprar espada' -> Espada de Plasma (120 Oro | +150 XP)\n"
            "• 'comprar escudo' -> Escudo Orbital (100 Oro | +120 XP)\n"
            "• 'comprar amuleto' -> Amuleto de Iris (180 Oro | +250 XP)\n"
            f"Tu equipo actual: {inv}"
        )

    for clave_it, (nombre_it, costo, bono_xp) in _TIENDA_ITEMS.items():
        if f"comprar {clave_it}" in low:
            if nombre_it in est["equipo"]:
                return f"Ya tienes equipado: {nombre_it}."
            if est["oro"] < costo:
                return f"Oro insuficiente para {nombre_it} (cuesta {costo} Oro y tienes {est['oro']})."
            est["oro"] -= costo
            est["xp"] += bono_xp
            est["equipo"].append(nombre_it)
            avisos = _guardar_estado(est)
            return f"¡EQUIPADO: {nombre_it}! (+{bono_xp} XP). Oro restante: {est['oro']} | Nivel {est['nivel']}.{_pie_avisos(avisos)}"

    if any(p in low for p in ("girar ruleta", "ruleta", "suerte")):
        ahora = time.time()
        restante = int(15 - (ahora - float(est.get("ruleta_ts", 0.0))))
        if restante > 0:
            return f"La Ruleta Cuántica está recargando energía. Espera {restante}s para volver a girar."
        est["ruleta_ts"] = ahora
        premios = [
            ("¡PREMIO MAYOR! +150 Oro y +200 XP", 150, 200),
            ("¡Cofre de Cristal! +80 Oro y +100 XP", 80, 100),
            ("¡Impulso de Energía! +45 Oro y +120 XP", 45, 120),
            ("¡Moneda de Bronce! +25 Oro y +50 XP", 25, 50),
        ]
        msg, p_oro, p_xp = random.choice(premios)
        est["oro"] += p_oro
        est["xp"] += p_xp
        avisos = _guardar_estado(est)
        return f"RULETA LIRIA: {msg}\nAcumulado: {est['oro']} Oro | {est['xp']} XP (Nivel {est['nivel']}).{_pie_avisos(avisos)}"

    if any(p in low for p in ("cofre diario", "abrir cofre", "recompensa diaria")):
        hoy_dt = datetime.date.today()
        hoy = hoy_dt.isoformat()
        ayer = (hoy_dt - datetime.timedelta(days=1)).isoformat()
        if est.get("cofre_fecha") == hoy:
            return f"Ya abriste tu Cofre Diario hoy ({hoy}). Racha: {est['racha_dias']} días | {est['oro']} Oro."
        est["racha_dias"] = (est.get("racha_dias", 0) + 1) if est.get("cofre_fecha") == ayer else 1
        est["cofre_fecha"] = hoy
        bono_oro = 100 + min(140, (est["racha_dias"] - 1) * 20)
        est["oro"] += bono_oro
        est["xp"] += 150
        avisos = _guardar_estado(est)
        return f"¡COFRE DIARIO ABIERTO! (Racha: {est['racha_dias']} días) +{bono_oro} Oro y +150 XP.\nTotal: {est['oro']} Oro | Nivel {est['nivel']}.{_pie_avisos(avisos)}"

    if any(p in low for p in ("trivia", "pregunta juego", "quiz")):
        preg, resp = random.choice(_TRIVIAS)
        est["trivia_resp"] = resp
        _guardar_estado(est)
        return f"TRIVIA RELÁMPAGO (+45 Oro): {preg}\n(Escribe tu respuesta en el chat o pide 'pista trivia')"

    if any(p in low for p in ("reto mental", "acertijo", "adivinanza")):
        return f"RETO MENTAL: {random.choice(_RETOS_MENTALES)}"

    if any(p in low for p in ("cuentame una historia", "relato corto", "cuenta una historia")):
        return random.choice(_RELATOS_GUAYANA)

    if any(p in low for p in ("mi perfil rpg", "estado rpg", "nivel rpg", "mis logros")):
        rango = _rango_por_nivel(est["nivel"])
        poder = calcular_poder_heroe(est)
        inv = ", ".join(est["equipo"]) if est["equipo"] else "Sin equipo"
        lgs = ", ".join(est["logros"]) if est["logros"] else "Ninguno aún"
        m_estado = "Completada" if est.get("mision_completada") else est.get("mision_desc", "")
        return (
            f"PERFIL RPG: Nivel {est['nivel']} ({rango}) | Poder: {poder} | Oro: {est['oro']} | XP: {est['xp']}\n"
            f"• Misión Diaria: {m_estado}\n"
            f"• Equipo: {inv}\n"
            f"• Logros: {lgs}"
        )

    return None
