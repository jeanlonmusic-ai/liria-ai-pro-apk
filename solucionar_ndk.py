import os
import re
import shutil

print("=== INICIANDO REPARACIÓN DE NDK PARA LIBTHORVG ===")

# 1. Borrar el NDK r25b incompatible si está en caché
ruta_ndk_viejo = os.path.expanduser("~/.buildozer/android/platform/android-ndk-r25b")
if os.path.exists(ruta_ndk_viejo):
    shutil.rmtree(ruta_ndk_viejo, ignore_errors=True)
    print("-> NDK r25b eliminado.")

# 2. Borrar la carpeta de compilación fallida actual (.buildozer en el proyecto)
if os.path.exists(".buildozer"):
    shutil.rmtree(".buildozer", ignore_errors=True)
    print("-> Carpeta .buildozer local limpiada.")

# 3. Modificar buildozer.spec para usar NDK 28c y rama develop
archivo_spec = "buildozer.spec"
if os.path.exists(archivo_spec):
    with open(archivo_spec, "r", encoding="utf-8") as f:
        contenido = f.read()

    # Reemplazar o agregar android.ndk = 28c
    if re.search(r"^\s*#?\s*android\.ndk\s*=", contenido, flags=re.MULTILINE):
        contenido = re.sub(
            r"^\s*#?\s*android\.ndk\s*=.*$",
            "android.ndk = 28c",
            contenido,
            flags=re.MULTILINE,
        )
    else:
        contenido += "\nandroid.ndk = 28c\n"

    # Reemplazar o agregar p4a.branch = develop
    if re.search(r"^\s*#?\s*p4a\.branch\s*=", contenido, flags=re.MULTILINE):
        contenido = re.sub(
            r"^\s*#?\s*p4a\.branch\s*=.*$",
            "p4a.branch = develop",
            contenido,
            flags=re.MULTILINE,
        )
    else:
        contenido += "\np4a.branch = develop\n"

    with open(archivo_spec, "w", encoding="utf-8") as f:
        f.write(contenido)
    print("-> buildozer.spec actualizado correctamente a NDK 28c.")
else:
    print("-> ADVERTENCIA: No se encontró buildozer.spec en esta carpeta.")

print("=== REPARACIÓN FINALIZADA ===")
