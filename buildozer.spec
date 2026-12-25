[app]
title = Liria AI 1000x PRO
package.name = liria1000x
package.domain = org.liria.autonoma
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,npz
version = 1.0.5
requirements = python3,kivy==2.3.0,numpy==1.26.4,pillow,requests,urllib3,certifi,android,pyjnius,plyer,wikipedia,beautifulsoup4,soupsieve
fullscreen = 0

android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE,CAMERA,RECORD_AUDIO

android.api = 34
android.minapi = 24
android.ndk = 25c
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True
android.accept_sdk_license = True
p4a.branch = develop
p4a.extra_args = --blacklist=libtheora,libthorvg

[buildozer]
log_level = 2
warn_on_root = 0
