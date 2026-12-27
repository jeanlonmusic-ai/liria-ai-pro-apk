import re
import time
import urllib.parse
import webbrowser
from rutas_sistema import registrar_error_silencioso

try:
    import wikipedia
    wikipedia.set_lang("es")
    wikipedia.set_user_agent("LiriaAI/2.0 (Android; Mobile)")
    _WIKI_OK = True
except Exception as e:
    registrar_error_silencioso("IMPORT:wikipedia", e)
    _WIKI_OK = False

def _limpiar_resumen(texto):
    limpio = re.sub(r"\[\d+\]", "", str(texto or ""))
    limpio = re.sub(r"\s+", " ", limpio).strip()
    return limpio[:450]

def buscar_en_google(consulta, abrir_navegador=False):
    limpia = re.sub(
        r"^(?:liria\s+|oye\s+|por favor\s+)?(?:busca\s+en\s+google|buscar\s+en\s+google|googlea|busca|buscar|investiga\s+en\s+google|investiga|consulta\s+en\s+google)\s+(?:sobre\s+|acerca\s+de\s+|que\s+es\s+|qué\s+es\s+)?",
        "",
        str(consulta or "").strip(),
        flags=re.IGNORECASE,
    ).strip("¿?¡!. ")

    if not limpia:
        return "Dime qué quieres que busque."

    url_google = "https://google.com" + urllib.parse.quote(limpia)

    if abrir_navegador or not _WIKI_OK:
        try:
            webbrowser.open(url_google)
            return f"Abriendo los resultados de {limpia} en Google."
        except Exception as e:
            registrar_error_silencioso("buscador_webbrowser", e)
            return f"No pude abrir el navegador para buscar {limpia}."

    ultimo_error = ""
    for _ in range(2):
        try:
            resultados = wikipedia.search(limpia, results=2)
            if resultados:
                resumen = wikipedia.summary(resultados[0], sentences=2, auto_suggest=False)
                resumen_limpio = _limpiar_resumen(resumen)
                if len(resumen_limpio) > 30:
                    return f"Esto encontré sobre {limpia}: {resumen_limpio}"
        except wikipedia.exceptions.DisambiguationError as e:
            if e.options:
                try:
                    resumen = wikipedia.summary(e.options[0], sentences=2, auto_suggest=False)
                    resumen_limpio = _limpiar_resumen(resumen)
                    if len(resumen_limpio) > 30:
                        return f"Esto encontré sobre {e.options[0]}: {resumen_limpio}"
                except Exception as err_d:
                    ultimo_error = str(err_d)
        except Exception as err:
            ultimo_error = str(err)
            time.sleep(0.6)

    registrar_error_silencioso("buscar_en_google", ultimo_error)
    return f"No pude obtener información en línea sobre {limpia} ahora mismo. Verifica tu conexión a internet."
