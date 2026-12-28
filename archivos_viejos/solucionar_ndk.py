import os
import re
import shutil

print("=== INICIANDO REPARACIÓN DE NDK, KIVY Y DEPENDENCIAS ===")

ruta_ndk_viejo = os.path.expanduser("~/.buildozer/android/platform/android-ndk-r25b")
if os.path.exists(ruta_ndk_viejo):
    shutil.rmtree(ruta_ndk_viejo, ignore_errors=True)
    print("-> NDK r25b eliminado.")

archivo_spec = "buildozer.spec"
if os.path.exists(archivo_spec):
    with open(archivo_spec, "r", encoding="utf-8") as f:
        contenido = f.read()

    contenido = contenido.replace("kivy==2.2.1", "kivy==2.3.1")
    contenido = contenido.replace(",wikipedia", "").replace("wikipedia,", "")

    if re.search(r"^\s*#?\s*android\.ndk\s*=", contenido, flags=re.MULTILINE):
        contenido = re.sub(
            r"^\s*#?\s*android\.ndk\s*=.*$",
            "android.ndk = 28c",
            contenido,
            flags=re.MULTILINE,
        )
    else:
        contenido += "\nandroid.ndk = 28c\n"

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
    print("-> buildozer.spec actualizado (NDK 28c + Kivy 2.3.1 + sin wikipedia).")

print("=== REPARACIÓN FINALIZADA ===")
