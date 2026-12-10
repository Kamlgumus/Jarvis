# Telefon ↔ Bilgisayar Bağlantısı

Telefonundaki JARVIS uygulaması, aynı Wi-Fi ağında bilgisayarındaki Jarvis'e bağlanıp
onun adına komut gönderebilir. Böylece telefondan konuşup bilgisayarın sesinden cevap alırsın.

## Adımlar

1. Bilgisayarında Jarvis açık olsun ve **⇄ Bağlantı** ekranına gir.
2. Ekranda görünen adresi not al (örn. `http://192.168.1.20:8765`).
3. Telefonda JARVIS uygulamasını aç → **⇄** düğmesi.
4. **Çalışma modu** → **Bilgisayara bağlan (Wi-Fi)**.
5. **Bilgisayar adresi** kutusuna adresi yaz → **Kaydet**.
6. Telefonu ve bilgisayarı aynı ağa bağla (ev Wi-Fi'si gibi).

## Güvenlik kodu (isteğe bağlı ama önerilir)

- Bilgisayar → **⚙ Ayarlar** → **Bağlantı kodu** kutusuna bir kod yaz (örn. `jarvis2026`).
- Telefonda **⇄** ekranında aynı kodu gir → **Kaydet**.
- Kod olmadan ağdaki diğer cihazlar Jarvis'e bağlanamaz.

## Modlar

| Mod | Ne zaman | Gereken |
|---|---|---|
| Otomatik | Telefonda adres tanımlıysa bağlantı, değilse bulut | — |
| Bilgisayar (yerel sunucu) | Tarayıcıdan masaüstü arayüzü | Jarvis çalışıyor |
| Bulut (kendi anahtarın) | Telefon kendi başına çalışsın | Gemini anahtarı |
| Bilgisayara bağlan (Wi-Fi) | Uzaktan kontrol | Aynı Wi-Fi + adres |

## Sorun giderme

| Belirti | Çözüm |
|---|---|
| "Bağlantı hatası" | Aynı ağ mı? Windows Güvenlik Duvarı'nda 8765 portuna izin ver |
| Ses gelmiyor | Bilgisayarın sesi açık mı? Jarvis büyük sesli modda çalışıyor mu? |
| Cevap geç geliyor | Bilgisayar uykudaysa uyandır |