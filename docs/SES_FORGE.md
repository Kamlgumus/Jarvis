# Ses Atölyesi — Dünyada Olmayan Bir Ses

Jarvis'in sesi iki katmandan oluşur:

1. **Temel ses** (nereden konuştuğu)
2. **Ses imzası işlemesi** (nasıl konuştuğu — burada dünyada başka yerde olmayan kısım)

## İmza zinciri

| Aşama | Teknik | Ne değiştirir |
|---|---|---|
| Ton kaydırma | Resampling + zaman esnetme (OLA) | Sesin perde tonunu değiştirir, süre korunur |
| Metalik | Halka modülasyonu (92 Hz taşıyıcı) | "Robotik metal" doku |
| Robotik | Comb echo + 165 Hz modülasyon | Bilgisayar kutusu hissi |
| Sıcaklık | Tek kutuplu alçak geçiren | Sesi yumuşatır / kalınlaştırır |
| Parlaklık | Yüksek geçiren | Sesi açar (bastan yükseltir) |

## Nasıl kullanılır

1. HUD'da **◉ (Ses Atölyesi)** düğmesine bas.
2. Kaydırıcılarla ton, hız, metalik, robotik, sıcaklık ve parlaklığı ayarla.
3. **Sesi Dene** → cevabı dinle.
4. Beğenmediysen ayarla, beğendiysen **Kaydet**.

Profiller `~/.jarvis/voices/` klasöründe saklanır. `jarvis-forge` varsayılan profildir;
istediğin kadar yeni profil oluşturabilirsin (her profilin ayrı adı olmalı).

## Tamamen yerel ses (Piper)

Daha da doğal ve internetsiz çalışan bir temel ses istersen:

1. Piper'ı indir: https://github.com/rhasspy/piper/releases (Windows için `piper_windows_amd64.zip`)
2. Ses modeli indir: https://huggingface.co/rhasspy/piper-voices (örn. `tr_TR-fazanser-medium`)
3. Model dosyasını `~/.jarvis/voices/piper/` klasörüne koy (ve `PIPER_MODEL` ortam değişkenini ayarla).
4. Piper çalıştırıcısını `~/.jarvis/bin/piper.exe` olarak koy ya da PATH'e ekle.

Artık ses üretimi tamamen yerel ve çevrimdışıdır.

## Ses tanıma (STT)

- **Masaüstü:** faster-whisper (yerel). Varsayılan model `tiny`; ilk kullanımda ~75 MB iner.
- **Telefon:** Android'in Web Speech motoru (Google) — internet gerekir.
- Kalıcı hafıza: `~/.jarvis/memory.json`