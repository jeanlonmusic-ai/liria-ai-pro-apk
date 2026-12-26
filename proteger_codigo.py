import os
import subprocess
import sys

# Instalar python-minifier automaticamente si no esta instalado
try:
    import python_minifier
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "python-minifier"])
    import python_minifier

EXCEPCIONES = {"proteger_codigo.py", "adaptar_proyecto_github.py"}

def proteger_todo():
    archivos_protegidos = 0
    for raiz, dirs, archivos in os.walk("."):
        # Ignorar carpetas ocultas o temporales
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("bin", "__pycache__")]
        
        for archivo in archivos:
            if archivo.endswith(".py") and archivo not in EXCEPCIONES:
                ruta = os.path.join(raiz, archivo)
                try:
                    with open(ruta, "r", encoding="utf-8") as f:
                        codigo_original = f.read()
                    
                    codigo_ofuscado = python_minifier.minify(
                        codigo_original,
                        rename_locals=True,
                        rename_globals=False,
                        remove_literal_statements=True,
                        combine_imports=True
                    )
                    
                    with open(ruta, "w", encoding="utf-8") as f:
                        f.write(codigo_ofuscado)
                    
                    print(f"[OK] Protegido: {ruta}")
                    archivos_protegidos += 1
                except Exception as e:
                    print(f"[ERROR] No se pudo proteger {ruta}: {e}")

    print(f"\nProceso terminado. Total de archivos protegidos: {archivos_protegidos}")

if __name__ == "__main__":
    proteger_todo()
