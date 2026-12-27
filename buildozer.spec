[app]
title = Liria AI 1000x PRO
package.name = liria1000x
package.domain = org.liria.autonoma
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,npz
source.exclude_dirs = tests, bin, .git, .github, .buildozer, backup_urls_fix, cuarentena_virus, boveda_respaldo_cliente, build_apk_blindado, tmp_liria, salidas_liria, p4a-recipes
source.exclude_patterns = fix_*.py, reparar_*.py, adaptar_*.py, solucionar_*.py, proteger_codigo.py, generar_identidad_visual.py, *.md, LICENSE
version = 1.0.9

# Versiones fijadas y auditadas para evitar errores de compilacion en C en Android
requirements = python3==3.11.11,hostpython3==3.11.11,kivy==2.2.1,numpy==v1.26.4,pillow,requests,urllib3,certifi,openssl,sqlite3,android,pyjnius,plyer,beautifulsoup4,soupsieve,attrs==23.2.0,multidict==6.0.5,yarl==1.9.4,frozenlist==1.4.1,aiosignal==1.3.1,async-timeout==4.0.3,aiohttp==3.9.5,edge-tts

orientation = portrait
services = liriaservice:servicio_liria.py
fullscreen = 0

icon.filename = %(source.dir)s/icon.png
presplash.filename = %(source.dir)s/presplash.png

# Permisos completos para Android 14 (API 34): Camara, Multimedia, Voz, Superposicion y Control de Apps
android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE,CAMERA,RECORD_AUDIO,MODIFY_AUDIO_SETTINGS,BLUETOOTH,BLUETOOTH_CONNECT,VIBRATE,WAKE_LOCK,FOREGROUND_SERVICE,FOREGROUND_SERVICE_DATA_SYNC,POST_NOTIFICATIONS,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,READ_MEDIA_IMAGES,READ_MEDIA_VIDEO,READ_MEDIA_AUDIO,SYSTEM_ALERT_WINDOW,QUERY_ALL_PACKAGES

android.api = 34
android.minapi = 24
android.ndk = 26b
android.build_tools = 34.0.0
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True
android.accept_sdk_license = True

# --- CONFIGURACIÓN DE PYTHON-FOR-ANDROID (P4A) ---
p4a.branch = develop

[buildozer]
log_level = 2
warn_on_root = 0
