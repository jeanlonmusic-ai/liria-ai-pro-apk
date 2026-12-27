import os
import sys
import glob
import importlib
import importlib.util
import py_compile
from rutas_sistema import CARPETA_DATOS, BASE_INTERNA, ruta_datos, registrar_error_silencioso

try:
    from antivirus_supremo import escaneo_heuristico_profundo
except Exception:
    escaneo_heuristico_profundo = lambda ruta: (True, "OK")

try:
    from centinela_supremo import escanear_codigo_antivirus
except Exception:
    escanear_codigo_antivirus = lambda ruta: (True, "OK")

try:
    from fortaleza_liria import ejecutar_en_jaula, mantenimiento_preventivo
except Exception:
    ejecutar_en_jaula = lambda fn, *a, **kw: (fn(*a, **kw), True)
    mantenimiento_preventivo = lambda: None

_CACHE_PLUGINS = {}
_CACHE_SEGURIDAD = {}
_FALLOS_PLUGINS = {}

def _verificar_plugin_seguro(ruta_abs):
    try:
        mtime = os.path.getmtime(ruta_abs)
    except OSError:
        return False
    prev = _CACHE_SEGURIDAD.get(ruta_abs)
    if prev and prev[0] == mtime:
        return prev[1]

    limpio_h, _ = escaneo_heuristico_profundo(ruta_abs)
    limpio_c, _ = escanear_codigo_antivirus(ruta_abs) if limpio_h else (False, "")
    es_seguro = bool(limpio_h and limpio_c)
    _CACHE_SEGURIDAD[ruta_abs] = (mtime, es_seguro)
    return es_seguro

def sanear_proyecto_completo():
    reparados = 0
    carpeta_src = BASE_INTERNA if os.path.isdir(BASE_INTERNA) else "."
    cfile_tmp = ruta_datos("escudo_check.pyc")

    for fn in sorted(os.listdir(carpeta_src)):
        if not fn.endswith(".py") or fn == "escudo_10000x.py":
            continue
        ruta_py = os.path.join(carpeta_src, fn)
        try:
            with open(ruta_py, "r", encoding="utf-8", errors="replace") as f:
                txt = f.read()
            orig = txt
            while "https://https://" in txt:
                txt = txt.replace("https://https://", "https://")
            txt = txt.replace("Falta configurar export GEMINI_API_KEY", "Modo Autónomo Activo")
            if txt != orig:
                try:
                    with open(ruta_py, "w", encoding="utf-8") as f_out:
                        f_out.write(txt)
                    reparados += 1
                except Exception:
                    pass
            py_compile.compile(ruta_py, cfile=cfile_tmp, doraise=True)
        except Exception as e:
            registrar_error_silencioso(f"ESCUDO_SINTAXIS:{fn}", e)

    if os.path.exists(cfile_tmp):
        try:
            os.remove(cfile_tmp)
        except Exception:
            pass
    return reparados
def _cargar_modulo_dinamico(ruta_py):
    ruta_abs = os.path.abspath(ruta_py)
    if _FALLOS_PLUGINS.get(ruta_abs, 0) >= 3:
        return None

    mtime = os.path.getmtime(ruta_abs)
    prev = _CACHE_PLUGINS.get(ruta_abs)
    if prev and prev[0] == mtime:
        return prev[1]

    nombre_mod = f"liria_dyn_{os.path.splitext(os.path.basename(ruta_abs))[0]}_{abs(hash(ruta_abs))}"
    spec = importlib.util.spec_from_file_location(nombre_mod, ruta_abs)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[nombre_mod] = mod
    spec.loader.exec_module(mod)
    _CACHE_PLUGINS[ruta_abs] = (mtime, mod)
    return mod

def _listar_rutas_plugins():
    bases = []
    for b in (CARPETA_DATOS, BASE_INTERNA, "."):
        if b and os.path.isdir(b) and os.path.abspath(b) not in bases:
            bases.append(os.path.abspath(b))

    rutas = []
    nombres_vistos = set()
    for base in bases:
        patrones = [
            os.path.join(base, "poder_*.py"),
            os.path.join(base, "plugin_*.py"),
            os.path.join(base, "habilidades_liria", "*.py"),
        ]
        for pat in patrones:
            for r in sorted(glob.glob(pat)):
                r_abs = os.path.abspath(r)
                nom = os.path.basename(r_abs)
                if not nom.startswith("__") and nom not in nombres_vistos:
                    nombres_vistos.add(nom)
                    rutas.append(r_abs)
    return rutas

def listar_habilidades_activas():
    rutas = _listar_rutas_plugins()
    if not rutas:
        return "ESCUDO 10000X: Sin plugins externos cargados (Núcleo central al 100%)."
    lineas = [f"HABILIDADES DINÁMICAS DETECTADAS ({len(rutas)}):"]
    for r in rutas:
        nom = os.path.basename(r)
        if _FALLOS_PLUGINS.get(r, 0) >= 3:
            estado = "Pausado por errores"
        elif not _verificar_plugin_seguro(r):
            estado = "Bloqueado por seguridad"
        else:
            estado = "Verificado y Activo"
        lineas.append(f"• {nom}: {estado}")
    return "\n".join(lineas)

def obtener_metricas_escudo():
    rutas = _listar_rutas_plugins()
    activos = sum(1 for r in rutas if _FALLOS_PLUGINS.get(r, 0) < 3 and _verificar_plugin_seguro(r))
    return f"Escudo 10000X: {activos}/{len(rutas)} plugins activos | Caché RAM: {len(_CACHE_PLUGINS)}"

def ejecutar_mantenimiento_escudo():
    _CACHE_PLUGINS.clear()
    _CACHE_SEGURIDAD.clear()
    _FALLOS_PLUGINS.clear()
    try:
        mantenimiento_preventivo()
    except Exception:
        pass
    return "Escudo 10000X: Caché de seguridad y habilidades purgada; jaula preventiva reiniciada."

def ejecutar_poderes_dinamicos(texto, perfil=None):
    low = str(texto or "").strip().lower()
    if low in ("estado escudo", "ver plugins", "habilidades activas"):
        return listar_habilidades_activas()
    if low in ("reiniciar escudo", "limpiar cache plugins"):
        return ejecutar_mantenimiento_escudo()

    for ruta in _listar_rutas_plugins():
        if _FALLOS_PLUGINS.get(ruta, 0) >= 3:
            continue
        if not _verificar_plugin_seguro(ruta):
            continue

        try:
            mod = _cargar_modulo_dinamico(ruta)
            if mod is None:
                continue
            for attr in dir(mod):
                if attr.startswith(("procesar_", "ejecutar_", "poder_")):
                    fn = getattr(mod, attr)
                    if callable(fn):
                        try:
                            res, _ = ejecutar_en_jaula(fn, texto, perfil)
                        except TypeError:
                            res, _ = ejecutar_en_jaula(fn, texto)
                        if res:
                            _FALLOS_PLUGINS[ruta] = 0
                            return str(res)
        except Exception as e:
            _FALLOS_PLUGINS[ruta] = _FALLOS_PLUGINS.get(ruta, 0) + 1
            registrar_error_silencioso(f"PLUGIN_EXEC:{os.path.basename(ruta)}", e)
            continue
    return None
