# Google Play Store'a Yayınlama

## Gereksinimler

1. **Google Play Developer hesabı** — 25 USD tek seferlik ücret. Kayıt: https://play.google.com/console
2. **Uygulama paket adı** benzersiz olmalı (`capacitor.config.json` → `appId`).
3. **Gizlilik politikası** URL'si (GitHub Pages ile ücretsiz): [docs/GITHUB_YAYIN.md](GITHUB_YAYIN.md) bölüm 5.
4. **İmzalı AAB** (CI otomatik üretir).

## Adımlar

1. Play Console → **Uygulama oluştur** → ad, dil, ücretsiz/ücretli, uygulama tipi.
2. **Mağaza girişi**: kısa açıklama, uzun açıklama, ikon (512×512 PNG), özellik görseli (1024×500).
3. **Gizlilik politikası** → GitHub Pages adresini yapıştır.
4. **Uygulama erişimi**: Uygulamanın hiçbir kısıtı olmadığını belirt.
5. **Reklam**: yok (uygun seçenekleri işaretle).
6. **Hedef kitle ve içerik**: uygun yaş aralığını seç.
7. **Uygulama yayınlandır**: **Testler → Dahili test** (en hızlı yol) veya **Üretim → Kanal oluştur**.
8. **CI'dan AAB yükle**:
   - `Actions → Android APK + AAB` → çalıştır.
   - Artifacts → `Jarvis-Android` → `app-release.aab` indir.
   - Play Console → **Üretim → Sürüm oluştur** → AAB yükle.
9. İnceleme (1-7 gün). Onaylanınca **Yayınla**.

## Sürüm güncelleme

- `package.json` → version'u artır (örn. 1.0.1).
- İmza anahtarını aynı tut (secrets'ta).
- CI'yi tekrar çalıştır, yeni AAB'ı yükle.

## Mağaza metinleri

[store/magaza-listesi.md](store/magaza-listesi.md) dosyasında hazır metinler var.

## Daha kolay alternatif: APK dağıtımı

Play Store hesabı istemiyorsan APK'yı doğrudan dağıtabilirsin:
- **GitHub Releases** → APK'yı yükle → indirenler telefona kurar.
- **Telefonda "Bilinmeyen kaynaklardan yükleme"** iznini açman gerekir.

## İpuçları

- **Data safety (veri güvenliği) formu**: uygulama veri toplamıyor, sadece kullanıcının girdiği metni seçtiği AI servisine gönderiyor → "No data collected" seç, açıklamaya bunu yaz.
- **İzinler**: mikrofon isteği var; açıklamada "sesli komut için mikrofon kullanılır" yaz.
- Uygulama simge dosyaları: `assets/icons/icon-512.png` hazır.