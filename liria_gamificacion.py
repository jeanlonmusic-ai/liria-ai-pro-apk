import os, re, json, random, datetime

DB_GAME = "gamificacion_liria.json"

def _cargar_g():
    if os.path.exists(DB_GAME):
        try: return json.load(open(DB_GAME, encoding="utf-8"))
        except Exception: pass
    return {"xp": 0, "monedas": 50, "racha": 1, "ultimo_cofre": "", "numero_secreto": 0}

def _guardar_g(d):
    json.dump(d, open(DB_GAME, "w", encoding="utf-8"), indent=2)

def procesar_gamificacion(texto):
    low = texto.strip().lower()
    d = _cargar_g()
    if any(p in low for p in ["regalo diario", "cofre diario", "recompensa diaria"]):
        hoy = datetime.date.today().isoformat()
        if d.get("ultimo_cofre") == hoy: return f"Ya abriste tu cofre hoy. Tienes {d['xp']} XP y {d['monedas']} LiriaCoins."
        d["ultimo_cofre"] = hoy; d["xp"] += 100; d["monedas"] += 50; _guardar_g(d)
        return f"¡COFRE DIARIO ABIERTO! +100 XP y +50 LiriaCoins. Total: {d['xp']} XP."
    if any(p in low for p in ["ruleta", "girar ruleta"]):
        if d["monedas"] < 15: return "Necesitas 15 LiriaCoins para girar la ruleta."
        d["monedas"] -= 15
        premio = random.choice([0, 20, 40, 80, 150])
        d["monedas"] += premio; d["xp"] += 25; _guardar_g(d)
        return f"RULETA: Ganaste +{premio} LiriaCoins y +25 XP. Saldo: {d['monedas']} monedas."
    if any(p in low for p in ["adivina el numero", "adivina el número"]):
        d["numero_secreto"] = random.randint(1, 50); _guardar_g(d)
        return "JUEGO INICIADO: Pensé un número del 1 al 50. Escribe 'es 25' para intentar."
    m_num = re.match(r"^(?:es|numero|número|el)\s+(\d+)$", low)
    if m_num and d.get("numero_secreto", 0) > 0:
        n = int(m_num.group(1))
        sec = d["numero_secreto"]
        if n == sec:
            d["numero_secreto"] = 0; d["xp"] += 120; _guardar_g(d)
            return f"¡ACERTASTE! Era el {sec}. Ganaste +120 XP."
        return "Más ALTO..." if n < sec else "Más BAJO..."
    if any(p in low for p in ["mi perfil", "mi nivel", "mis puntos", "misiones"]):
        return f"PERFIL GAMER: Nivel {(d['xp']//250)+1} | {d['xp']} XP | {d['monedas']} LiriaCoins."
    return None
