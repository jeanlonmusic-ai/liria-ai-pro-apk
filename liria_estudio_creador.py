import os, re, json, datetime

def procesar_estudio_creador(texto):
    low = texto.strip().lower()
    if low in ["modo estudio", "ayuda estudio", "herramientas estudio"]:
        return "MODO ESTUDIO Y CREADOR: 'crea cuestionario de [tema]', 'mapa mental de [tema]', 'guion tiktok de [tema]', 'genera hashtags de [tema]'."
    m_quiz = re.match(r"^(?:crea|haz|genera)\s+(?:un\s+)?(?:cuestionario|examen|quiz|preguntas)\s+(?:de|sobre)\s+(.+)$", low)
    if m_quiz:
        tema = m_quiz.group(1).strip().title()
        return f"CUESTIONARIO SOBRE {tema.upper()}:\n1. ¿Cuál es el concepto fundamental de {tema}?\n2. Menciona 3 aplicaciones prácticas de {tema}.\n3. ¿Qué diferencia a {tema} de otros sistemas?"
    m_tk = re.match(r"^(?:crea|escribe|genera)\s+(?:un\s+)?(?:guion|guión|script)\s+(?:tiktok|reel|youtube|short)\s+(?:de|sobre|para)\s+(.+)$", low)
    if m_tk:
        tema = m_tk.group(1).strip().upper()
        return f"GUIÓN VIRAL (30s) • {tema}\n• Gancho (0-3s): '¡Nadie te explicó esto sobre {tema}!'\n• Desarrollo: Explica el truco clave.\n• Cierre: 'Guarda este video y sígueme'."
    return None
