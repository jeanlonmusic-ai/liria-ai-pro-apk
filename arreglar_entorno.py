import glob
import os
import shutil
import site
import sys

def configurar_sitecustomize():
    # 1. Borrar cualquier venv roto previo si existe
    for venv_viejo in glob.glob(".buildozer/**/venv", recursive=True):
        shutil.rmtree(venv_viejo, ignore_errors=True)

    # 2. Codigo que se ejecutara automaticamente al iniciar CUALQUIER proceso Python
    hook_code = f'''import os, shutil, subprocess, sys

# A) Si este proceso se esta ejecutando dentro del venv de p4a y su pip esta roto, repararlo antes de importar pip
if "build/venv" in sys.prefix:
    sp = os.path.join(sys.prefix, "lib", f"python{{sys.version_info.major}}.{{sys.version_info.minor}}", "site-packages")
    marker = os.path.join(sp, ".pip_reparado")
    if os.path.isdir(sp) and not os.path.exists(marker):
        for item in os.listdir(sp):
            if item.startswith("pip"):
                ruta = os.path.join(sp, item)
                if os.path.isdir(ruta):
                    shutil.rmtree(ruta, ignore_errors=True)
                else:
                    os.remove(ruta)
        subprocess.check_call([
            "{sys.executable}", "-m", "pip", "install", "--no-cache-dir",
            "--target", sp, "pip==24.2", "setuptools==69.5.1", "wheel==0.43.0"
        ])
        with open(marker, "w") as f:
            f.write("ok")
'''

    # 3. Instalar sitecustomize.py en TODAS las rutas site-packages (sistema + ~/.local)
    rutas = list(site.getsitepackages()) + [site.getusersitepackages()]
    for ruta in rutas:
        if os.path.isdir(ruta):
            destino = os.path.join(ruta, "sitecustomize.py")
            with open(destino, "w", encoding="utf-8") as f:
                f.write(hook_code)
            print(f"Hook instalado en: {destino}")

if __name__ == "__main__":
    configurar_sitecustomize()
