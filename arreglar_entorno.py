import os
import shutil
import stat
import subprocess
import sys

def configurar_wrapper_virtualenv():
    venv_bin = shutil.which("virtualenv")
    if not venv_bin:
        print("No se encontro virtualenv, creando wrapper en /usr/local/bin/virtualenv")
        venv_bin = "/usr/local/bin/virtualenv"
    else:
        orig = f"{venv_bin}.orig"
        if not os.path.exists(orig):
            shutil.move(venv_bin, orig)

    python_exe = sys.executable
    script = f"""#!/bin/bash
TARGET=""
for arg in "$@"; do
    if [[ "$arg" != -* ]]; then
        TARGET="$arg"
    fi
done
"{python_exe}" -m venv "$TARGET"
"$TARGET/bin/pip" install --upgrade "pip==24.2" "setuptools==69.5.1" "wheel==0.43.0"
"""
    with open(venv_bin, "w", encoding="utf-8") as f:
        f.write(script)

    st = os.stat(venv_bin)
    os.chmod(venv_bin, st.st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)
    print(f"Wrapper limpio configurado en {venv_bin} usando {python_exe}")

if __name__ == "__main__":
    configurar_wrapper_virtualenv()
