# GitHub'da Yayınlama (.exe ve .apk otomatik)

Bu depodaki iş akışları, GitHub sunucularında **senin bilgisayarın olmadan** uygulamayı derler.

## 1. Depoyu kendi hesabına taşı

- **Fork** düğmesi → kendi hesabına kopyala. (Ya da `git clone` + `git remote` ile kendi boş bir depoya taşı.)
- `Settings → General → Repository name` kısmından adını düzenle (örn. `jarvis-ai`).

## 2. Actions'ı aç

- Depo → **Actions** sekmesi → **I understand my workflows, enable them**.
- İlk çalıştırmayı elle tetiklemek için: **Actions → Windows EXE → Run workflow**.

## 3. .exe çıktısı

- İş tamamlanınca **Artifacts** bölümünden **Jarvis-Windows** indir (zip içinde `Jarvis.exe` var).
- **Releases**'e otomatik yüklemek için: `Settings → Actions → General → Workflow permissions → Read and write` seç.
- Ardından `git tag v1.0.0 && git push --tags` ile sürüm çıkar → Releases'e dosya düşer.

## 4. .apk / .aab çıktısı

- **Actions → Android APK + AAB → Run workflow**.
- Artifacts: `Jarvis-Android` → `app-debug.apk` (telefona doğrudan kurulur) ve `app-release.aab` (Play Store için).

### İmza anahtarı (isteğe bağlı ama önerilir)

CI otomatik olarak bir anahtar üretir ama **her derlemede yenisi** üretilirse Play Store güncellemesini reddeder.
Kendi anahtarını kullanmak için repo → **Settings → Secrets and variables → Actions → New repository secret**:

| Secret adı | Değer |
|---|---|
| `JARVIS_KEYSTORE_B64` | `base64 -i jarvis-release.keystore` çıktısı (tek satır) |
| `JARVIS_STORE_PASSWORD` | keystore parolası |
| `JARVIS_KEY_ALIAS` | anahtar takma adı (örn. jarvis) |
| `JARVIS_KEY_PASSWORD` | anahtar parolası |

Bu anahtarı **mutlaka** bir yere kaydet; Play Store'a her yüklemede aynı anahtar gerekir.

## 5. Gizlilik sayfası (Play Store için)

- Depo → **Settings → Pages → Source: GitHub Actions**.
- **Actions → Gizlilik Sayfası → Run workflow**.
- Yayınlanan adres: `https://<kullanici>.github.io/<repo>/` → Play Store'da bu adresi gir.

## 6. Sürüm numarası

- `package.json` içindeki `"version"` alanını güncelle (örn. 1.0.1).
- Android sürüm kodu CI'da otomatik artar; Play Store her yüklemede artmasını ister.

## 7. Kimlik değiştirme

- `capacitor.config.json` içinde `appId` alanını kendi paket adın yap (örn. `com.seninadi.jarvis`) — Play Store'da benzersiz olmalı.
- Uygulama adı: `appName`.