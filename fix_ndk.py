import os
import shutil

# 1. Eliminar la carpeta del NDK antiguo si existe en caché
ndk_viejo = os.path.expanduser("~/.buildozer/android/platform/android-ndk-r25b")
if os.path.exists(ndk_viejo):
    shutil.rmtree(ndk_viejo)
    print("NDK r25b eliminado.")

# 2. Actualizar buildozer.spec
spec_file = "buildozer.spec"
if os.path.exists(spec_file):
    with open(spec_file, "r", encoding="utf-8") as f:
        lineas = f.readlines()

    nuevas_lineas = []
    ndk_actualizado = False
    branch_actualizado = False

    for linea in lineas:
        if linea.strip().startswith("android.ndk ="):
            nuevas_lineas.append("android.ndk = 28c\n")
            ndk_actualizado = True
        elif linea.strip().startswith("p4a.branch ="):
            nuevas_lineas.append("p4a.branch = develop\n")
            branch_actualizado = True
        else:
            nuevas_lineas.append(linea)

    # Si no existían las líneas, las agrega al final de la sección [app]
    if not ndk_actualizado:
        nuevas_lineas.append("\nandroid.ndk = 28c\n")
    if not branch_actualizado:
        nuevas_lineas.append("p4a.branch = develop\n")

    with open(spec_file, "w", encoding="utf-8") as f:
        f.writelines(nuevas_lineas)
    print("buildozer.spec actualizado con NDK 28c.")
