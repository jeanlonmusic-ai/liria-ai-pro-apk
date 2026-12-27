import os
import hmac
import hashlib
from rutas_sistema import ruta_datos, registrar_error_silencioso

_SAL_BOVEDA = "LIRIA_AI_1000X_PRO_JEANLONMUSIC_2026"

def activar_watchdog_global():
    try:
        ruta_boveda = ruta_datos("boveda_segura")
        os.makedirs(ruta_boveda, exist_ok=True)
        return True
    except Exception as e:
        registrar_error_silencioso("activar_watchdog_global", e)
        return False

def cifrar_dato(texto):
    contenido = f"{_SAL_BOVEDA}:{str(texto or '').strip()}"
    return hashlib.sha256(contenido.encode("utf-8")).hexdigest()

def verificar_dato_cifrado(texto_plano, hash_guardado):
    if not texto_plano or not hash_guardado:
        return False
    calculado = cifrar_dato(texto_plano)
    return hmac.compare_digest(calculado, str(hash_guardado))
