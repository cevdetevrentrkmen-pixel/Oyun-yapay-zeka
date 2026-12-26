[app]

# Uygulama adı ve paket kimliği
title = Karen Maske
package.name = karenmaske
package.domain = org.cevdet.karenmaske

# Ana kaynak kodun bulunduğu dizin ve dahil edilecek uzantılar
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json

# Sürüm
version = 0.1

# Gerekli Python paketleri
requirements = python3,kivy

# Yönelim (portrait veya landscape)
orientation = portrait

# Tam ekran (0: kapalı, 1: açık)
fullscreen = 0

# Android izinleri (oda tabanlı bağlantı ve sesli özellikler için)
android.permissions = INTERNET,RECORD_AUDIO

# Android API ve NDK başlangıç değerleri
android.api = 33
android.minapi = 21
android.ndk = 25b

[buildozer]

# Log seviyesi (0, 1 veya 2)
log_level = 2
warn_on_root = 1
