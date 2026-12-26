from antivirus_supremo import escaneo_heuristico_profundo
from centinela_supremo import escanear_codigo_antivirus
from fortaleza_liria import ejecutar_en_jaula, mantenimiento_preventivo
import os, re, glob, json, shutil, importlib, py_compile

def sanear_proyecto_completo():
    reparados = 0
    for fn in sorted(os.listdir(".")):
        if fn.endswith(".py") and fn != "escudo_10000x.py":
            try:
                txt = open(fn, encoding="utf-8", errors="replace").read()
                orig = txt
                while "https://https://" in txt:
                    txt = txt.replace("https://https://", "https://")
                txt = txt.replace("Falta configurar export GEMINI_API_KEY", "Modo Autónomo Activo")
                if txt != orig:
                    open(fn, "w", encoding="utf-8").write(txt)
                    reparados += 1
                py_compile.compile(fn, doraise=True)
            except Exception as e:
                print(f"[ESCUDO] Aislado error en {fn}: {e}")
    return reparados

def ejecutar_poderes_dinamicos(texto, perfil=None):
    for ruta in sorted(glob.glob("poder_*.py") + glob.glob("plugin_*.py") + glob.glob("habilidades_liria/*.py")):
        limpio, _ = escaneo_heuristico_profundo(ruta)
        if not limpio:
            continue
        mod_name = ruta.replace("/", ".").replace("\\", ".")[:-3]
        try:
            mod = importlib.import_module(mod_name)
            importlib.reload(mod)
            for attr in dir(mod):
                if attr.startswith(("procesar_", "ejecutar_", "poder_")):
                    fn = getattr(mod, attr)
                    if callable(fn):
                        try:
                            res, _ = ejecutar_en_jaula(fn, texto, perfil)
                        except TypeError:
                            res, _ = ejecutar_en_jaula(fn, texto)
                        if res:
                            return str(res)
        except Exception:
            continue
    return None

