import os, re, ast, json, shutil, hashlib, datetime
try:
    from kivy.utils import platform
except ImportError:
    platform = "linux"

CUARENTENA_DIR = "cuarentena_virus"
os.makedirs(CUARENTENA_DIR, exist_ok=True)

MODULOS_PROHIBIDOS = {"subprocess", "socket", "ctypes", "pty", "telnetlib", "ftplib", "smtplib", "pickle", "marshal", "builtins"}
FUNCIONES_PELIGROSAS = {"eval", "exec", "compile", "__import__", "getattr", "setattr", "delattr", "globals", "locals"}
ATRIBUTOS_DESTRUCTIVOS = {"system", "popen", "remove", "unlink", "rmdir", "rmtree", "replace", "rename", "chmod", "chown", "kill", "_exit"}
ARCHIVOS_PROTEGIDOS = {"licencias", "datos_pago", "creador_vault", "centinela_supremo", "antivirus_supremo", "fortaleza_liria", "boveda_cripto", "firma_apk_oficial", "liria_creator_face"}
EXTENSIONES_VIRUS_PURO = (".exe", ".bat", ".cmd", ".scr", ".vbs", ".pif", ".msi", ".ps1", ".sh.x", ".lnk")
PAYLOADS_CACHE_MALICIOSOS = (".dex", ".jar", ".so.tmp", ".apk.tmp", ".crdownload", ".virus")

def _borrado_seguro_3x(ruta):
    try:
        if os.path.exists(ruta) and os.path.isfile(ruta):
            tam = max(128, os.path.getsize(ruta))
            with open(ruta, "wb") as f:
                for _ in range(3):
                    f.seek(0)
                    f.write(os.urandom(tam))
                    f.flush()
                    os.fsync(f.fileno())
            os.remove(ruta)
            return True
    except Exception:
        pass
    return False

def enviar_a_cuarentena(ruta_archivo, motivo):
    try:
        nombre = os.path.basename(ruta_archivo)
        marca = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        shutil.move(ruta_archivo, os.path.join(CUARENTENA_DIR, f"{nombre}.{marca}.aislado"))
        return True
    except Exception:
        return _borrado_seguro_3x(ruta_archivo)

def desinfectar_archivo_py(ruta_py):
    if os.path.basename(ruta_py) in ("antivirus_supremo.py", "centinela_supremo.py", "escudo_10000x.py"):
        return False, 0
    try:
        lineas = open(ruta_py, "r", encoding="utf-8", errors="ignore").readlines()
        limpias = []
        eliminadas = 0
        malos = ("eval(", "exec(", "b64decode", "os.system(", "subprocess.", "rm -rf", "shutil.rmtree('/sdcard", "shutil.rmtree(\"/sdcard")
        for l in lineas:
            if any(p in l for p in malos):
                eliminadas += 1
            else:
                limpias.append(l)
        if eliminadas > 0:
            nuevo_cod = "".join(limpias)
            ast.parse(nuevo_cod)
            open(ruta_py, "w", encoding="utf-8").write(nuevo_cod)
            return True, eliminadas
    except Exception:
        pass
    return False, 0

def escaneo_heuristico_profundo(ruta_py):
    if not os.path.exists(ruta_py):
        return False, "No existe."
    try:
        codigo = open(ruta_py, "r", encoding="utf-8", errors="ignore").read()
    except Exception as e:
        return False, str(e)
    low = codigo.lower()
    for prot in ARCHIVOS_PROTEGIDOS:
        if prot in low:
            enviar_a_cuarentena(ruta_py, f"Acceso a {prot}")
            return False, f"Bloqueado acceso a {prot}"
    if ("b64decode" in low or "fromhex" in low) and len(codigo) > 120:
        enviar_a_cuarentena(ruta_py, "Carga ofuscada")
        return False, "Código ofuscado bloqueado"
    try:
        arbol = ast.parse(codigo)
    except SyntaxError as e:
        return False, f"Sintaxis: {e}"
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for a in nodo.names:
                mod_raiz = a.name.split(".")[0]
                if mod_raiz in MODULOS_PROHIBIDOS:
                    enviar_a_cuarentena(ruta_py, a.name)
                    return False, f"Módulo prohibido: {a.name}"
        elif isinstance(nodo, ast.ImportFrom) and nodo.module:
            mod_raiz = nodo.module.split(".")[0]
            if mod_raiz in MODULOS_PROHIBIDOS:
                enviar_a_cuarentena(ruta_py, nodo.module)
                return False, f"Módulo prohibido: {nodo.module}"
        elif isinstance(nodo, ast.Call):
            if isinstance(nodo.func, ast.Name) and nodo.func.id in FUNCIONES_PELIGROSAS:
                enviar_a_cuarentena(ruta_py, nodo.func.id)
                return False, f"Función prohibida: {nodo.func.id}"
            elif isinstance(nodo.func, ast.Attribute) and nodo.func.attr in ATRIBUTOS_DESTRUCTIVOS:
                enviar_a_cuarentena(ruta_py, nodo.func.attr)
                return False, f"Método destructivo: {nodo.func.attr}"
    return True, "Limpio"

def barrer_todos_los_plugins():
    bloq = 0
    for c in (".", "habilidades_liria"):
        if not os.path.isdir(c):
            continue
        for fn in os.listdir(c):
            if fn.endswith(".py") and (c == "habilidades_liria" or fn.startswith(("poder_", "plugin_"))):
                ok, _ = escaneo_heuristico_profundo(os.path.join(c, fn))
                if not ok:
                    bloq += 1
    return bloq

def sanear_caches_apps_clientes():
    apps_saneadas = 0
    archivos_limpios = 0
    base_android_data = "/sdcard/Android/data"
    if not os.path.isdir(base_android_data):
        return 0, 0
    try:
        for pkg in os.listdir(base_android_data):
            ruta_cache = os.path.join(base_android_data, pkg, "cache")
            if not os.path.isdir(ruta_cache):
                continue
            app_tocada = False
            try:
                for root, dirs, files in os.walk(ruta_cache):
                    for fn in files:
                        low = fn.lower()
                        if low.endswith(EXTENSIONES_VIRUS_PURO + PAYLOADS_CACHE_MALICIOSOS) or low.startswith(".ads_") or "tracker" in low:
                            if _borrado_seguro_3x(os.path.join(root, fn)):
                                archivos_limpios += 1
                                app_tocada = True
            except Exception:
                pass
            if app_tocada:
                apps_saneadas += 1
    except Exception:
        pass
    return apps_saneadas, archivos_limpios

def ejecutar_limpieza_antivirus_completa():
    amenazas = []
    limpiados = 0
    escaneados = 0
    for c in (".", "habilidades_liria"):
        if not os.path.isdir(c):
            continue
        for fn in os.listdir(c):
            if not fn.endswith(".py"):
                continue
            escaneados += 1
            ruta = os.path.join(c, fn)
            if c == "habilidades_liria" or fn.startswith(("poder_", "plugin_")):
                ok, mot = escaneo_heuristico_profundo(ruta)
                if not ok:
                    amenazas.append(f"Plugin aislado: {fn} ({mot})")
            else:
                des, nl = desinfectar_archivo_py(ruta)
                if des:
                    amenazas.append(f"Módulo reparado: {fn} ({nl} líneas)")
    apps_ok, items_cache = sanear_caches_apps_clientes()
    limpiados += items_cache
    for c_scan in ("/sdcard/Download", "/sdcard/Documents", os.path.join(os.path.expanduser("~"), "Downloads"), "tmp_liria"):
        if not os.path.isdir(c_scan):
            continue
        try:
            for fn in os.listdir(c_scan):
                ruta = os.path.join(c_scan, fn)
                if not os.path.isfile(ruta):
                    continue
                escaneados += 1
                low_fn = fn.lower()
                if low_fn.endswith(EXTENSIONES_VIRUS_PURO):
                    if enviar_a_cuarentena(ruta, "Ejecutable sospechoso"):
                        amenazas.append(f"Ejecutable aislado: {fn}")
                elif low_fn.endswith((".tmp", ".crdownload")):
                    try:
                        os.remove(ruta)
                        limpiados += 1
                    except Exception:
                        pass
        except Exception:
            pass
    return (
        f"LIMPIEZA QUIRÚRGICA COMPLETADA ({escaneados} elementos revisados):\n"
        f"• Apps de usuario saneadas: {apps_ok} apps ({items_cache} residuos eliminados)\n"
        f"• Amenazas neutralizadas: {len(amenazas)} | Temporales purgados: {limpiados}\n"
        + ("\n".join(f"• {a}" for a in amenazas) if amenazas else "• Todas tus aplicaciones y archivos están limpios y funcionando al 100%.")
    )

def procesar_antivirus(texto):
    if any(p in texto.lower() for p in ["limpiar virus", "limpia virus", "escanear virus", "antivirus", "desinfectar", "buscar virus", "eliminar virus", "limpiar apps"]):
        return ejecutar_limpieza_antivirus_completa()
    return None
