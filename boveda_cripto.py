import os, hashlib

def activar_watchdog_global():
    os.makedirs("boveda_segura", exist_ok=True)
    return True

def cifrar_dato(texto):
    return hashlib.sha256(str(texto).encode("utf-8")).hexdigest()
