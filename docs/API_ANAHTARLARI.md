# Ücretsiz Yapay Zeka Anahtarları

Hepsi ücretsiz katman sunar. Jarvis'te **Ayarlar → API anahtarı** kısmına yaz, **Kaydet** de.

## 1. Google Gemini (önerilen başlangıç)

- Adres: https://aistudio.google.com/app/apikey
- Ücretsiz model: `gemini-2.5-flash` (hızlı, güçlü, araç çağırma destekli).
- Avantaj: İlk etkinleştirmede tüm araçlar (uygulama açma, ekran görüntüsü...) sorunsuz çalışır.

## 2. OpenRouter

- Adres: https://openrouter.ai/keys
- Free modeller: `meta-llama/llama-3.3-70b-instruct:free`, `deepseek/deepseek-chat-v3-0324:free`, `google/gemma-3-27b-it:free` vb.
- Sınır: ücretsiz modellerde dakikada istek limiti vardır.

## 3. Groq

- Adres: https://console.groq.com/keys
- Modeller: `llama-3.3-70b-versatile`, `openai/gpt-oss-20b`.
- Avantaj: çok hızlı yanıt.

## 4. Ollama (tamamen çevrimdışı)

- Kurulum: https://ollama.com/download
- `ollama pull llama3.2:3b` (8 GB RAM'li zayıf bilgisayar için uygun).
- Jarvis otomatik olarak `http://127.0.0.1:11434` adresini bulur.
- İnternet kesilse bile çalışır.

## Yedek zinciri

Jarvis anahtarsız sağlayıcıları atlar. Bir sağlayıcı hata verirse sıradakine geçer:
Gemini → OpenRouter → Groq → Ollama → LM Studio.

Bu sayede tek bir anahtar yeterli olsa bile uygulama asla "ölmez".