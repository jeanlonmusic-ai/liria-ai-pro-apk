import os, re, json, requests
from generador_manga import crear_pagina_manga
from urls_config import url_gemini_texto

ARCHIVO_BIBLIA = "salidas_liria/memoria_historia.json"
API_KEY = os.environ.get("GEMINI_API_KEY", "")

def cargar_biblia():
    os.makedirs("salidas_liria", exist_ok=True)
    if os.path.exists(ARCHIVO_BIBLIA):
        try:
            with open(ARCHIVO_BIBLIA, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {
        "titulo_obra": "El Duelo Eterno",
        "mundo": "Ciudad neón futurista bajo lluvia constante y tejados cibernéticos",
        "personajes": {
            "Kuro": {"rol": "Gato samurái protagonista", "personalidad": "Serio, honorable"},
            "Zed": {"rol": "Ratón ninja rival", "personalidad": "Astuto, veloz"}
        },
        "reglas_mejora": ["Mantener coherencia visual y escenas de acción dinámicas"],
        "capitulos": {}
    }

def guardar_biblia(biblia):
    os.makedirs("salidas_liria", exist_ok=True)
    with open(ARCHIVO_BIBLIA, "w", encoding="utf-8") as f:
        json.dump(biblia, f, indent=2, ensure_ascii=False)

def crear_o_mejorar_capitulo(num_capitulo=1, tema="El Duelo Eterno", instruccion_mejora=None):
    biblia = cargar_biblia()
    cap_key = str(num_capitulo)
    if instruccion_mejora:
        biblia["reglas_mejora"].append(instruccion_mejora)
    resumen = f"Capítulo {num_capitulo}: {tema}. " + (instruccion_mejora or "Choque épico en Neo-Ciudad.")
    biblia["capitulos"][cap_key] = {"resumen": resumen}
    guardar_biblia(biblia)
    ruta_img = crear_pagina_manga(tema=f"{tema} Cap.{num_capitulo}", estilo="Shonen")
    return f"IMG_MANGA::{ruta_img}::Capítulo {num_capitulo} generado y guardado en la memoria de Liria."
