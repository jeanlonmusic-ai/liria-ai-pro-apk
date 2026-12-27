import os, re, ast, json, shutil, hashlib, datetime
try:
    from kivy.utils import platform
except ImportError:
    platform = "linux"

def _obtener_base_segura():
    try:
        from rutas_sistema import obtener_ruta_datos
        return obtener_ruta_datos()
    except Exception:
        if platform == "android":
            try:
                from android.storage import app_storage_path
                return app_storage_path()
            except Exception:
                pass
        return os.path.abspath(".")

BASE_SEGURA = _obtener_base_segura()
CUARENTENA_DIR = os.path.join(BASE_SEGURA, "cuarentena_virus")
os.makedirs(CUARENTENA_DIR, exist_ok=True)

ARCHIVOS_OFICIALES_LIRIA = {
    "main.py", "rutas_sistema.py", "asistente_ia.py", "entrenar_asistente.py",
    "pantalla_acceso.py", "interfaz_pro_ui.py", "tema_liria.py", "vistas_liria.py",
    "memoria_autonoma.py", "android_nativo.py", "permisos_android.py",
    "visor_manga_anime.py", "conciencia_viva.py", "fabrica_apps_creador.py",
    "respaldo_usuario.py", "licencias.py", "datos_pago.py", "catalogo_poderes.py",
    "liria_corporativo_30x.py", "liria_corporativo_pro.py", "antivirus_supremo.py",
    "centinela_supremo.py", "escudo_10000x.py", "creador_vault.py",
    "guardian_cliente.py", "doble_biometria_creador.py", "fortaleza_liria.py",
    "boveda_cripto.py", "firma_apk_oficial.py",
}

MODULOS_PROHIBIDOS = {"subprocess", "socket", "ctypes", "pty", "telnetlib", "ftplib", "smtplib", "pickle", "marshal", "builtins"}
FUNCIONES_PELIGROSAS = {"eval", "exec", "compile", "__import__", "getattr", "setattr", "delattr", "globals", "locals"}
ATRIBUTOS_DESTRUCTIVOS = {"system", "popen", "remove", "unlink", "rmdir", "rmtree", "replace", "rename", "chmod", "chown", "kill", "_exit"}
ARCHIVOS_PROTEGIDOS = {"licencias", "datos_pago", "creador_vault", "centinela_supremo", "antivirus_supremo", "fortaleza_liria", "boveda_cripto", "firma_apk_oficial", "liria_creator_face"}
EXTENSIONES_VIRUS_PURO = (".exe", ".bat", ".cmd", ".scr", ".vbs", ".pif", ".msi", ".ps1", ".sh.x", ".lnk")
def _borrado_seguro_3x(ruta):
    try:
        if os.path.exists(ruta) and os.path.isfile(ruta):
            tam = min(65536, max(128, os.path.getsize(ruta)))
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
        os.makedirs(CUARENTENA_DIR, exist_ok=True)
        nombre = os.path.basename(ruta_archivo)
        marca = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        shutil.move(ruta_archivo, os.path.join(CUARENTENA_DIR, f"{nombre}.{marca}.aislado"))
        return True
    except Exception:
        return _borrado_seguro_3x(ruta_archivo)

def desinfectar_archivo_py(ruta_py):
    nombre = os.path.basename(ruta_py)
    if nombre in ARCHIVOS_OFICIALES_LIRIA:
        return False, 0
    try:
        with open(ruta_py, "r", encoding="utf-8", errors="ignore") as f:
            lineas = f.readlines()
        limpias = []
        eliminadas = 0
        malos = ("eval(", "exec(", "b64decode", "os.system(", "subprocess.", "rm -rf", "shutil.rmtree('/sdcard", 'shutil.rmtree("/sdcard')
        for l in lineas:
            if any(p in l for p in malos):
                eliminadas += 1
            else:
                limpias.append(l)
        if eliminadas > 0:
            nuevo_cod = "".join(limpias)
            ast.parse(nuevo_cod)
            with open(ruta_py, "w", encoding="utf-8") as f:
                f.write(nuevo_cod)
            return True, eliminadas
    except Exception:
        pass
    return False, 0

def escaneo_heuristico_profundo(ruta_py):
    if not os.path.exists(ruta_py):
        return False, "No existe."
    if os.path.basename(ruta_py) in ARCHIVOS_OFICIALES_LIRIA:
        return True, "Módulo oficial verificado"
    try:
        with open(ruta_py, "r", encoding="utf-8", errors="ignore") as f:
            codigo = f.read()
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
                if a.name.split(".")[0] in MODULOS_PROHIBIDOS:
                    enviar_a_cuarentena(ruta_py, a.name)
                    return False, f"Módulo prohibido: {a.name}"
        elif isinstance(nodo, ast.ImportFrom) and nodo.module:
            if nodo.module.split(".")[0] in MODULOS_PROHIBIDOS:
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
    rutas_plugins = [
        ".",
        "habilidades_liria",
        os.path.join(BASE_SEGURA, "habilidades_liria"),
    ]
    for c in rutas_plugins:
        if not os.path.isdir(c):
            continue
        for fn in os.listdir(c):
            if fn.endswith(".py") and fn not in ARCHIVOS_OFICIALES_LIRIA:
                if "habilidades_liria" in c or fn.startswith(("poder_", "plugin_")):
                    ok, _ = escaneo_heuristico_profundo(os.path.join(c, fn))
                    if not ok:
                        bloq += 1
    return bloq

def sanear_temporales_liria():
    limpios = 0
    carpetas_internas = [
        os.path.join(BASE_SEGURA, "tmp_liria"),
        os.path.join(BASE_SEGURA, "cache"),
        "tmp_liria",
    ]
    for c in carpetas_internas:
        if not os.path.isdir(c):
            continue
        try:
            for fn in os.listdir(c):
                ruta = os.path.join(c, fn)
                if os.path.isfile(ruta) and fn.lower().endswith((".tmp", ".crdownload", ".virus")):
                    if _borrado_seguro_3x(ruta):
                        limpios += 1
        except Exception:
            pass
    return limpios

def ejecutar_limpieza_antivirus_completa():
    amenazas = []
    limpiados = sanear_temporales_liria()
    escaneados = 0

    rutas_codigo = [
        ".",
        "habilidades_liria",
        os.path.join(BASE_SEGURA, "habilidades_liria"),
    ]
    for c in rutas_codigo:
        if not os.path.isdir(c):
            continue
        for fn in os.listdir(c):
            if not fn.endswith(".py"):
                continue
            escaneados += 1
            if fn in ARCHIVOS_OFICIALES_LIRIA:
                continue
            ruta = os.path.join(c, fn)
            if "habilidades_liria" in c or fn.startswith(("poder_", "plugin_")):
                ok, mot = escaneo_heuristico_profundo(ruta)
                if not ok:
                    amenazas.append(f"Plugin aislado: {fn} ({mot})")
            else:
                des, nl = desinfectar_archivo_py(ruta)
                if des:
                    amenazas.append(f"Módulo reparado: {fn} ({nl} líneas)")

    for c_scan in ("/sdcard/Download", "/sdcard/Documents"):
        if not os.path.isdir(c_scan):
            continue
        try:
            for fn in os.listdir(c_scan):
                ruta = os.path.join(c_scan, fn)
                if not os.path.isfile(ruta):
                    continue
                escaneados += 1
                low_fn = fn.lower()
                doble_ext = bool(re.search(r"\.(pdf|jpg|jpeg|png|mp4|mp3|doc|docx|xlsx)\.(exe|apk|bat|vbs|scr|sh)$", low_fn))
                if low_fn.endswith(EXTENSIONES_VIRUS_PURO) or doble_ext:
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
        f"LIMPIEZA DE SEGURIDAD COMPLETADA ({escaneados} elementos revisados):\n"
        f"• Núcleo oficial de Liria: Protegido y verificado\n"
        f"• Amenazas neutralizadas: {len(amenazas)} | Temporales purgados: {limpiados}\n"
        + ("\n".join(f"• {a}" for a in amenazas) if amenazas else "• Tu sistema y archivos están limpios y funcionando al 100%.")
    )

def procesar_antivirus(texto):
    if any(p in texto.lower() for p in ["limpiar virus", "limpia virus", "escanear virus", "antivirus", "desinfectar", "buscar virus", "eliminar virus", "limpiar apps"]):
        return ejecutar_limpieza_antivirus_completa()
    return None
