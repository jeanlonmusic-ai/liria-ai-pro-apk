import unicodedata

PODERES_POR_SECCION = {
    "Estudio Manga, Anime e Iris": {
        "color": "#a855f7",
        "icono": "ART",
        "items": [
            ("Crear Manga Shonen", "crea un manga de batalla epica"),
            ("Portada Manga Vol. 1", "crea una portada de El Duelo Eterno"),
            ("Episodio Anime Neon", "crea anime duelo bajo la lluvia de neon"),
            ("Capítulo Manga Memoria", "crea capitulo manga"),
            ("Doblaje Voz Villano", "crea voz de villano diciendo: Nadie podra detener nuestro poder"),
            ("Beat Cyberpunk", "compón una melodía cyberpunk"),
            ("Melodía Relajante", "compón una melodía relajante"),
            ("Firmar Última Obra", "pon mi firma"),
            ("Abrir Ibis Paint X", "abre ibis paint"),
        ],
    },
    "Negocio, Ventas y BCV": {
        "color": "#10b981",
        "icono": "BIZ",
        "items": [
            ("Tasa Dólar BCV Hoy", "tasa bcv"),
            ("Convertir $10 a Bs", "10 dolares a bolivares"),
            ("Corte de Caja Hoy", "corte de caja"),
            ("Dashboard Ejecutivo HD", "panel negocio"),
            ("Asesor Financiero IA", "analiza mi negocio"),
            ("Crear Recibo Comercial", "crea recibo para Cliente por 15$ Servicio"),
            ("Flyer Oferta PNG", "crea flyer oferta Producto Estrella 20$"),
            ("Promo para WhatsApp", "redacta promo de nuestro producto estrella"),
            ("Ver Inventario", "ver inventario"),
            ("Cuentas por Cobrar", "ver fiados"),
            ("Idea de Negocio Express", "idea de negocio"),
            ("Comandos Empresa (30)", "comandos negocio"),
            ("Carta Restaurante", "ver menu"),
            ("Mesas Ocupadas", "mesas activas"),
            ("Comandos Restaurante", "comandos restaurante"),
        ],
    },
    "Núcleo IA, Iris y Seguridad": {
        "color": "#00f0ff",
        "icono": "SYS",
        "items": [
            ("Auto-Evolucionar IA", "autodesarrollate"),
            ("Entrenar Red Neuronal", "entrenar red neuronal"),
            ("Escaneo Antivirus PRO", "escanear virus"),
            ("Crear Respaldo Seguro", "crear respaldo"),
            ("Diagnóstico Batería", "salud de la bateria"),
            ("Ver Mis Notas", "mis notas"),
            ("Modo Estudio", "modo estudio"),
            ("Limpiar Pantalla Chat", "limpiar"),
            ("Auto-Promoción Liria", "promocionate"),
        ],
    },
    "Juegos, RPG y Entretenimiento": {
        "color": "#f59e0b",
        "icono": "FUN",
        "items": [
            ("Iniciar Aventura RPG", "inicia aventura"),
            ("Cofre Diario (+XP)", "regalo diario"),
            ("Girar Ruleta Suerte", "ruleta"),
            ("Trivia Relámpago", "trivia"),
            ("Adivina el Número", "adivina el numero"),
            ("Misiones y Racha", "misiones"),
            ("Mi Medalla Nivel PNG", "mi medalla"),
            ("Reto Mental Rápido", "reto mental"),
            ("Historia de Suspenso", "cuéntame una historia"),
            ("Acceso Rápido Apps", "cine y tiktok"),
        ],
    },
}

PODERES_CATEGORIAS = [
    item
    for sec in PODERES_POR_SECCION.values()
    for item in sec["items"]
]
def _normalizar_texto(texto):
    txt = unicodedata.normalize("NFD", str(texto or "").lower())
    return "".join(c for c in txt if unicodedata.category(c) != "Mn")

def buscar_poderes(filtro="", seccion=None):
    q = _normalizar_texto(filtro).strip()
    resultados = []
    for nombre_sec, data in PODERES_POR_SECCION.items():
        if seccion and _normalizar_texto(seccion) not in _normalizar_texto(nombre_sec):
            continue
        for titulo, cmd in data["items"]:
            if not q or q in _normalizar_texto(titulo) or q in _normalizar_texto(cmd):
                resultados.append((titulo, cmd))
    return resultados

def obtener_secciones_poderes():
    return [
        {
            "titulo": nombre_sec,
            "color": data["color"],
            "icono": data["icono"],
            "items": list(data["items"]),
        }
        for nombre_sec, data in PODERES_POR_SECCION.items()
    ]
