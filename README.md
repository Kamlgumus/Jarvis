# J.A.R.V.I.S — Kişisel Yapay Zeka Asistanı

Bilgisayarında çalışan, **sözünü dinleyen**, **ekranı ve uygulamaları kontrol eden**, **kendi özel sesiyle** konuşan yapay zeka asistanı.
Windows için tek dosya `.exe`, telefon için `.apk`, tamamı **ücretsiz** ve **açık kaynak**.

![Jarvis HUD](docs/hud.png)

---

## 1. Bu ne işe yarar?

| Yetenek | Açıklama |
|---|---|
| Sesli komut | Mikrofonu konuş, yazıya dönüştürsün ve cevaplasın (yerel Whisper / Android Web Speech) |
| Özel ses | "Ses Atölyesi" ile dünyada başka hiçbir yerde olmayan bir tarz üret (ton, hız, metalik, robotik, sıcaklık) |
| Bilgisayar kontrolü | Uygulama aç, dosya aç, ekran görüntüsü al, ses ayarla, klavye yaz, kapat |
| Gerçek araçlar | Hava durumu, güncel haberler, web arama, Wikipedia, çeviri, hatırlatma, not tutma |
| Sürekli hafıza | "Bunu hatırla" de, sonra "ne hatırlamıştım?" diye sor |
| Telefon bağlantısı | Telefon, aynı Wi-Fi'da bilgisayarındaki Jarvis'e bağlanıp onun adına komut gönderebilir |
| Çoklu motor | Gemini, OpenRouter, Groq (ücretsiz) + Ollama / LM Studio (tamamen yerel) |

---

## 2. Hızlı başlangıç (bilgisayar)

### Adım 1 — Kurulum
1. [Releases](https://github.com/KULLANICI/jarvis/releases) sayfasından **Jarvis-Windows.zip** indir.
2. Zip'i aç, `Jarvis.exe`'yi masaüstüne koy.
3. Çift tıkla. İlk açılışta Windows "Koruma" uyarısı verebilir → **Daha fazla bilgi → Yine de çalıştır**.

> Kaynak kodla çalışacaksan: [docs/KURULUM.md](docs/KURULUM.md)

### Adım 2 — Ücretsiz yapay zeka anahtarı
1. [aistudio.google.com](https://aistudio.google.com/app/apikey) adresine gir, ücretsiz hesap aç.
2. **Create API key** → anahtarı kopyala.
3. Jarvis'te **⚙ Ayarlar** → API anahtarına yapıştır → **Kaydet**.

Ücretsiz alternatifler: OpenRouter (free modelleri) ve Groq. Karşılaştırma: [docs/API_ANAHTARLARI.md](docs/API_ANAHTARLARI.md)

### Adım 3 — Çalıştır
- **ÇALIŞTIR** butonuna bas ya da yazı yazıp Enter'a bas.
- Konuşmak için mikrofon butonuna bas (veya bilgisayarda **Alt + Boşluk**).

---

## 3. Ses Atölyesi — dünyada olmayan bir ses

Jarvis'in sesi birkaç katmandan oluşur ve hepsi **senin** kontrolünde:

| Katman | Ne yapar |
|---|---|
| Temel ses | Edge TTS (ücretsiz, doğal, Türkçe) veya yerel Piper |
| Ton (pitch) | ±8 yarım ton kaydırma |
| Hız | 0.6x – 1.6x |
| Metalik | Halka modülasyonu ile "robotik metal" doku |
| Robotik | Comb echo + yüksek frekans modülasyonu |
| Sıcaklık / parlaklık | Filtreleme ile yumuşak ya da keskin ton |

Ayarları değiştir, **Sesi Dene** ile dinle, beğenince **Kaydet**. `jarvis-forge` profili varsayılan olarak hazırdır.
Detaylar: [docs/SES_FORGE.md](docs/SES_FORGE.md)

---

## 4. Telefonu Jarvis'e bağlamak

1. Bilgisayarda **⇄ Bağlantı** ekranındaki adresi gör (örn. `http://192.168.1.20:8765`).
2. Telefonda JARVIS uygulamasını aç → **⇄** → modu **Bilgisayara bağlan (Wi-Fi)** seç → adresi yaz.
3. Aynı Wi-Fi ağında olmalısın.

Telefondan konuşup cevabı bilgisayarın sesinden duyabilir, bilgisayardaki uygulamaları uzaktan kontrol edebilirsin.
Detaylar: [docs/TELEFON_BAGLANTISI.md](docs/TELEFON_BAGLANTISI.md)

---

## 5. Kendi GitHub'ında yayınlama

Depoyu kendi hesabına taşı (Settings → Fork, ya da `git clone` + push). GitHub otomatik olarak **.exe** ve **.apk** derler:

| Dosya | Ne yapar |
|---|---|
| [.github/workflows/build-windows.yml](.github/workflows/build-windows.yml) | Windows EXE derler, Releases'e yükler |
| [.github/workflows/build-android.yml](.github/workflows/build-android.yml) | Debug APK + imzalı AAB derler |
| [.github/workflows/ci.yml](.github/workflows/ci.yml) | Testleri çalıştırır |
| [.github/workflows/pages.yml](.github/workflows/pages.yml) | Gizlilik politikası sayfasını yayınlar (Play Store için gerekli) |

Adım adım: [docs/GITHUB_YAYIN.md](docs/GITHUB_YAYIN.md) — Play Store: [docs/PLAY_STORE.md](docs/PLAY_STORE.md)

---

## 6. Ücretsiz kaynaklar

| Bileşen | Seçenek | Not |
|---|---|---|
| Yapay zeka | Gemini 2.5 Flash | Ücretsiz katman, günlük kota var |
| Yapay zeka | OpenRouter free modelleri | Llama 3.3 70B, DeepSeek, Gemma 3 |
| Yapay zeka | Groq | Çok hızlı, ücretsiz katman |
| Yapay zeka (yerel) | Ollama | İnternet yoksa; zayif PC'de 1-3B model |
| Ses üretimi | Edge TTS | Ücretsiz, doğal, Türkçe |
| Ses üretimi | Piper | Tamamen yerel; kurulum: docs/SES_FORGE.md |
| Ses tanıma | faster-whisper (tiny) | Yerel, ~75 MB indirme, ilk kullanımda iner |
| Ses tanıma | Android Web Speech | Telefonda tarayıcı üzerinden |

> Zayıf bilgisayar için: bulut modelleri varsayılandır; Ollama'yı sadece 1-3B modellerle ve "tamamen çevrimdışı" istiyorsan kullan.

---

## 7. Proje yapısı

~~~
jarvis/
├── jarvis/                # Python çekirdek
│   ├── brain.py           # Gemini / OpenRouter / Groq / Ollama / LM Studio
│   ├── agent.py           # araç seçme + çalıştırma döngüsü
│   ├── tools.py           # 27 aracın şeması ve güvenlik (onay) mantığı
│   ├── actions.py         # işletim sistemi aksiyonları (Windows/Linux/macOS)
│   ├── voice.py           # TTS + STT yöneticisi
│   ├── dsp.py             # ses imzası mühendisliği (metalik/robotik/ton)
│   ├── server.py          # FastAPI sunucu (HUD + API + WebSocket)
│   ├── desktop.py         # pywebview penceresi + push-to-talk
│   └── config.py          # ~/.jarvis/config.json
├── ui/                    # Neon HUD (saf HTML/CSS/JS, derleme yok)
├── desktop/               # PyInstaller girişi ve .spec
├── scripts/               # Kurulum, ikon, Android yaması betikleri
├── tests/                 # 18 otomatik test
└── docs/                  # Türkçe belgeler
~~~

---

## 8. Güvenlik

- Tehlikeli araçlar (dosya silme, kabuk komutu, kapatma) **onay istemeden çalışmaz**; HUD'da onay düğmesi çıkar.
- API anahtarları sadece bilgisayarında kalır (`~/.jarvis/config.json`), hiçbir yere gönderilmez.
- LAN modu açıksa isteğe bağlı **bağlantı kodu** ile korunur.
- Detaylı metin: [PRIVACY.md](PRIVACY.md)

---

## 9. Lisans

MIT — [LICENSE](LICENSE). Özgürce kullan, değiştir, dağıt.