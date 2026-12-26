import os
import glob
import zipfile
from datetime import datetime
from kivy.utils import platform

def obtener_carpeta_descargas():
    if platform == "android":
        ruta = "/storage/emulated/0/Download"
        if os.path.exists(ruta):
            return ruta
    return os.path.expanduser("~")

def crear_respaldo_liria():
    destino_dir = obtener_carpeta_descargas()
    fecha = datetime.now().strftime("%Y%m%d_%H%M%S")
    nombre_zip = f"Respaldo_Liria_AI_{fecha}.zip"
    ruta_zip = os.path.join(destino_dir, nombre_zip)

    archivos_a_guardar = glob.glob("*.json") + glob.glob("*.npz")
    if not archivos_a_guardar:
        return False, "No hay archivos de memoria o datos para respaldar."

    try:
        with zipfile.ZipFile(ruta_zip, "w", zipfile.ZIP_DEFLATED) as zf:
            for archivo in archivos_a_guardar:
                zf.write(archivo)
        return True, f"Respaldo guardado en Descargas: {nombre_zip}"
    except Exception as e:
        return False, f"Error al crear respaldo: {e}"

def restaurar_respaldo_liria(ruta_zip):
    if not os.path.exists(ruta_zip):
        return False, "El archivo de respaldo no existe."

    try:
        with zipfile.ZipFile(ruta_zip, "r") as zf:
            for nombre in zf.namelist():
                if nombre.endswith((".json", ".npz")) and ".." not in nombre:
                    zf.extract(nombre, ".")
        return True, "Memoria y configuraciones de Liria restauradas con éxito."
    except Exception as e:
        return False, f"Error al restaurar respaldo: {e}"
