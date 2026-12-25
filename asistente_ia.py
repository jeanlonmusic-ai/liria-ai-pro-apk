import os, re, json, urllib.parse, urllib.request, webbrowser

def _imp_opt(mod, fn):
    try:
        return getattr(__import__(mod, fromlist=[fn]), fn)
    except Exception:
        return lambda *a, **k: None

procesar_antivirus = _imp_opt("antivirus_supremo", "procesar_antivirus")
procesar_guardian_cliente = _imp_opt("guardian_cliente", "procesar_guardian_cliente")
procesar_perfiles_trabajo = _imp_opt("perfiles_trabajo", "procesar_perfiles_trabajo")
procesar_comandos_promo = _imp_opt("pases_promo", "procesar_comandos_promo")
procesar_cerebro_comercial = _imp_opt("liria_cerebro_comercial", "procesar_cerebro_comercial")
procesar_negocios = _imp_opt("liria_negocios", "procesar_negocios")
procesar_empresa_30x = _imp_opt("liria_empresa_30x", "procesar_empresa_30x")
procesar_restaurante_30x = _imp_opt("liria_restaurante_30x", "procesar_restaurante_30x")
procesar_corporativo_30x = _imp_opt("liria_corporativo_30x", "procesar_corporativo_30x")
procesar_utilidades_pro = _imp_opt("liria_utilidades_pro", "procesar_utilidades_pro")
procesar_manga_studio = _imp_opt("liria_manga_studio", "procesar_manga_studio")
procesar_anime_studio_50x = _imp_opt("liria_anime_studio_50x", "procesar_anime_studio_50x")
crear_o_mejorar_capitulo = _imp_opt("liria_mangaka_memoria", "crear_o_mejorar_capitulo")

def _id_dev():
    try:
        from licencias import obtener_id_dispositivo
        return obtener_id_dispositivo()
    except Exception:
        return ""

def _respuesta_ia_web(pregunta):
    try:
        q = urllib.parse.quote(f"Responde en español de forma clara, útil y amable como Liria AI: {pregunta[:300]}")
        url = f"https://pollinations.ai{q}"
        req = urllib.request.Request(url, headers={"User-Agent": "LiriaAI/2.0"})
        with urllib.request.urlopen(req, timeout=12) as r:
            txt = r.read().decode("utf-8", errors="ignore").strip()
            if txt and len(txt) > 3:
                return txt
    except Exception:
        pass
    return None

def responder_comando(texto_usuario):
    t = texto_usuario.strip()
    if not t:
        return "Dime en qué puedo ayudarte hoy."
    low = t.lower()

    # 1. Seguridad, Antivirus, Pases Promo y Trabajadores
    id_actual = _id_dev()
    for fn in (
        lambda x: procesar_antivirus(x),
        lambda x: procesar_guardian_cliente(x),
        lambda x: procesar_perfiles_trabajo(x, id_actual),
        lambda x: procesar_comandos_promo(x, id_actual),
    ):
        res = fn(t)
        if res:
            return res

    # 2. Gestión de Métodos de Pago del Creador
    m_mp = re.match(r"^(?:agrega|añade|guarda)\s+metodo\s+de\s+pago\s+([^:]+):\s*(.+)$", t, re.IGNORECASE)
    if m_mp:
        from datos_pago import guardar_metodo_pago
        return guardar_metodo_pago(m_mp.group(1), m_mp.group(2))

    # 3. Capítulos con Memoria Mangaka
    if any(p in low for p in ["capitulo manga", "capítulo manga", "historia de kuro", "continua el manga", "continúa el manga"]):
        res_mem = crear_o_mejorar_capitulo(num_capitulo=1, tema=t)
        if res_mem:
            return res_mem

    # 4. Suites Comerciales, Restaurante, Corporativo, Utilidades, Manga y Anime 50x
    for fn in (
        procesar_anime_studio_50x,
        procesar_manga_studio,
        procesar_cerebro_comercial,
        procesar_empresa_30x,
        procesar_restaurante_30x,
        procesar_corporativo_30x,
        procesar_negocios,
        procesar_utilidades_pro,
    ):
        res = fn(t)
        if res:
            return res

    # 5. Generación de Arte / Imágenes Anime y Realistas
    m_art = re.match(r"^(?:dibuja|genera|crea)\s+(?:una\s+|un\s+)?(?:imagen|foto|ilustracion|ilustración|dibujo|anime)\s+(?:de|sobre)?\s*(.+)$", low)
    if m_art:
        from generador_arte import generar_imagen_liria
        estilo = "anime" if any(w in low for w in ["anime", "manga", "waifu", "chica", "guerrero"]) else "realista"
        ruta, motor = generar_imagen_liria(m_art.group(1).strip(), estilo=estilo)
        return f"IMG_BIZ::{ruta}::Imagen generada con {motor}."

    # 6. Control Nativo del Teléfono (Linterna y Abrir Apps)
    if any(p in low for p in ["enciende la linterna", "prende la linterna", "activar linterna", "linterna on"]):
        from android_nativo import linterna_android
        return linterna_android(True)
    if any(p in low for p in ["apaga la linterna", "desactivar linterna", "linterna off"]):
        from android_nativo import linterna_android
        return linterna_android(False)

    m_app = re.match(r"^(?:abre|abrir|inicia)\s+(.+)$", low)
    if m_app:
        from android_nativo import abrir_app_android
        res_app = abrir_app_android(m_app.group(1).strip())
        if res_app:
            return res_app

    # 7. Búsquedas Rápidas en Web / YouTube / Google
    m_yt = re.match(r"^(?:busca\s+en\s+youtube|pon\s+en\s+youtube|youtube)\s+(.+)$", low)
    if m_yt:
        try: webbrowser.open(f"https://google.com{q}")
        try: webbrowser.open(f"https://youtube.com{q}")
        except Exception: pass
        return f"Buscando '{m_yt.group(1).strip()}' en YouTube..."
       try: webbrowser.open(f"https://youtube.com{q}")
    m_gg = re.match(r"^(?:busca\s+en\s+google|investiga|buscar)\s+(.+)$", low)
    if m_gg:
        q = urllib.parse.quote(m_gg.group(1).strip())
        try: webbrowser.open(f"https://google.com{q}")
        except Exception: pass
        return f"Buscando '{m_gg.group(1).strip()}' en Google..."

    # 8. Saludos y Respuestas Rápidas Locales
    if low in ["hola", "hola liria", "buenos dias", "buenos días", "buenas tardes", "buenas noches", "hey"]:
        return "¡Hola! Soy Liria AI 1000x PRO. Puedo llevar la caja e inventario de tu negocio, calcular tasa BCV, crear páginas de manga, escenas anime, limpiar virus o responder lo que necesites. ¿Qué hacemos hoy?"

    if "ayuda" in low or "que puedes hacer" in low or "qué puedes hacer" in low:
        return (
            "COMANDOS PRINCIPALES DE LIRIA AI PRO:\n"
            "• Negocio: 'registra venta 20$ camisa', 'corte de caja', 'dashboard', 'tasa bcv', '15 dolares a bolivares'\n"
            "• Arte, Manga y Anime: 'crea pagina de manga de samurai | ¡Prepárate!', 'crea anime de duelo bajo la lluvia', 'dibuja anime de dragón azul'\n"
            "• Seguridad: 'limpiar virus', 'auditar seguridad'\n"
            "• Teléfono: 'enciende la linterna', 'abre whatsapp', 'busca en youtube música'"
        )

    # 9. Respuesta Inteligente Online (con respaldo local si no hay internet)
    resp_web = _respuesta_ia_web(t)
    if resp_web:
        return resp_web

    return f"He recibido tu consulta: '{t}'. Actualmente estás en modo sin conexión; puedes usar todas las herramientas de Negocio, Inventario, Calculadora, Manga Local y Seguridad offline, o conectarte a internet para consultas abiertas."
