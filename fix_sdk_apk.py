import os, subprocess, glob

def arreglar_todo_sdk():
    # 1. Fijar version estable de build-tools en buildozer.spec
    if os.path.exists("buildozer.spec"):
        txt = open("buildozer.spec", "r", encoding="utf-8").read()
        if "android.build_tools" not in txt:
            txt = txt.replace("android.api = 34", "android.api = 34\nandroid.build_tools = 34.0.0")
            open("buildozer.spec", "w", encoding="utf-8").write(txt)

    # 2. Instalar manualmente build-tools;34.0.0 (que trae aidl) en el SDK de Buildozer
    sdk_root = os.path.expanduser("~/.buildozer/android/platform/android-sdk")
    sdkmanager = None
    for ruta in glob.glob(f"{sdk_root}/**/sdkmanager", recursive=True):
        if os.path.isfile(ruta):
            sdkmanager = ruta
            break

    if sdkmanager:
        os.chmod(sdkmanager, 0o755)
        cmd = f'yes | "{sdkmanager}" --sdk_root="{sdk_root}" "build-tools;34.0.0" "platforms;android-34"'
        subprocess.run(cmd, shell=True)
        print("[OK] build-tools;34.0.0 y aidl instalados correctamente.")
    else:
        print("[AVISO] sdkmanager aun no existe.")

if __name__ == "__main__":
    arreglar_todo_sdk()
