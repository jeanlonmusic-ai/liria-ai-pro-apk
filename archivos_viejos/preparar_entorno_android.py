import os
import re
import glob
import shutil

# 1. Versiones blindadas para el compilador NDK r25b de Android
DEPENDENCIAS_BLINDADAS = {
    "python3": "3.11.9",
    "hostpython3": "3.11.9",
    "kivy": "2.3.0",
    "numpy": "v1.26.4",
    "aiohttp": "3.10.11",
    "openssl": None,
    "sqlite3": None,
    "android": None,
    "pyjnius": None,
    "plyer": None,
    "pillow": None,
}

# 2. Librerías puras de Python (sin versión fija para que pip resuelva compatibilidad)
DEPENDENCIAS_ACTUALIZABLES = [
    "requests",
    "urllib3",
    "certifi",
    "wikipedia",
    "beautifulsoup4",
    "edge-tts",
]

def reparar_sistema_linux():
    print("--- [1/4] Verificando librerías del sistema en GitHub ---")
    ruta_lib = "/usr/lib/x86_64-linux-gnu"
    tinfo6 = os.path.join(ruta_lib, "libtinfo.so.6")
    tinfo5 = os.path.join(ruta_lib, "libtinfo.so.5")
    if os.path.exists(tinfo6) and not os.path.exists(tinfo5):
        os.system(f"sudo ln -sf {tinfo6} {tinfo5}")
        print("[OK] Enlace simbólico libtinfo.so.5 creado.")
    else:
        print("[OK] Librerías del sistema compatibles.")

def limpiar_python_incompatible():
    print("--- [2/4] Verificando cachés de Python incompatibles ---")
    rutas_build = glob.glob(".buildozer/android/platform/build-*/build/other_builds/python3*")
    for ruta in rutas_build:
        for carpeta in os.listdir(ruta):
            if "3.14" in carpeta or "3.13" in carpeta or "3.12" in carpeta:
                objetivo = os.path.join(ruta, carpeta)
                print(f"[LIMPIEZA] Eliminando caché incompatible: {objetivo}")
                shutil.rmtree(objetivo, ignore_errors=True)

def blindar_buildozer_spec(ruta_spec="buildozer.spec"):
    print("--- [3/4] Construyendo lista de dependencias blindada ---")
    reqs = []
    for pkg, ver in DEPENDENCIAS_BLINDADAS.items():
        reqs.append(f"{pkg}=={ver}" if ver else pkg)

    for pkg in DEPENDENCIAS_ACTUALIZABLES:
        reqs.append(pkg)

    cadena_reqs = ",".join(reqs)

    print(f"--- [4/4] Adaptando {ruta_spec} al entorno actual ---")
    with open(ruta_spec, "r", encoding="utf-8") as f:
        contenido = f.read()

    ajustes = {
        r"^requirements\s*=.*$": f"requirements = {cadena_reqs}",
        r"^android\.api\s*=.*$": "android.api = 34",
        r"^android\.minapi\s*=.*$": "android.minapi = 24",
        r"^android\.ndk\s*=.*$": "android.ndk = 25b",
        r"^android\.build_tools\s*=.*$": "android.build_tools = 34.0.0",
        r"^android\.archs\s*=.*$": "android.archs = arm64-v8a, armeabi-v7a",
        r"^log_level\s*=.*$": "log_level = 2",
    }

    for patron, reemplazo in ajustes.items():
        if re.search(patron, contenido, flags=re.MULTILINE):
            contenido = re.sub(patron, reemplazo, contenido, flags=re.MULTILINE)
        else:
            contenido += f"\n{reemplazo}\n"

    with open(ruta_spec, "w", encoding="utf-8") as f:
        f.write(contenido)

    print("[LISTO] buildozer.spec adaptado y blindado.")

if __name__ == "__main__":
    reparar_sistema_linux()
    limpiar_python_incompatible()
    blindar_buildozer_spec()
