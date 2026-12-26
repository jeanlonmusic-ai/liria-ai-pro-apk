import re, difflib

COMANDOS_MAESTROS = {
    "panel negocio": "ver el Dashboard Ejecutivo",
    "corte de caja": "consultar resumen de ventas y gastos",
    "ver inventario": "revisar inventario en USD y Bs",
    "ver fiados": "revisar cuentas por cobrar",
    "crea tienda web": "generar catálogo HTML con WhatsApp",
    "modo estudio": "herramientas académicas",
    "jugar rol": "aventura D&D con Liria",
    "respaldar datos": "guardar copia de seguridad"
}

def consultar_red_aether(texto):
    low = texto.lower().strip()
    if any(p in low for p in ["tu creador", "quien te creo", "su creador"]):
        return "[Aether]: Mi creador es Jean Loundry Terán Malavé, desde Puerto Ordaz, Venezuela."
    if 4 <= len(low) <= 45:
        coinc = difflib.get_close_matches(low, list(COMANDOS_MAESTROS.keys()), n=1, cutoff=0.62)
        if coinc:
            return f"[Núcleo Aether]: Quizás quisiste decir **{coinc[0]}** ({COMANDOS_MAESTROS[coinc[0]]})."
    if any(p in low for p in ["como puedo", "quiero empezar", "plan para", "estrategia para"]):
        return "[Núcleo Estratégico Aether]: 1) Define tu meta en números. 2) Ejecuta la acción mínima hoy. 3) Registra y ajusta en Liria."
    return None
