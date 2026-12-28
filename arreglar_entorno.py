import glob
import os
import shutil
import site
import stat
import sys

def parchear_todo():
    # 1. Borrar cualquier venv roto guardado en la cache de .buildozer
    for venv_viejo in glob.glob(".buildozer/**/venv", recursive=True):
        print(f"Borrando venv cacheado corrupto: {venv_viejo}")
        shutil.rmtree(venv_viejo, ignore_errors=True)

    # 2. Localizar TODAS las carpetas site-packages (incluyendo ~/.local)
    rutas_site = list(site.getsitepackages()) + [site.getusersitepackages()]
    for ruta in rutas_site:
        if not os.path.exists(ruta):
            continue

        # A) Reemplazar cualquier paquete virtualenv instalado en esa ruta
        venv_pkg_dir = os.path.join(ruta, "virtualenv")
        if os.path.isdir(venv_pkg_dir):
            codigo_limpio = f'''import os, shutil, subprocess, sys

def cli_run(args, setup_logging=True):
    target = None
    for a in args:
        if not str(a).startswith("-"):
            target = str(a)
    if not target:
        target = "venv"
    if os.path.exists(target):
        shutil.rmtree(target, ignore_errors=True)
    subprocess.check_call(["{sys.executable}", "-m", "venv", target])
    pip_bin = os.path.join(target, "bin", "pip")
    subprocess.check_call([pip_bin, "install", "--upgrade", "pip==24.2", "setuptools==69.5.1", "wheel==0.43.0"])

if __name__ == "__main__":
    cli_run(sys.argv[1:])
'''
            for nombre in ("__main__.py", "__init__.py"):
                with open(os.path.join(venv_pkg_dir, nombre), "w", encoding="utf-8") as f:
                    f.write(codigo_limpio)
            print(f"Parcheado virtualenv en: {venv_pkg_dir}")

    # 3. Parchear directamente build.py de python-for-android si ya existe en .buildozer
    for p4a_build in glob.glob(".buildozer/**/pythonforandroid/build.py", recursive=True):
        with open(p4a_build, "r", encoding="utf-8") as f:
            contenido = f.read()
        if "pip install -U pip" in contenido:
            contenido_nuevo = contenido.replace(
                "pip install -U pip",
                f"{sys.executable} -m pip --target $VIRTUAL_ENV/lib/python3.11/site-packages install --upgrade pip==24.2 setuptools==69.5.1 wheel==0.43.0 && pip --version"
            )
            with open(p4a_build, "w", encoding="utf-8") as f:
                f.write(contenido_nuevo)
            print(f"Parcheado directamente p4a build.py en: {p4a_build}")

    # 4. Wrapper para cualquier binario virtualenv en PATH
    for carpeta in os.environ.get("PATH", "").split(os.pathsep):
        venv_bin = os.path.join(carpeta, "virtualenv")
        if os.path.isfile(venv_bin):
            orig = f"{venv_bin}.orig"
            if not os.path.exists(orig):
                shutil.move(venv_bin, orig)
            script = f"""#!/bin/bash
TARGET=""
for arg in "$@"; do
    if [[ "$arg" != -* ]]; then
        TARGET="$arg"
    fi
done
rm -rf "$TARGET"
"{sys.executable}" -m venv "$TARGET"
"$TARGET/bin/pip" install --upgrade "pip==24.2" "setuptools==69.5.1" "wheel==0.43.0"
"""
            with open(venv_bin, "w", encoding="utf-8") as f:
                f.write(script)
            st = os.stat(venv_bin)
            os.chmod(venv_bin, st.st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)
            print(f"Wrapper aplicado en binario: {venv_bin}")

if __name__ == "__main__":
    parchear_todo()
