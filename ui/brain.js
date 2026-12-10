/* Beyin istemcisi: masaustu (yerel sunucu) + telefon (dogrudan bulut / PC link). */
(function () {
  "use strict";

  const LS = {
    provider: "jarvis.provider",
    model: "jarvis.model",
    key: "jarvis.apiKey",
    pcUrl: "jarvis.pcUrl",
    pcToken: "jarvis.pcToken",
    mode: "jarvis.mode"
  };

  const isNative =
    !!(window.Capacitor && window.Capacitor.isNativePlatform) || /Android/i.test(navigator.userAgent);
  const store = {
    get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : v; } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch (e) {} },
    del(k) { try { localStorage.removeItem(k); } catch (e) {} }
  };

  async function jfetch(url, opts) {
    const res = await fetch(url, opts);
    if (!res.ok) {
      let detail = res.statusText;
      try { const j = await res.json(); detail = j.error || j.detail || detail; } catch (e) {}
      throw new Error(detail);
    }
    return res.json();
  }

  const Local = {
    name: "local",
    base() { return ""; },
    async status() { return jfetch("/api/status"); },
    async chat(text, approved) {
      return jfetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, approved: approved || [] })
      });
    },
    async tts(text) {
      return jfetch("/api/tts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text })
      });
    },
    async stt(blob) {
      const fd = new FormData();
      fd.append("file", blob, "mic.wav");
      return jfetch("/api/stt", { method: "POST", body: fd });
    },
    async act(tool, args, approved) {
      return jfetch("/api/act", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tool, args, approved: !!approved })
      });
    },
    async settings() { return jfetch("/api/settings"); },
    async saveSettings(patch) {
      return jfetch("/api/settings", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(patch)
      });
    },
    async system() { return jfetch("/api/system"); }
  };

  /* ---------------- Telefon: dogrudan bulut (Gemini) ---------------- */
  const Cloud = {
    name: "cloud",
    base() { return ""; },
    async status() {
      const provider = store.get(LS.provider, "gemini");
      return {
        provider, model: store.get(LS.model, "gemini-2.5-flash"),
        lan: [], providers: [], voice: { name: "sistem" }, voices: []
      };
    },
    async chat(text) {
      const key = store.get(LS.key, "");
      const model = store.get(LS.model, "gemini-2.5-flash");
      if (!key) {
        return { reply: "API anahtari eksik. Ayarlar'dan ucretsiz bir Gemini anahtari ekle.", actions: [], provider: "gemini", model };
      }
      const sys = "Sen J.A.R.V.I.S'sin. Turkce, kisa ve net konus. Kullaniciya 'Patron' diye hitap et.";
      const body = {
        systemInstruction: { parts: [{ text: sys }] },
        contents: [{ role: "user", parts: [{ text }] }],
        generationConfig: { temperature: 0.7, maxOutputTokens: 800 }
      };
      const url = "https://generativelanguage.googleapis.com/v1beta/models/" + encodeURIComponent(model) + ":generateContent?key=" + encodeURIComponent(key);
      const res = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      if (!res.ok) throw new Error("Bulut hatasi: " + res.status);
      const data = await res.json();
      const parts = (data.candidates && data.candidates[0] && data.candidates[0].content && data.candidates[0].content.parts) || [];
      const reply = parts.map(p => p.text || "").join("").trim();
      return { reply: reply || "Cevap alinamadi.", actions: [], provider: "gemini", model };
    },
    async tts(text) {
      if (!window.speechSynthesis) return { ok: false, error: "Konusma motoru yok" };
      const u = new SpeechSynthesisUtterance(text);
      u.lang = "tr-TR"; u.rate = 0.98; u.pitch = 0.85;
      speechSynthesis.cancel();
      speechSynthesis.speak(u);
      return { ok: true, spoken: true };
    },
    async stt() { return { ok: false, error: "Web Speech kullanilacak" }; },
    async act() { return { ok: false, result: "Bu ozellik bilgisayar modunda calisir." }; },
    async settings() { return { provider: store.get(LS.provider, "gemini"), models: { gemini: store.get(LS.model, "gemini-2.5-flash") }, api_keys: { gemini: store.get(LS.key, "") ? "******" : "" } }; },
    async saveSettings(patch) {
      if (patch.api_keys && patch.api_keys.gemini) store.set(LS.key, patch.api_keys.gemini.replace(/^\*+/, ""));
      if (patch.provider) store.set(LS.provider, patch.provider);
      if (patch.models && patch.models.gemini) store.set(LS.model, patch.models.gemini);
      return this.settings();
    },
    async system() { return { ok: true, result: "Telefon modu" }; }
  };

  /* ---------------- Telefon: bilgisayara bagli (Wi-Fi uzerinden) ---------------- */
  const Link = {
    name: "link",
    base() { return (store.get(LS.pcUrl, "") || "").replace(/\/$/, ""); },
    async status() { return { provider: "link", model: this.base(), lan: [] }; },
    async chat(text) {
      const base = this.base();
      if (!base) throw new Error("Bilgisayar adresi tanimli degil");
      const token = store.get(LS.pcToken, "");
      const res = await fetch(base + "/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-Jarvis-Token": token },
        body: JSON.stringify({ text })
      });
      if (!res.ok) throw new Error("Baglanti hatasi: " + res.status);
      return res.json();
    },
    async tts(text) {
      const base = this.base();
      const token = store.get(LS.pcToken, "");
      const res = await fetch(base + "/api/tts", {
        method: "POST", headers: { "Content-Type": "application/json", "X-Jarvis-Token": token },
        body: JSON.stringify({ text })
      });
      const data = await res.json();
      if (data.ok && data.url) return { ok: true, url: base + data.url, raw: data };
      return data;
    },
    async stt(blob) {
      const base = this.base();
      const token = store.get(LS.pcToken, "");
      const fd = new FormData(); fd.append("file", blob, "mic.wav");
      const res = await fetch(base + "/api/stt", { method: "POST", headers: { "X-Jarvis-Token": token }, body: fd });
      return res.json();
    },
    async act(tool, args, approved) {
      const base = this.base(); const token = store.get(LS.pcToken, "");
      const res = await fetch(base + "/api/act", {
        method: "POST", headers: { "Content-Type": "application/json", "X-Jarvis-Token": token },
        body: JSON.stringify({ tool, args, approved: !!approved })
      });
      return res.json();
    },
    async settings() { return {}; }, async saveSettings() { return {}; },
    async system() { return { ok: true, result: "Bilgisayara bagli" }; }
  };

  function pickClient() {
    const mode = store.get(LS.mode, "auto");
    const pcUrl = store.get(LS.pcUrl, "");
    if (mode === "link" && pcUrl) return Link;
    if (mode === "cloud") return Cloud;
    if (isNative) return pcUrl ? Link : Cloud;
    return Local;
  }

  window.JarvisClient = { Local, Cloud, Link, pickClient, store, LS, isNative, jfetch };
})();
