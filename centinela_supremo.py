import os

def defensa_suprema_arranque():
    return True, "Defensa Suprema Activa"

def activar_pantalla_antiespia():
    return True

def escanear_codigo_antivirus(ruta):
    if not os.path.exists(ruta):
        return False, "Archivo no encontrado"
    try:
        contenido = open(ruta, "r", encoding="utf-8", errors="ignore").read()
        for firma in ("rm -rf /", "shutil.rmtree('/'", "os.system('rm -rf"):
            if firma in contenido:
                return False, f"Firma peligrosa detectada: {firma}"
        return True, "Código limpio"
    except Exception as e:
        return False, str(e)
