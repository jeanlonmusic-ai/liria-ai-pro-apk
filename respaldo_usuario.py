import os
import glob
import zipfile
from datetime import datetime
from rutas_sistema import CARPETA_DATOS, obtener_carpeta_descargas

def crear_respaldo_liria():
    destino_dir = obtener_carpeta_descargas()
    fecha = datetime.now().strftime("%Y%m%d_%H%M%S")
    nombre_zip = f"Respaldo_Liria_AI_{fecha}.zip"
    ruta_zip = os.path.join(destino_dir, nombre_zip)

    archivos_a_guardar = (
        glob.glob(os.path.join(CARPETA_DATOS, "*.json"))
        + glob.glob(os.path.join(CARPETA_DATOS, "*.npz"))
        + glob.glob(os.path.join(CARPETA_DATOS, "*.db"))
    )
    if not archivos_a_guardar:
        return False, "No hay archivos de memoria o datos para respaldar."

    try:
        with zipfile.ZipFile(ruta_zip, "w", zipfile.ZIP_DEFLATED) as zf:
            for archivo in archivos_a_guardar:
                zf.write(archivo, arcname=os.path.basename(archivo))
        return True, f"Respaldo guardado en Descargas/Liria_AI: {nombre_zip}"
    except Exception as e:
        return False, f"Error al crear respaldo: {e}"

def restaurar_respaldo_liria(ruta_zip):
    if not os.path.exists(ruta_zip):
        return False, "El archivo de respaldo no existe."

    try:
        with zipfile.ZipFile(ruta_zip, "r") as zf:
            for nombre in zf.namelist():
                base = os.path.basename(nombre)
                if base.endswith((".json", ".npz", ".db")) and ".." not in nombre:
                    zf.extract(nombre, CARPETA_DATOS)
        return True, "Memoria y configuraciones de Liria restauradas con éxito."
    except Exception as e:
        return False, f"Error al restaurar respaldo: {e}"

