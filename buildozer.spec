[app]

title = Liria AI 1000x PRO
package.name = liria1000x
package.domain = org.liria.autonoma

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,npz,wav,mp3,ttf,xml,md

version = 1.0.0

requirements = python3==3.11.9,kivy==2.3.0,numpy==1.26.4,pyjnius,android,requests,urllib3,certifi,charset-normalizer,idna

orientation = portrait
fullscreen = 0

android.permissions = INTERNET,ACCESS_NETWORK_STATE,RECORD_AUDIO,MODIFY_AUDIO_SETTINGS,VIBRATE,WAKE_LOCK,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE

android.api = 34
android.minapi = 24
android.ndk = 25b
android.accept_sdk_license = True
android.archs = arm64-v8a

android.extra_manifest_xml = extra_manifest.xml
android.allow_backup = True

p4a.branch = develop
p4a.extra_args = --blacklist=libtheora

[buildozer]

log_level = 2
warn_on_root = 1
