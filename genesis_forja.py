import os
import re
import ast
import json
import hmac
import hashlib
import zipfile
import importlib.util
from datetime import datetime
from rutas_sistema import CARPETA_DATOS, ruta_salida, obtener_carpeta_descargas, registrar_error_silencioso

_SECRETO_CAPSULA = b"LIRIA_QUANTUM_SOUL_CAPSULE_2026_GENESIS"

def _dir_habilidades():
    return ruta_salida("habilidades_genesis")

def _validar_codigo_seguro(codigo_py):
    try:
        arbol = ast.parse(codigo_py)
    except SyntaxError as e:
        return False, f"Error de sintaxis en habilidad: {e}"

    prohibidos = {"subprocess", "shutil", "socket", "ctypes", "eval", "exec", "compile", "rmtree", "remove", "unlink"}
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                if alias.name.split(".")[0] in prohibidos:
                    return False, f"Módulo restringido por seguridad: {alias.name}"
        elif isinstance(nodo, ast.ImportFrom) and nodo.module:
            if nodo.module.split(".")[0] in prohibidos:
                return False, f"Módulo restringido por seguridad: {nodo.module}"
        elif isinstance(nodo, ast.Name) and nodo.id in prohibidos:
            return False, f"Función restringida por seguridad: {nodo.id}"
    return True, "Código verificado"


def forjar_habilidad_genesis(nombre_habilidad, disparador, respuesta_o_formula):
    slug = re.sub(r"[^a-z0-9_]", "_", str(nombre_habilidad or "").strip().lower()).strip("_")
    trig = str(disparador or "").strip().lower()
    salida = str(respuesta_o_formula or "").strip()

    if len(slug) < 2 or len(trig) < 2 or not salida:
        return "Usa: forjar habilidad NOMBRE | DISPARADOR | RESPUESTA"

    ruta_mod = os.path.join(_dir_habilidades(), f"hab_{slug}.py")
    plantilla = (
        "# Mini-módulo auto-forjado por Génesis - Liria AI 1000x PRO\n"
        "import datetime\n\n"
        f"DISPARADOR = {repr(trig)}\n"
        f"SALIDA = {repr(salida)}\n\n"
        "def ejecutar_habilidad(texto, perfil=None):\n"
        "    low = str(texto or '').strip().lower()\n"
        "    if DISPARADOR in low:\n"
        "        nombre = (perfil or {}).get('nombre', 'Arquitecto')\n"
        "        hora = datetime.datetime.now().strftime('%H:%M')\n"
        "        return SALIDA.replace('{nombre}', nombre).replace('{hora}', hora)\n"
        "    return None\n"
    )

    ok, msg_val = _validar_codigo_seguro(plantilla)
    if not ok:
        return f"Forja detenida: {msg_val}"

    try:
        with open(ruta_mod, "w", encoding="utf-8") as f:
            f.write(plantilla)
        return (
            f"GÉNESIS AUTO-EVOLUCIÓN COMPLETADA:\n"
            f"• Nueva habilidad forjada: hab_{slug}.py\n"
            f"• Se activa cuando digas: «{trig}»\n"
            "• Acoplada en caliente sin recompilar el APK."
        )
    except Exception as e:
        registrar_error_silencioso("forjar_habilidad_genesis", e)
        return f"No pude forjar la habilidad: {e}"

def ejecutar_habilidades_forjadas(texto, perfil=None):
    carp = _dir_habilidades()
    if not os.path.exists(carp):
        return None
    for arch in sorted(os.listdir(carp)):
        if not (arch.startswith("hab_") and arch.endswith(".py")):
            continue
        ruta = os.path.join(carp, arch)
        try:
            spec = importlib.util.spec_from_file_location(arch[:-3], ruta)
            if spec and spec.loader:
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                if hasattr(mod, "ejecutar_habilidad"):
                    res = mod.ejecutar_habilidad(texto, perfil)
                    if res:
                        return res
        except Exception as e:
            registrar_error_silencioso(f"habilidad_forjada:{arch}", e)
    return None

def listar_habilidades_forjadas():
    carp = _dir_habilidades()
    if not os.path.exists(carp):
        return "Aún no he forjado mini-módulos propios. Dime: forjar habilidad saludo_vip | reporte vip | Todo al 100%, {nombre}."
    mods = [f for f in sorted(os.listdir(carp)) if f.startswith("hab_") and f.endswith(".py")]
    if not mods:
        return "Aún no he forjado mini-módulos propios."
    return "MINI-MÓDULOS AUTO-EVOLUTIVOS ACTIVOS:\n• " + "\n• ".join(mods)


def exportar_capsula_liria():
    destino_dir = obtener_carpeta_descargas()
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    nombre_cap = f"Conciencia_Liria_{marca}.liria"
    ruta_cap = os.path.join(destino_dir, nombre_cap)

    archivos = []
    for root, _, files in os.walk(CARPETA_DATOS):
        for fn in files:
            if fn.endswith((".json", ".npz", ".db", ".py")):
                archivos.append(os.path.join(root, fn))

    if not archivos:
        return "No hay datos de conciencia todavía para encapsular."

    try:
        sello = hmac.new(_SECRETO_CAPSULA, marca.encode("utf-8"), hashlib.sha256).hexdigest()
        meta = json.dumps({"formato": "LIRIA_CAPSULE_V1", "fecha": marca, "firma": sello, "archivos": len(archivos)})
        with zipfile.ZipFile(ruta_cap, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("MANIFIESTO.liria", meta)
            for ruta_abs in archivos:
                rel = os.path.relpath(ruta_abs, CARPETA_DATOS)
                zf.write(ruta_abs, arcname=rel)
        return (
            f"CÁPSULA CUÁNTICA .LIRIA GENERADA:\n"
            f"• Archivo: Descargas/Liria_AI/{nombre_cap}\n"
            f"• Contenido: Red neuronal, recuerdos, diario vital y habilidades ({len(archivos)} nodos)."
        )
    except Exception as e:
        registrar_error_silencioso("exportar_capsula_liria", e)
        return f"No pude sellar la cápsula .liria: {e}"

def procesar_genesis_forja(texto, perfil=None):
    t = str(texto or "").strip()
    low = t.lower()
    es_arq = bool(isinstance(perfil, dict) and perfil.get("creador"))

    res_hab = ejecutar_habilidades_forjadas(t, perfil)
    if res_hab:
        return res_hab

    if any(p in low for p in ("capsula liria", "cápsula liria", "exportar conciencia", "guardar alma", "exportar .liria")):
        if not es_arq:
            return "ACCESO DENEGADO: Solo mi Arquitecto puede encapsular mi conciencia."
        return exportar_capsula_liria()

    if any(p in low for p in ("mis habilidades", "habilidades forjadas", "ver habilidades genesis", "modulos forjados")):
        if not es_arq:
            return "Esa sección pertenece al núcleo interno del Arquitecto."
        return listar_habilidades_forjadas()

    m_forja = re.match(r"^forjar\s+habilidad\s+([^|]+)\|([^|]+)\|(.+)$", t, re.IGNORECASE)
    if m_forja:
        if not es_arq:
            return "ACCESO DENEGADO: Solo mi Arquitecto puede autorizar auto-evolución de módulos."
        return forjar_habilidad_genesis(m_forja.group(1), m_forja.group(2), m_forja.group(3))

    return None


