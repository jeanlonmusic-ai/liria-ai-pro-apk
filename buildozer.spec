[app]
title = Liria AI 1000x PRO
package.name = liria1000x
package.domain = org.liria.autonoma
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,npz
source.exclude_dirs = tests, bin, .git, .github, .buildozer, backup_urls_fix, cuarentena_virus, boveda_respaldo_cliente, build_apk_blindado, tmp_liria, salidas_liria
source.exclude_patterns = fix_*.py, reparar_*.py, adaptar_*.py, solucionar_*.py, proteger_codigo.py, *.md, LICENSE
version = 1.0.8
requirements = python3,kivy==2.3.0,numpy==1.26.4,pillow,requests,urllib3,certifi,android,pyjnius,plyer,wikipedia,beautifulsoup4,edge-tts,aiohttp
orientation = portrait
services = liriaservice:servicio_liria.py
fullscreen = 0

# Icono y pantalla de carga (descomenta estas 2 lineas cuando subas icon.png y presplash.png)
# icon.filename = %(source.dir)s/icon.png
# presplash.filename = %(source.dir)s/presplash.png

android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE,CAMERA,RECORD_AUDIO,VIBRATE,WAKE_LOCK,FOREGROUND_SERVICE,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE

android.api = 34
android.minapi = 24
android.ndk = 25b
android.build_tools = 34.0.0
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 0
