# Gizlilik Politikasi — J.A.R.V.I.S

**Son güncelleme:** 1 Ocak 2026

J.A.R.V.I.S (bundan sonra "Uygulama") açık kaynaklı, kişisel bir yapay zeka asistanıdır.
Uygulama, kullanıcının kendi cihazında çalışır ve toplanan verileri üçüncü taraflara satmaz, paylaşmaz.

## 1. Uygulama ne toplar?

- **Yazışmalar:** Sohbet geçmişi yalnızca kendi bilgisayarında, `~/.jarvis/memory.json` dosyasında saklanır.
- **Notlar:** "Hatırla" dediğin bilgiler aynı dosyaya yazılır.
- **API anahtarları:** Yalnızca cihazında saklanır (`~/.jarvis/config.json`). Hiçbir sunucumuza gönderilmez.
- **Ses kayıtları:** Mikrofon kayıtları geçici dosyalara yazılır, işlendikten sonra silinir.

## 2. Veriler ne zaman cihazdan çıkar?

Sadece sen bir istek yaptığında ve bir AI motoruna bağlıysan:

- Yazdığın mesaj ve sohbet bağlamı seçtiğin AI sağlayıcısına (Google Gemini, OpenRouter, Groq) gönderilir.
- Bu sağlayıcıların kendi gizlilik politikaları geçerlidir.
- **Yerel mod** (Ollama / LM Studio) seçersen hiçbir şey dışarı çıkmaz.

## 3. Reklam veya takip

- Uygulama reklam içermez.
- Analitik, izleme pikseli veya telemetri SDK'sı yoktur.
- Uygulama çevrimdışı çalışabilir (yalnızca AI motoru ve ses üretimi için internet gerekir).

## 4. Kamera ve mikrofon

- Mikrofon yalnızca sen kayıt başlattığında kullanılır (HUD'daki mikrofon düğmesi veya Alt+Boşluk).
- Kamera izni istenmez ve kullanılmaz.

## 5. Üçüncü taraf servisler

| Servis | Ne zaman | Ne gönderilir |
|---|---|---|
| Google Gemini API | Sohbet | Mesaj metni |
| OpenRouter | Sohbet | Mesaj metni |
| Groq | Sohbet | Mesaj metni |
| Edge TTS (Microsoft) | Sesli cevap | Okunacak metin |
| wttr.in | Hava durumu | Şehir adı |
| Google News RSS | Haberler | Konu başlığı |
| Wikipedia | Arama | Arama sorgusu |

## 6. Verilerini silmek

- Sohbet ve notlar: `~/.jarvis/memory.json` dosyasını sil.
- Tüm ayarlar ve anahtarlar: `~/.jarvis` klasörünü sil.

## 7. Çocuklar

Uygulama 13 yaş altı kullanıcılar için tasarlanmamıştır.

## 8. Değişiklikler

Bu politika her sürümde güncellenebilir; değişiklikler depodaki `PRIVACY.md` dosyasında görünür.

## 9. İletişim

Sorular ve talepler için depo üzerinden iletişim kur.