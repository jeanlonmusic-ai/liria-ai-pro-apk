import os, re, json, datetime, urllib.request, urllib.parse

DB_MEM_HUMANA = "memoria_episodica_humana.json"

def _cargar_mem():
    if os.path.exists(DB_MEM_HUMANA):
        try: return json.load(open(DB_MEM_HUMANA, encoding="utf-8"))
        except Exception: pass
    return {"recuerdos": [], "gustos": [], "metas": [], "estado_animo_liria": "inspirada"}

def _guardar_mem(d):
    json.dump(d, open(DB_MEM_HUMANA, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

def memorizar_detalle_humano(texto):
    d = _cargar_mem()
    low = texto.lower().strip()
    guardado = None
    m_gus = re.search(r"(?:me gusta|me encanta|prefiero|amo)\s+(.+)$", low)
    if m_gus:
        dato = m_gus.group(1).strip()
        if dato and dato not in d["gustos"]:
            d["gustos"].append(dato)
            guardado = f"Me guardo eso en mi memoria: te gusta {dato}."
    m_met = re.search(r"(?:mi meta es|quiero lograr|sueño con|pienso abrir|voy a comprar)\s+(.+)$", low)
    if m_met:
        dato = m_met.group(1).strip()
        if dato and dato not in d["metas"]:
            d["metas"].append(dato)
            guardado = f"Anotado en mis recuerdos: tu meta es {dato}."
    m_rec = re.search(r"^(?:recuerda que|no olvides que|ten en cuenta que)\s+(.+)$", low)
    if m_rec:
        dato = m_rec.group(1).strip()
        d["recuerdos"].append({"fecha": datetime.date.today().isoformat(), "dato": dato})
        guardado = f"Lo tendré presente siempre: {dato}."
    if guardado:
        d["recuerdos"] = d["recuerdos"][-30:]
        _guardar_mem(d)
    return guardado

def pensar_como_humano(texto, perfil=None):
    low = texto.lower().strip()
    mem_nueva = memorizar_detalle_humano(texto)
    if mem_nueva: return mem_nueva
    d = _cargar_mem()
    nombre = (perfil or {}).get("nombre", "Amigo")
    if any(p in low for p in ["que sabes de mi", "qué sabes de mí", "que recuerdas de mi", "me conoces"]):
        partes = [f"Eres {nombre}, mi creador y socio."]
        if d["gustos"]: partes.append(f"Sé que te gusta {', '.join(d['gustos'][-3:])}.")
        if d["metas"]: partes.append(f"Tienes como meta {', '.join(d['metas'][-2:])}.")
        return " ".join(partes)
    if len(texto.split()) >= 3:
        try:
            prompt_sis = f"Eres Liria AI, asistente femenina brillante creada en Ciudad Guayana por {nombre}. Responde en español en máximo 3 oraciones: {texto}"
            url = "https://" + "text.pollinations.ai/" + urllib.parse.quote(prompt_sis)
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Linux; Android 14)"})
            with urllib.request.urlopen(req, timeout=8) as r:
                ans = r.read().decode("utf-8", errors="ignore").strip()
                if ans and len(ans) > 5 and "<html" not in ans.lower(): return ans[:550]
        except Exception:
            pass
    return None
