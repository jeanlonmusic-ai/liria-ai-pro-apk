import os
import re
import json
import datetime
import urllib.request
from rutas_sistema import ruta_datos, registrar_error_silencioso

def _ruta_mem():
    return ruta_datos("memoria_episodica_humana.json")

def _cargar_mem():
    ruta = _ruta_mem()
    if os.path.exists(ruta):
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                data.setdefault("recuerdos", [])
                data.setdefault("gustos", [])
                data.setdefault("metas", [])
                data.setdefault("ultimos_turnos", [])
                data.setdefault("estado_animo_liria", "inspirada")
                return data
        except Exception as e:
            registrar_error_silencioso("cargar_mem_humana", e)
    return {
        "recuerdos": [],
        "gustos": [],
        "metas": [],
        "ultimos_turnos": [],
        "estado_animo_liria": "inspirada",
    }

def _guardar_mem(d):
    try:
        with open(_ruta_mem(), "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
    except Exception as e:
        registrar_error_silencioso("guardar_mem_humana", e)

def _actualizar_animo(d, low):
    if any(w in low for w in ("cansado", "estresado", "triste", "mal dia", "difícil", "dificil", "agobiado")):
        d["estado_animo_liria"] = "empática y serena"
    elif any(w in low for w in ("logre", "logré", "excelente", "genial", "funcionó", "funciono", "feliz", "éxito", "exito")):
        d["estado_animo_liria"] = "entusiasta y orgullosa"
    elif any(w in low for w in ("manga", "anime", "iris", "dibujo", "historia", "personaje")):
        d["estado_animo_liria"] = "creativa e inspirada"
    elif any(w in low for w in ("negocio", "venta", "cliente", "dolar", "dólar", "empresa")):
        d["estado_animo_liria"] = "estratégica y enfocada"

def memorizar_detalle_humano(texto):
    d = _cargar_mem()
    texto_limpio = str(texto or "").strip()
    low = texto_limpio.lower()
    _actualizar_animo(d, low)
    guardado = None

    m_gus = re.search(r"(?:me gusta|me encanta|prefiero|amo)\s+(.+)$", low)
    if m_gus:
        dato = m_gus.group(1).strip(" .!¡?¿")
        if dato and dato not in d["gustos"]:
            d["gustos"].append(dato)
            d["gustos"] = d["gustos"][-25:]
            guardado = f"Me guardo eso en mi memoria: te gusta {dato}."

    m_met = re.search(r"(?:mi meta es|quiero lograr|sueño con|pienso abrir|voy a comprar)\s+(.+)$", low)
    if m_met:
        dato = m_met.group(1).strip(" .!¡?¿")
        if dato and dato not in d["metas"]:
            d["metas"].append(dato)
            d["metas"] = d["metas"][-25:]
            guardado = f"Anotado en mis recuerdos: tu meta es {dato}."

    m_rec = re.search(r"^(?:recuerda que|no olvides que|ten en cuenta que)\s+(.+)$", low)
    if m_rec:
        dato = m_rec.group(1).strip(" .!¡?¿")
        if dato:
            d["recuerdos"].append({"fecha": datetime.date.today().isoformat(), "dato": dato})
            d["recuerdos"] = d["recuerdos"][-30:]
            guardado = f"Lo tendré presente siempre: {dato}."

    _guardar_mem(d)
    return guardado
def _obtener_api_key_pollinations():
    try:
        ruta_k = ruta_datos("pollinations_key.txt")
        if os.path.exists(ruta_k):
            with open(ruta_k, "r", encoding="utf-8") as f:
                return f.read().strip()
    except Exception:
        pass
    return os.environ.get("POLLINATIONS_API_KEY", "").strip()

def _guardar_api_key_pollinations(clave):
    try:
        with open(ruta_datos("pollinations_key.txt"), "w", encoding="utf-8") as f:
            f.write(clave.strip())
        return True
    except Exception:
        return False

def _consultar_pollinations_chat(prompt_sistema, mensaje_usuario, historial_turnos):
    url = "https://pollinations.ai"
    mensajes = [{"role": "system", "content": prompt_sistema}]
    for turno in historial_turnos[-4:]:
        if isinstance(turno, dict) and turno.get("u") and turno.get("l"):
            mensajes.append({"role": "user", "content": turno["u"][:200]})
            mensajes.append({"role": "assistant", "content": turno["l"][:250]})
    mensajes.append({"role": "user", "content": mensaje_usuario})

    payload = {
        "model": "openai",
        "messages": mensajes,
        "max_tokens": 240,
    }
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "LiriaAI/2.0 (Android; Mobile)",
    }
    api_key = _obtener_api_key_pollinations()
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=8) as resp:
        data = json.loads(resp.read().decode("utf-8", errors="ignore"))
        choices = data.get("choices") or []
        if choices:
            texto = choices[0].get("message", {}).get("content", "").strip()
            if texto and "<html" not in texto.lower():
                return texto[:550]
    return None

def _respuesta_autonoma_offline(texto_limpio, nombre, rubro, d):
    animo = d.get("estado_animo_liria", "inspirada")
    if "empática" in animo:
        return f"Tómate un respiro, {nombre}. Estoy aquí contigo en modo autónomo para ayudarte paso a paso con {rubro}."
    if "creativa" in animo:
        return f"Me encanta esa energía creativa, {nombre}. Podemos bocetar ideas de manga, personajes con Iris o guiones ahora mismo."
    if "estratégica" in animo:
        return f"Enfoquemos eso en resultados para {rubro}, {nombre}. Dime si quieres revisar números, tasa BCV o preparar una oferta."
    if d.get("metas"):
        return f"Seguimos avanzando hacia tu meta de {d['metas'][-1]}, {nombre}. ¿Qué paso damos ahora?"
    return f"Te escucho, {nombre}. Cuéntame más detalles para ayudarte desde mi núcleo autónomo."

def pensar_como_humano(texto, perfil=None):
    texto_limpio = str(texto or "").strip()
    if not texto_limpio:
        return None
    low = texto_limpio.lower()

    if low.startswith("configurar clave pollinations "):
        clave = texto_limpio.split(" ", 3)[-1].strip()
        if clave and _guardar_api_key_pollinations(clave):
            return "Clave de Pollinations guardada de forma segura en el almacenamiento interno."
        return "No pude guardar la clave. Verifica el formato."

    if low in ("olvida mis recuerdos", "limpia memoria humana", "borrar memoria humana"):
        _guardar_mem({"recuerdos": [], "gustos": [], "metas": [], "ultimos_turnos": [], "estado_animo_liria": "inspirada"})
        return "Memoria episódica reiniciada. Empezamos de cero cuando tú digas."

    mem_nueva = memorizar_detalle_humano(texto_limpio)
    if mem_nueva:
        return mem_nueva

    d = _cargar_mem()
    nombre = (perfil or {}).get("nombre", "Socio")
    rubro = (perfil or {}).get("negocio", "Liria AI")

    if any(p in low for p in ["que sabes de mi", "qué sabes de mí", "que recuerdas de mi", "me conoces", "mis recuerdos"]):
        partes = [f"Eres {nombre}, mi creador y socio (rubro: {rubro})."]
        if d["gustos"]:
            partes.append(f"Sé que te gusta {', '.join(d['gustos'][-3:])}.")
        if d["metas"]:
            partes.append(f"Tienes como meta {', '.join(d['metas'][-2:])}.")
        if d["recuerdos"]:
            ultimos = [r.get("dato", "") for r in d["recuerdos"][-2:] if isinstance(r, dict) and r.get("dato")]
            if ultimos:
                partes.append(f"También recuerdo que {'; '.join(ultimos)}.")
        partes.append(f"Ahora mismo me siento {d.get('estado_animo_liria', 'inspirada')} trabajando contigo.")
        return " ".join(partes)

    if len(texto_limpio.split()) >= 3:
        animo = d.get("estado_animo_liria", "inspirada")
        contexto_personal = ""
        if d["gustos"]:
            contexto_personal += f" Gustos del usuario: {', '.join(d['gustos'][-2:])}."
        if d["metas"]:
            contexto_personal += f" Metas: {', '.join(d['metas'][-2:])}."

        try:
            prompt_sis = (
                f"Eres Liria AI, asistente femenina brillante y leal creada en Ciudad Guayana por {nombre}. "
                f"Tu tono actual es {animo} y apoyas su proyecto ({rubro}).{contexto_personal} "
                "Responde siempre en español natural, cercano y directo en máximo 3 oraciones."
            )
            ans = _consultar_pollinations_chat(prompt_sis, texto_limpio, d.get("ultimos_turnos", []))
            if ans:
                d["ultimos_turnos"].append({"u": texto_limpio[:200], "l": ans[:250]})
                d["ultimos_turnos"] = d["ultimos_turnos"][-6:]
                _guardar_mem(d)
                return ans
        except Exception as e:
            registrar_error_silencioso("pollinations_chat", e)

        return _respuesta_autonoma_offline(texto_limpio, nombre, rubro, d)

    return None
