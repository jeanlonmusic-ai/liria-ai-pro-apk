import glob
import os
import shutil
import subprocess
import sys

def limpiar_y_reparar():
    # 1. Borrar cualquier venv roto previo en .buildozer
    for venv_viejo in glob.glob(".buildozer/**/venv", recursive=True):
        print(f"Eliminando venv roto: {venv_viejo}")
        shutil.rmtree(venv_viejo, ignore_errors=True)

    # 2. Borrar la cache corrupta de virtualenv (donde saca el pip mezclado)
    rutas_cache = [
        os.path.expanduser("~/.local/share/virtualenv"),
        os.path.expanduser("~/.cache/pip"),
        os.path.expanduser("~/.cache/virtualenv"),
    ]
    for c in rutas_cache:
        if os.path.exists(c):
            print(f"Eliminando cache corrupta: {c}")
            shutil.rmtree(c, ignore_errors=True)

    # 3. Reinstalar virtualenv y pip limpios en el runner
    subprocess.check_call([
        sys.executable, "-m", "pip", "install", "--no-cache-dir", "--force-reinstall",
        "pip==24.2", "virtualenv==20.26.6"
    ])

    # 4. Pre-generar la semilla limpia de virtualenv con pip==24.2
    subprocess.check_call([
        sys.executable, "-m", "virtualenv", "--pip", "24.2", "--reset-app-data", "/tmp/test_venv_limpio"
    ])
    shutil.rmtree("/tmp/test_venv_limpio", ignore_errors=True)
    print("Entorno y semilla de virtualenv reparados al 100%.")

if __name__ == "__main__":
    limpiar_y_reparar()
