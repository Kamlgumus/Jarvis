# Kurulum Rehberi

## A) En kolay yol: Hazır .exe

1. GitHub → **Releases** → **Jarvis-Windows.zip** indir.
2. Zip'i aç ve `Jarvis.exe` dosyasını çalıştır.
3. Windows uyarısı çıkarsa: **Daha fazla bilgi → Yine de çalıştır**.

Gereksinimler: Windows 10/11 ve **Microsoft Edge WebView2** (Win10/11'de hazır gelir).

## B) Kaynak koddan çalıştırma

### Windows
~~~
git clone <repo-adresin> jarvis
cd jarvis
scripts\setup_windows.bat
start.bat
~~~

Ya da elle:
~~~
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-desktop.txt
pip install -r requirements-stt.txt
python -m jarvis app
~~~

### Linux / macOS
~~~
git clone <repo-adresin> jarvis
cd jarvis
chmod +x scripts/setup_linux.sh && ./scripts/setup_linux.sh
./start.sh
~~~

## C) Komut satırı kullanımı
~~~
python -m jarvis app      # masaüstü uygulaması
python -m jarvis serve    # sadece API + arayüz (tarayıcıdan aç)
python -m jarvis cli "hava durumu"   # tek seferlik sohbet
python -m jarvis talk     # mikrofonla konuş, cevabı dinle
~~~

## D) Ses tanıma modeli

Varsayılan model `tiny` (~75 MB) ve ilk sesli komutta otomatik iner.
Yerel ve hızlı istersen `base` veya `small` seç (Ayarlar → STT modeli).

## E) Sorun giderme

| Belirti | Çözüm |
|---|---|
| "Yapay zeka motoruna ulaşamadım" | Ayarlar'a API anahtarı gir, ya da Ollama'yı başlat |
| Mikrofon sesi algılamıyor | Windows → Ayarlar → Gizlilik → Mikrofon: masaüstü uygulamalarına izin ver |
| Ses gelmiyor | Ses motoru Edge TTS'e düşmüş olmalı; internet bağlantısını kontrol et |
| Windows "Koruma" uyarısı | Daha fazla bilgi → Yine de çalıştır (imzasız exe uyarısı) |
| Port 8765 dolu | Jarvis'i kapat veya Ayarlar'dan portu değiştir |

Günlükler: `~/.jarvis/jarvis.log`