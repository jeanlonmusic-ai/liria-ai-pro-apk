[app]
title = Liria AI 1000x PRO
package.name = liria1000x
package.domain = org.liria.autonoma
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,npz
source.exclude_dirs = tests, bin, .git, .github, .buildozer, archivos_viejos, backup_urls_fix, cuarentena_virus, boveda_respaldo_cliente, build_apk_blindado, tmp_liria, salidas_liria, p4a-recipes
source.exclude_patterns = fix_*.py, reparar_*.py, adaptar_*.py, solucionar_*.py, proteger_codigo.py, generar_identidad_visual.py, limpiar_no_conectados.py, *.md, LICENSE
version = 1.1.0

requirements = python3==3.11.9,hostpython3==3.11.9,kivy==2.3.0,numpy==v1.26.4,pillow,requests,urllib3,certifi,openssl,sqlite3,android,pyjnius,plyer,beautifulsoup4,soupsieve

orientation = portrait
services = liriaservice:servicio_liria.py:foreground:sticky
fullscreen = 0

icon.filename = %(source.dir)s/icon.png
presplash.filename = %(source.dir)s/presplash.png
icon.adaptive_foreground.filename = %(source.dir)s/icon_fg.png
icon.adaptive_background.filename = %(source.dir)s/icon_bg.png
android.presplash_color = #080d18

android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE,CAMERA,RECORD_AUDIO,MODIFY_AUDIO_SETTINGS,BLUETOOTH,BLUETOOTH_SCAN,BLUETOOTH_CONNECT,VIBRATE,WAKE_LOCK,RECEIVE_BOOT_COMPLETED,FOREGROUND_SERVICE,FOREGROUND_SERVICE_DATA_SYNC,FOREGROUND_SERVICE_SPECIAL_USE,POST_NOTIFICATIONS,CALL_PHONE,SET_ALARM,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,READ_MEDIA_IMAGES,READ_MEDIA_VIDEO,READ_MEDIA_AUDIO,SYSTEM_ALERT_WINDOW,QUERY_ALL_PACKAGES
android.manifest.intent_filters = 
android.extra_manifest_xml = <queries><intent><action android:name="android.intent.action.TTS_SERVICE" /></intent><intent><action android:name="android.speech.RecognitionService" /></intent></queries>

android.api = 34
android.minapi = 24
android.ndk = 25b
android.build_tools = 34.0.0
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True
android.accept_sdk_license = True
android.boot_completed = True
android.wakelock = True
android.uses_cleartext_traffic = True
android.request_legacy_external_storage = True
android.extract_native_libs = True
android.large_heap = True
android.hardware_accelerated = True
android.launch_mode = singleTask
android.softinput_mode = adjustResize
android.activity_config_changes = keyboardHidden,orientation,screenSize,screenLayout,smallestScreenSize
android.no-byte-compile-python = False

p4a.branch = master

[buildozer]
log_level = 2
warn_on_root = 0
