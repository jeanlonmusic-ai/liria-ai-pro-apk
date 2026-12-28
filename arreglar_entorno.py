import glob
import os
import shutil
import stat
import sys

def parchear_todo():
    # 1. Borrar cualquier venv roto guardado en la cache de .buildozer
    for venv_viejo in glob.glob(".buildozer/**/venv", recursive=True):
        print(f"Borrando venv cacheado corrupto: {venv_viejo}")
        shutil.rmtree(venv_viejo, ignore_errors=True)

    # 2. Reemplazar el modulo virtualenv en site-packages para que use venv nativo + pip==24.2
    import virtualenv
    venv_pkg_dir = os.path.dirname(virtualenv.__file__)
    main_py = os.path.join(venv_pkg_dir, "__main__.py")
    init_py = os.path.join(venv_pkg_dir, "__init__.py")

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
    with open(main_py, "w", encoding="utf-8") as f:
        f.write(codigo_limpio)
    with open(init_py, "w", encoding="utf-8") as f:
        f.write(codigo_limpio)

    # 3. Mantener el wrapper del ejecutable virtualenv por si acaso
    venv_bin = shutil.which("virtualenv")
    if venv_bin:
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

    print("Cache de venv limpiada y virtualenv reemplazado con venv nativo + pip==24.2")

if __name__ == "__main__":
    parchear_todo()
