# -*- coding: utf-8 -*-
import os
import glob

def before_apk_assemble(toolchain):
    patrones = [
        ".buildozer/android/platform/build-*/dists/*/src/main/AndroidManifest.xml",
        ".buildozer/android/platform/build-*/dists/*/AndroidManifest.xml",
    ]
    manifest_files = []
    for pat in patrones:
        manifest_files.extend(glob.glob(pat))

    bloque_queries = (
        "\n    <queries>\n"
        "        <intent>\n"
        '            <action android:name="android.intent.action.TTS_SERVICE" />\n'
        "        </intent>\n"
        "        <intent>\n"
        '            <action android:name="android.speech.RecognitionService" />\n'
        "        </intent>\n"
        "    </queries>\n"
    )

    for manifest_path in set(manifest_files):
        if not os.path.exists(manifest_path):
            continue
        with open(manifest_path, "r", encoding="utf-8") as f:
            xml = f.read()
        if "android.intent.action.TTS_SERVICE" not in xml and "<application" in xml:
            xml = xml.replace("<application", bloque_queries + "    <application", 1)
            with open(manifest_path, "w", encoding="utf-8") as f:
                f.write(xml)
