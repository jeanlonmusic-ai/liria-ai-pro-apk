import os, sqlite3, datetime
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

def guardar_conocimiento(clave, valor, categoria="general"):
    clave_limpia = clave.strip().lower()
    if not clave_limpia or not valor.strip():
        return False
    ahora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    conn = _conectar()
    conn.execute(
        "INSERT OR REPLACE INTO conocimiento (clave, valor, categoria, actualizado) VALUES (?, ?, ?, ?)",
        (clave_limpia, valor.strip(), categoria, ahora),
    )
    conn.commit()
    conn.close()
    return True

def buscar_conocimiento(consulta):
    q = consulta.strip().lower()
    if not q:
        return None
    conn = _conectar()
    filas = conn.execute("SELECT clave, valor FROM conocimiento").fetchall()
    conn.close()
    for f in filas:
        if f["clave"] in q or q in f["clave"]:
            return f["valor"]
    palabras = [p for p in q.split() if len(p) >= 4]
    for f in filas:
        if any(p in f["clave"] for p in palabras):
            return f["valor"]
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
            k, v = contenido[:35], contenido
        guardar_conocimiento(k, v, categoria="aprendido")
        return f"Memorizado de forma autónoma: '{k.strip()}' -> '{v.strip()}'."

    if low in ("que sabes", "qué sabes", "ver memoria", "memoria autonoma"):
        items = listar_conocimientos(10)
        if not items:
            return "Mi memoria autónoma está lista. Dime 'Aprende que...' o usa la pestaña Núcleo."
        listado = "\n".join([f"- {it['clave']}: {it['valor']}" for it in items])
        return f"Conocimientos guardados localmente:\n{listado}"

    hallado = buscar_conocimiento(t)
    if hallado and not low.startswith(("crea", "genera", "registra", "venta", "gasto")):
        return f"Según mi memoria autónoma: {hallado}"

    return None

