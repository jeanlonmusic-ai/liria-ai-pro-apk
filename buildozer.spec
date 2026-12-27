[app]
title = Liria AI 1000x PRO
package.name = liria1000x
package.domain = org.liria.autonoma
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,npz
source.exclude_dirs = tests, bin, .git, .github, .buildozer, backup_urls_fix, cuarentena_virus, boveda_respaldo_cliente, build_apk_blindado, tmp_liria, salidas_liria, p4a-recipes
source.exclude_patterns = fix_*.py, reparar_*.py, adaptar_*.py, solucionar_*.py, proteger_codigo.py, generar_identidad_visual.py, *.md, LICENSE
version = 1.0.8

# Se agrega openssl y sqlite3 para asegurar HTTPS y peticiones de red sin fallos en Android
requirements = python3,kivy==2.3.0,numpy==v1.26.4,pillow,requests,urllib3,certifi,openssl,sqlite3,android,pyjnius,plyer,wikipedia,beautifulsoup4,edge-tts,aiohttp

orientation = portrait
services = liriaservice:servicio_liria.py
fullscreen = 0

icon.filename = %(source.dir)s/icon.png
presplash.filename = %(source.dir)s/presplash.png

# Permisos actualizados (incluye notificaciones y tipo de servicio en primer plano para Android 14 / API 34)
android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE,CAMERA,RECORD_AUDIO,VIBRATE,WAKE_LOCK,FOREGROUND_SERVICE,FOREGROUND_SERVICE_DATA_SYNC,POST_NOTIFICATIONS,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE

android.api = 34
android.minapi = 24
android.ndk = 25b
android.build_tools = 34.0.0
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True
android.accept_sdk_license = True

# --- CONFIGURACIÓN DE PYTHON-FOR-ANDROID (P4A) ---
# Usa la rama develop que corrige el error de pip (open_rich_spinner)
p4a.branch = develop

# Usa tu carpeta local de recetas (evita el fallo de Clang en libthorvg)
p4a.local_recipes = ./p4a-recipes

[buildozer]
log_level = 2
warn_on_root = 0
