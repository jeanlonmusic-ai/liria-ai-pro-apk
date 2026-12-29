import os
import re
import sqlite3
import datetime
import unicodedata
import numpy as np
from rutas_sistema import ruta_datos

DB_PATH = ruta_datos("liria_cerebro_autonomo.db")

def _conectar():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def inicializar_cerebro_local():
    conn = _conectar()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS conocimiento (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            clave TEXT UNIQUE,
            valor TEXT,
            categoria TEXT DEFAULT 'general',
            actualizado TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS episodios_vida (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resumen TEXT,
            emocion TEXT DEFAULT 'neutral',
            importancia INTEGER DEFAULT 1,
            fecha TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS movimientos_caja (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tipo TEXT,
            concepto TEXT,
            monto_usd REAL,
            tasa_bcv REAL,
            fecha TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS catalogo_productos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT UNIQUE,
            precio_usd REAL,
            stock INTEGER DEFAULT 10
        )
    """)
    conn.commit()
    conn.close()

inicializar_cerebro_local()
def _vector_semantico(texto):
    limpio = "".join(
        c for c in unicodedata.normalize("NFD", str(texto or "").lower())
        if unicodedata.category(c) != "Mn"
    )
    limpio = re.sub(r"[^a-z0-9ñ\s]", " ", limpio)
    palabras = [w for w in limpio.split() if len(w) >= 2]
    dim = 192
    vec = np.zeros(dim, dtype=np.float32)

    for w in palabras:
        idx_w = sum(ord(ch) * (i + 1) for i, ch in enumerate(w)) % dim
        vec[idx_w] += 1.6
        padded = f"<{w}>"
        for i in range(len(padded) - 2):
            tri = padded[i:i + 3]
            idx_t = (ord(tri[0]) * 31 + ord(tri[1]) * 17 + ord(tri[2]) * 13) % dim
            vec[idx_t] += 1.0

    norm = float(np.linalg.norm(vec))
    return (vec / norm) if norm > 1e-6 else vec

def guardar_conocimiento(clave, valor, categoria="general"):
    clave_limpia = str(clave or "").strip().lower()
    val_limpio = str(valor or "").strip()
    if not clave_limpia or not val_limpio:
        return False
    ahora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    conn = _conectar()
    conn.execute(
        "INSERT OR REPLACE INTO conocimiento (clave, valor, categoria, actualizado) VALUES (?, ?, ?, ?)",
        (clave_limpia, val_limpio, categoria, ahora),
    )
    conn.commit()
    conn.close()
    return True

def guardar_episodio(resumen, emocion="cercana", importancia=1):
    txt = str(resumen or "").strip()
    if len(txt) < 6:
        return
    ahora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    conn = _conectar()
    conn.execute(
        "INSERT INTO episodios_vida (resumen, emocion, importancia, fecha) VALUES (?, ?, ?, ?)",
        (txt[:240], emocion, int(importancia), ahora),
    )
    conn.execute("DELETE FROM episodios_vida WHERE id NOT IN (SELECT id FROM episodios_vida ORDER BY id DESC LIMIT 120)")
    conn.commit()
    conn.close()

def recordar_episodios(consulta="", limite=4):
    conn = _conectar()
    filas = conn.execute("SELECT resumen, emocion, fecha FROM episodios_vida ORDER BY id DESC LIMIT 40").fetchall()
    conn.close()
    if not filas:
        return []
    if not consulta:
        return [dict(f) for f in filas[:limite]]

    vq = _vector_semantico(consulta)
    puntuados = []
    for f in filas:
        sim = float(np.dot(vq, _vector_semantico(f["resumen"])))
        puntuados.append((sim, dict(f)))
    puntuados.sort(key=lambda x: x[0], reverse=True)
    return [item for sim, item in puntuados[:limite] if sim >= 0.28]
def buscar_conocimiento(consulta):
    q = str(consulta or "").strip().lower()
    if not q:
        return None
    conn = _conectar()
    filas = conn.execute("SELECT clave, valor FROM conocimiento").fetchall()
    conn.close()
    if not filas:
        return None

    for f in filas:
        if f["clave"] == q or f["clave"] in q or q in f["clave"]:
            return f["valor"]

    vq = _vector_semantico(q)
    mejor_sim = 0.0
    mejor_val = None
    for f in filas:
        texto_reg = f"{f['clave']} {f['valor']}"
        sim = float(np.dot(vq, _vector_semantico(texto_reg)))
        if sim > mejor_sim:
            mejor_sim = sim
            mejor_val = f["valor"]

    if mejor_sim >= 0.42:
        return mejor_val
    return None

def listar_conocimientos(limite=25):
    conn = _conectar()
    filas = conn.execute(
        "SELECT id, clave, valor, categoria, actualizado FROM conocimiento ORDER BY id DESC LIMIT ?",
        (limite,),
    ).fetchall()
    conn.close()
    return [dict(f) for f in filas]

def eliminar_conocimiento(id_reg):
    conn = _conectar()
    conn.execute("DELETE FROM conocimiento WHERE id = ?", (id_reg,))
    conn.commit()
    conn.close()

def obtener_tasa_bcv_local():
    tasa = 0.0
    try:
        from datos_pago import obtener_tasa_bcv_segura
        tasa = float(obtener_tasa_bcv_segura() or 0.0)
    except Exception:
        tasa = 0.0

    if tasa > 0:
        guardar_conocimiento("tasa_bcv_cache", str(tasa), categoria="finanzas")
        return tasa

    cache = buscar_conocimiento("tasa_bcv_cache")
    try:
        return float(cache) if cache else 0.0
    except Exception:
        return 0.0

def registrar_movimiento_caja(tipo, concepto, monto_usd):
    tasa = obtener_tasa_bcv_local()
    ahora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    conn = _conectar()
    conn.execute(
        "INSERT INTO movimientos_caja (tipo, concepto, monto_usd, tasa_bcv, fecha) VALUES (?, ?, ?, ?, ?)",
        (tipo.upper(), concepto.strip() or "Operación", float(monto_usd), tasa, ahora),
    )
    conn.commit()
    conn.close()
    return tasa
def resumen_caja_hoy():
    hoy = datetime.datetime.now().strftime("%Y-%m-%d")
    conn = _conectar()
    filas = conn.execute(
        "SELECT tipo, monto_usd FROM movimientos_caja WHERE fecha LIKE ?",
        (f"{hoy}%",),
    ).fetchall()
    conn.close()

    ventas = sum(f["monto_usd"] for f in filas if f["tipo"] == "VENTA")
    gastos = sum(f["monto_usd"] for f in filas if f["tipo"] == "GASTO")
    balance = ventas - gastos
    tasa = obtener_tasa_bcv_local()
    return {
        "ventas_usd": ventas,
        "gastos_usd": gastos,
        "balance_usd": balance,
        "balance_bs": balance * tasa if tasa > 0 else 0.0,
        "tasa_bcv": tasa,
        "operaciones": len(filas),
    }

def listar_movimientos_recientes(limite=15):
    conn = _conectar()
    filas = conn.execute(
        "SELECT id, tipo, concepto, monto_usd, tasa_bcv, fecha FROM movimientos_caja ORDER BY id DESC LIMIT ?",
        (limite,),
    ).fetchall()
    conn.close()
    return [dict(f) for f in filas]

def guardar_producto_local(nombre, precio_usd, stock=10):
    conn = _conectar()
    conn.execute(
        "INSERT OR REPLACE INTO catalogo_productos (nombre, precio_usd, stock) VALUES (?, ?, ?)",
        (nombre.strip().title(), float(precio_usd), int(stock)),
    )
    conn.commit()
    conn.close()

def listar_productos_local():
    conn = _conectar()
    filas = conn.execute("SELECT id, nombre, precio_usd, stock FROM catalogo_productos ORDER BY nombre ASC").fetchall()
    conn.close()
    return [dict(f) for f in filas]

def procesar_memoria_autonoma(texto):
    t = texto.strip()
    low = t.lower()

    if low.startswith(("aprende que ", "recuerda que ", "memoriza que ")):
        contenido = t.split(" ", 2)[2].strip()
        if "=" in contenido:
            k, v = contenido.split("=", 1)
        elif " es " in contenido.lower():
            partes = contenido.split(" es ", 1)
            k, v = partes[0], partes[1]
        elif " cuesta " in contenido.lower():
            partes = contenido.split(" cuesta ", 1)
            k, v = partes[0], f"Cuesta {partes[1]}"
        else:
            k, v = contenido[:40], contenido
        guardar_conocimiento(k, v, categoria="aprendido")
        guardar_episodio(f"Aprendí que {k.strip()}: {v.strip()}", emocion="curiosa", importancia=2)
        return f"Memorizado en mi hipocampo semántico: '{k.strip()}' -> '{v.strip()}'."

    if low in ("que sabes", "qué sabes", "ver memoria", "memoria autonoma", "mis recuerdos"):
        items = listar_conocimientos(10)
        episodios = recordar_episodios(limite=4)
        if not items and not episodios:
            return "Mi memoria semántica está lista. Dime 'Recuerda que...' para enseñarme lo que quieras."
        partes = []
        if items:
            partes.append("CONOCIMIENTOS:\n" + "\n".join(f"• {it['clave']}: {it['valor']}" for it in items))
        if episodios:
            partes.append("VIVENCIAS RECIENTES:\n" + "\n".join(f"• [{ep['fecha']}] {ep['resumen']}" for ep in episodios))
        return "\n\n".join(partes)

    hallado = buscar_conocimiento(t)
    if hallado and not low.startswith(("crea", "genera", "registra", "venta", "gasto", "abre", "busca", "investiga")):
        return f"Según lo que recuerdo: {hallado}"

    return None
