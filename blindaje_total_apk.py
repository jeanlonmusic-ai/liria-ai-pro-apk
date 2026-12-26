import os
import re
import glob
import shutil

# Configuración maestra probada para NDK 25b + API 34 + Python 3.11.9
CONFIG_MAESTRA = {
    "kivy_version": "2.2.1",
    "requirements": (
        "python3==3.11.9,hostpython3==3.11.9,kivy==2.2.1,numpy==v1.26.4,"
        "aiohttp==3.10.11,openssl,sqlite3,android,pyjnius,plyer,pillow,"
        "requests,urllib3,certifi,wikipedia,beautifulsoup4,edge-tts"
    ),
    "api": "34",
    "minapi": "24",
    "ndk": "25b",
    "build_tools": "34.0.0",
    "archs": "arm64-v8a, armeabi-v7a",
    "p4a_branch": "develop",
    "p4a_extra_args": "--blacklist=libtheora,libthorvg",
}

def parchear_scripts_auxiliares():
    """Obliga a cualquier script del repo a usar kivy 2.2.1 y la blacklist correcta."""
    for script in ["preparar_entorno_android.py", "adaptar_proyecto_github.py"]:
        if os.path.exists(script):
            with open(script, "r", encoding="utf-8", errors="ignore") as f:
                contenido = f.read()

            nuevo = contenido.replace('"kivy": "2.3.0"', f'"kivy": "{CONFIG_MAESTRA["kivy_version"]}"')
            nuevo = nuevo.replace("kivy==2.3.0", f"kivy=={CONFIG_MAESTRA['kivy_version']}")
            nuevo = nuevo.replace("--blacklist=libtheora\n", f"{CONFIG_MAESTRA['p4a_extra_args']}\n")

            if nuevo != contenido:
                with open(script, "w", encoding="utf-8") as f:
                    f.write(nuevo)
                print(f"[BLINDAJE] Script actualizado: {script}")

def forzar_buildozer_spec(ruta="buildozer.spec"):
    """Sobrescribe las claves críticas de buildozer.spec para garantizar compilación."""
    if not os.path.exists(ruta):
        raise FileNotFoundError(f"No se encontró {ruta}")

    with open(ruta, "r", encoding="utf-8") as f:
        spec = f.read()

    reglas = {
        r"^requirements\s*=.*$": f"requirements = {CONFIG_MAESTRA['requirements']}",
        r"^android\.api\s*=.*$": f"android.api = {CONFIG_MAESTRA['api']}",
        r"^android\.minapi\s*=.*$": f"android.minapi = {CONFIG_MAESTRA['minapi']}",
        r"^android\.ndk\s*=.*$": f"android.ndk = {CONFIG_MAESTRA['ndk']}",
        r"^android\.build_tools\s*=.*$": f"android.build_tools = {CONFIG_MAESTRA['build_tools']}",
        r"^android\.archs\s*=.*$": f"android.archs = {CONFIG_MAESTRA['archs']}",
        r"^p4a\.branch\s*=.*$": f"p4a.branch = {CONFIG_MAESTRA['p4a_branch']}",
        r"^p4a\.extra_args\s*=.*$": f"p4a.extra_args = {CONFIG_MAESTRA['p4a_extra_args']}",
        r"^log_level\s*=.*$": "log_level = 2",
    }

    for patron, valor in reglas.items():
        if re.search(patron, spec, flags=re.MULTILINE):
            spec = re.sub(patron, valor, spec, flags=re.MULTILINE)
        else:
            spec += f"\n{valor}\n"

    with open(ruta, "w", encoding="utf-8") as f:
        f.write(spec)
    print("[BLINDAJE] buildozer.spec forzado con configuración maestra.")

def parchear_receta_libthorvg():
    """Evita el IndexError en libthorvg/__init__.py si p4a intenta cargarla."""
    rutas = glob.glob(".buildozer/**/pythonforandroid/recipes/libthorvg/__init__.py", recursive=True)
    for archivo in rutas:
        with open(archivo, "r", encoding="utf-8", errors="ignore") as f:
            codigo = f.read()
        if "glob(pattern)[0]" in codigo:
            codigo_parcheado = codigo.replace(
                "clang_lib_dir = glob(pattern)[0]",
                "matches = glob(pattern); clang_lib_dir = matches[0] if matches else ''"
            )
            with open(archivo, "w", encoding="utf-8") as f:
                f.write(codigo_parcheado)
            print(f"[BLINDAJE] Receta libthorvg parcheada: {archivo}")

def limpiar_caches_conflictivas():
    """Elimina restos de compilaciones previas de kivy 2.3.0 o libthorvg."""
    patrones = [
        ".buildozer/android/platform/build-*/build/other_builds/kivy*",
        ".buildozer/android/platform/build-*/build/other_builds/libthorvg*",
        ".buildozer/android/platform/build-*/dists/*",
    ]
    for patron in patrones:
        for ruta in glob.glob(patron):
            shutil.rmtree(ruta, ignore_errors=True)
            print(f"[LIMPIEZA] Caché eliminada: {ruta}")

if __name__ == "__main__":
    print("=== INICIANDO BLINDAJE TOTAL DE COMPILACIÓN APK ===")
    parchear_scripts_auxiliares()
    limpiar_caches_conflictivas()
    parchear_receta_libthorvg()
    forzar_buildozer_spec()
    print("=== BLINDAJE COMPLETADO CON ÉXITO ===")
