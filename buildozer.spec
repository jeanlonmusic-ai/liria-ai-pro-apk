[app]
title = Liria AI 1000x PRO
package.name = liria1000x
package.domain = org.liria.autonoma
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,npz
version = 1.0.5
requirements = python3,kivy==2.3.0,numpy==v1.26.4,pillow,requests,urllib3,certifi,android,pyjnius,plyer,wikipedia,beautifulsoup4
b_wa.bind(on_press=lambda *a: webbrowser.open(f"https://wa.me{PAGO_DATA['wa_num']}?text={urllib.parse.quote('Hola, envío comprobante para activar Liria AI 1000x PRO')}"))
fullscreen = 0

android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE,CAMERA,RECORD_AUDIO,VIBRATE,WAKE_LOCK,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,READ_MEDIA_IMAGES,POST_NOTIFICATIONS,QUERY_ALL_PACKAGES

android.api = 34
android.minapi = 24
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 0
