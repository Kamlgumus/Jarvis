/* JARVIS HUD kontrolcusu */
(function () {
  "use strict";

  const C = window.JarvisClient;
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => Array.from(document.querySelectorAll(s));
  const el = {
    boot: $("#boot"), bootLog: $("#bootLog"), bootBar: $("#bootBar"),
    chat: $("#chat"), chatCount: $("#chatCount"),
    text: $("#text"), run: $("#btnRun"), mic: $("#btnMic"),
    reactor: $("#reactorWrap"), stageStatus: $("#stageStatus"), stageSub: $("#stageSub"),
    chipBrain: $("#chipBrain"), chipModel: $("#chipModel"), chipVoice: $("#chipVoiceName"), chipNet: $("#chipNet"),
    brandSub: $("#brandSub"), clock: $("#clock"),
    tOs: $("#tOs"), tCpu: $("#tCpu"), tRam: $("#tRam"), tBat: $("#tBat"), tTools: $("#tTools"),
    meter: $("#meterCore"), miniLog: $("#miniLog"), player: $("#player"),
    mSettings: $("#mSettings"), mVoice: $("#mVoice"), mLink: $("#mLink"),
    setProvider: $("#setProvider"), setModel: $("#setModel"), keyBox: $("#keyBox"),
    setLan: $("#setLan"), setToken: $("#setToken"),
    vName: $("#vName"), vPitch: $("#vPitch"), vSpeed: $("#vSpeed"), vMetal: $("#vMetal"),
    vRobot: $("#vRobot"), vWarm: $("#vWarm"), vBright: $("#vBright"), vEdge: $("#vEdge"),
    voiceStatus: $("#voiceStatus"), linkInfo: $("#linkInfo"), linkToken: $("#linkToken"),
    linkUrl: $("#linkUrl"), linkMode: $("#linkMode"),
    level: $("#levelBar"), ticks: $("#ticks")
  };

  const state = { busy: false, approved: [], voiceProfile: null, status: null, mic: false, recorder: null, chunks: [] };

  /* ------------------------------------------------------------ SES EFEKTLERI */
  let actx = null;
  function beep(freq = 660, dur = 0.06, gain = 0.05) {
    try {
      actx = actx || new (window.AudioContext || window.webkitAudioContext)();
      const o = actx.createOscillator(), g = actx.createGain();
      o.type = "sine"; o.frequency.value = freq;
      g.gain.value = gain; g.gain.exponentialRampToValueAtTime(0.0001, actx.currentTime + dur);
      o.connect(g); g.connect(actx.destination);
      o.start(); o.stop(actx.currentTime + dur);
    } catch (e) {}
  }
  const sfx = { send: () => beep(760, 0.05), recv: () => { beep(520, 0.07); setTimeout(() => beep(780, 0.09), 90); }, err: () => beep(180, 0.16, 0.06) };

  /* ------------------------------------------------------------ PARCACIKLAR */
  (function particles() {
    const cv = $("#fx"), ctx = cv.getContext("2d");
    let w = 0, h = 0, pts = [];
    function resize() {
      w = cv.width = innerWidth; h = cv.height = innerHeight;
      const count = Math.min(110, Math.round(w / 16));
      pts = Array.from({ length: count }, () => ({
        x: Math.random() * w, y: Math.random() * h,
        vx: (Math.random() - 0.5) * 0.28, vy: (Math.random() - 0.5) * 0.28,
        r: Math.random() * 1.6 + 0.5
      }));
    }
    function tick() {
      ctx.clearRect(0, 0, w, h);
      for (let i = 0; i < pts.length; i++) {
        const p = pts[i];
        p.x += p.vx; p.y += p.vy;
        if (p.x < 0 || p.x > w) p.vx *= -1;
        if (p.y < 0 || p.y > h) p.vy *= -1;
        for (let j = i + 1; j < pts.length; j++) {
          const q = pts[j], dx = p.x - q.x, dy = p.y - q.y, d2 = dx * dx + dy * dy;
          if (d2 < 15000) {
            ctx.strokeStyle = "rgba(53,230,255," + (0.14 * (1 - d2 / 15000)).toFixed(3) + ")";
            ctx.lineWidth = 0.6;
            ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(q.x, q.y); ctx.stroke();
          }
        }
        ctx.fillStyle = "rgba(120,235,255,.55)";
        ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, 6.283); ctx.fill();
      }
      requestAnimationFrame(tick);
    }
    addEventListener("resize", resize);
    resize(); tick();
  })();

  /* ------------------------------------------------------------ SOHBET */
  function addMsg(kind, html) {
    const d = document.createElement("div");
    d.className = "msg " + kind;
    d.innerHTML = html;
    el.chat.appendChild(d);
    el.chat.scrollTop = el.chat.scrollHeight;
    el.chatCount.textContent = el.chat.querySelectorAll(".msg:not(.sys)").length + " mesaj";
    return d;
  }
  function addSys(text) { addMsg("sys", text); }
  function typeInto(node, text) {
    node.innerHTML = "";
    let i = 0;
    const cur = document.createElement("span"); cur.className = "cursor";
    node.appendChild(cur);
    const step = () => {
      if (i <= text.length) {
        cur.insertAdjacentText("beforebegin", text.slice(Math.max(0, i - 3), i));
        i += 2;
        el.chat.scrollTop = el.chat.scrollHeight;
        setTimeout(step, 12);
      } else {
        cur.remove();
      }
    };
    step();
  }
  function renderActions(node, actions) {
    if (!actions || !actions.length) return;
    const wrap = document.createElement("div"); wrap.className = "act";
    actions.forEach(a => {
      const row = document.createElement("div");
      row.className = "act-row" + (a.ok ? "" : " bad");
      row.textContent = (a.ok ? "✓ " : "✕ ") + a.tool + ": " + String(a.result || "").slice(0, 180);
      wrap.appendChild(row);
    });
    node.appendChild(wrap);
    const pending = actions.find(a => a.requires_confirm);
    if (pending) {
      const bar = document.createElement("div");
      bar.className = "act-row";
      bar.innerHTML = "Onay gerekiyor: " + pending.tool + " ";
      const ok = document.createElement("button");
      ok.className = "ghost"; ok.textContent = "ONAYLA";
      ok.onclick = () => { state.approved.push(pending.tool); send(lastUserText); };
      bar.appendChild(ok);
      wrap.appendChild(bar);
    }
  }
  function miniLog(text) {
    if (!text) return;
    const d = document.createElement("div");
    d.innerHTML = "<b>" + new Date().toLocaleTimeString("tr-TR") + "</b> " + text;
    el.miniLog.insertBefore(d, el.miniLog.firstChild);
    while (el.miniLog.children.length > 40) el.miniLog.removeChild(el.miniLog.lastChild);
  }

  /* ------------------------------------------------------------ GONDER */
  let lastUserText = "";
  async function send(text) {
    if (state.busy) return;
    text = (text || "").trim();
    if (!text) return;
    lastUserText = text;
    const client = C.pickClient();
    state.busy = true; el.run.classList.add("busy");
    el.stageStatus.textContent = "DUSUNUYOR";
    el.reactor.classList.add("thinking");
    addMsg("user", escapeHtml(text));
    el.text.value = "";
    sfx.send();
    const bot = addMsg("bot", '<span class="typing"><i></i><i></i><i></i></span>');
    try {
      const res = await client.chat(text, state.approved);
      state.approved = [];
      const reply = (res && res.reply) || "Cevap alinamadi.";
      typeInto(bot, escapeHtml(reply));
      renderActions(bot, res.actions || []);
      (res.actions || []).forEach(a => miniLog(a.tool + " · " + String(a.result || "").slice(0, 60)));
      el.chipModel.textContent = res.model || el.chipModel.textContent;
      sfx.recv();
      try { await speak(reply); } catch (e) {}
      if (res.provider) el.chipBrain.textContent = (res.provider || "").toUpperCase();
    } catch (err) {
      bot.innerHTML = "<b>Hata:</b> " + escapeHtml(String(err.message || err));
      sfx.err();
    } finally {
      state.busy = false; el.run.classList.remove("busy");
      el.stageStatus.textContent = "HAZIR";
      el.reactor.classList.remove("thinking");
    }
  }
  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  async function speak(text) {
    if (!text) return;
    const client = C.pickClient();
    const tts = await client.tts(text);
    if (!tts || !tts.ok) return;
    if (tts.spoken) return;
    if (tts.url) {
      el.player.src = tts.url;
      await el.player.play().catch(() => {});
    } else if (tts.path && client === C.Local) {
      el.player.src = "/api/audio/" + String(tts.path).split("/").pop();
      await el.player.play().catch(() => {});
    }
  }

  /* ------------------------------------------------------------ MIKROFON */
  /* Tarayici kaydini 16k mono WAV'e cevirir (faster-whisper bunu okur). */
  async function toWavBlob(blob) {
    const AC = window.AudioContext || window.webkitAudioContext;
    const ctx = new AC();
    const buf = await ctx.decodeAudioData(await blob.arrayBuffer());
    const target = 16000;
    const ch = buf.numberOfChannels;
    const len = Math.max(1, Math.floor(buf.duration * target));
    const chans = [];
    for (let c = 0; c < ch; c++) chans.push(buf.getChannelData(c));
    const out = new Float32Array(len);
    for (let i = 0; i < len; i++) {
      const idx = Math.floor(i * buf.sampleRate / target);
      let s = 0;
      for (let c = 0; c < ch; c++) s += chans[c][idx] || 0;
      out[i] = s / ch;
    }
    const pcm = new Int16Array(len);
    for (let i = 0; i < len; i++) {
      const s = Math.max(-1, Math.min(1, out[i]));
      pcm[i] = s < 0 ? s * 0x8000 : s * 0x7fff;
    }
    const header = 44;
    const buffer = new ArrayBuffer(header + len * 2);
    const dv = new DataView(buffer);
    const wstr = (off, s) => { for (let i = 0; i < s.length; i++) dv.setUint8(off + i, s.charCodeAt(i)); };
    wstr(0, "RIFF"); dv.setUint32(4, 36 + len * 2, true); wstr(8, "WAVE");
    wstr(12, "fmt "); dv.setUint32(16, 16, true); dv.setUint16(20, 1, true);
    dv.setUint16(22, 1, true); dv.setUint32(24, target, true); dv.setUint32(28, target * 2, true);
    dv.setUint16(32, 2, true); dv.setUint16(34, 16, true);
    wstr(36, "data"); dv.setUint32(40, len * 2, true);
    for (let i = 0; i < len; i++) dv.setInt16(44 + i * 2, pcm[i], true);
    return new Blob([buffer], { type: "audio/wav" });
  }

  async function toggleMic() {
    if (state.mic) { stopMic(); return; }
    const client = C.pickClient();
    if (C.isNative && window.SpeechRecognition || window.webkitSpeechRecognition) {
      startWebSpeech();
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const rec = new MediaRecorder(stream);
      state.chunks = [];
      rec.ondataavailable = (e) => state.chunks.push(e.data);
      rec.onstop = async () => {
        const raw = new Blob(state.chunks, { type: "audio/webm" });
        let blob = raw;
        try { blob = await toWavBlob(raw); } catch (e) { blob = raw; }
        el.stageStatus.textContent = "ANALIZ";
        try {
          const res = await client.stt(blob);
          if (res && res.text) { el.text.value = res.text; send(res.text); }
          else addSys("Ses taninamadi: " + (res && res.error ? res.error : "bilinmeyen hata"));
        } catch (e) { addSys("STT hatasi: " + e.message); }
        el.stageStatus.textContent = "HAZIR";
      };
      rec.start();
      state.recorder = rec; state.mic = true;
      el.mic.classList.add("rec");
      el.stageStatus.textContent = "DINLIYOR";
      el.reactor.classList.add("listening");
      levelMeter(stream);
      setTimeout(() => { if (state.mic) stopMic(); }, 15000);
    } catch (e) {
      addSys("Mikrofon izni alinamadi: " + e.message);
    }
  }
  function stopMic() {
    if (state.recorder && state.recorder.state !== "inactive") state.recorder.stop();
    state.mic = false;
    el.mic.classList.remove("rec");
    el.reactor.classList.remove("listening");
    el.level.style.width = "0%";
    el.stageStatus.textContent = "HAZIR";
  }
  function levelMeter(stream) {
    try {
      const ctx = new (window.AudioContext || window.webkitAudioContext)();
      const src = ctx.createMediaStreamSource(stream);
      const an = ctx.createAnalyser(); an.fftSize = 256; src.connect(an);
      const data = new Uint8Array(an.frequencyBinCount);
      const loop = () => {
        if (!state.mic) return;
        an.getByteFrequencyData(data);
        let sum = 0; for (let i = 0; i < 20; i++) sum += data[i];
        const lvl = Math.min(100, Math.round(sum / 20 / 2.2));
        el.level.style.width = lvl + "%";
        el.meter.style.width = lvl + "%";
        requestAnimationFrame(loop);
      };
      loop();
    } catch (e) {}
  }
  function startWebSpeech() {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    const rec = new SR();
    rec.lang = "tr-TR"; rec.interimResults = false; rec.continuous = false;
    rec.onstart = () => { state.mic = true; el.mic.classList.add("rec"); el.stageStatus.textContent = "DINLIYOR"; el.reactor.classList.add("listening"); };
    rec.onresult = (e) => {
      const txt = Array.from(e.results).map(r => r[0].transcript).join(" ");
      el.text.value = txt; send(txt);
    };
    rec.onerror = (e) => addSys("Ses hatasi: " + e.error);
    rec.onend = () => { state.mic = false; el.mic.classList.remove("rec"); el.reactor.classList.remove("listening"); el.stageStatus.textContent = "HAZIR"; };
    rec.start();
  }

  /* ------------------------------------------------------------ DURUM */
  async function refreshStatus() {
    const client = C.pickClient();
    try {
      const s = await client.status();
      state.status = s;
      el.chipBrain.textContent = String(s.provider || "YEREL").toUpperCase();
      el.chipModel.textContent = s.model || "-";
      el.chipVoice.textContent = (s.voice && s.voice.name) || "Edge TTS";
      el.chipNet.textContent = client.name === "link" ? "PC" : (C.isNative ? "BULUT" : "YEREL");
      el.tTools.textContent = (s.tools || 0) + " arac";
      if (s.lan && s.lan.length) {
        el.linkInfo.innerHTML = s.lan.map(l => "<div>" + l.url + "</div>").join("") +
          "<div style='margin-top:8px;color:#7fa6b8'>Telefonda bu adresi gir, ayni Wi-Fi olmali.</div>";
      }
      if (s.voice) { state.voiceProfile = s.voice; fillVoiceForm(s.voice); }
      el.brandSub.textContent = "sistem hazir · " + (s.version || "1.0.0");
    } catch (e) {
      el.brandSub.textContent = "sunucuya ulasilamiyor";
    }
  }
  async function pollSystem() {
    const client = C.pickClient();
    if (client !== C.Local) return;
    try {
      const r = await client.system();
      const lines = String(r.result || "").split("\n");
      lines.forEach(l => {
        if (l.startsWith("OS:")) el.tOs.textContent = l.slice(3).trim();
        if (l.startsWith("CPU:")) el.tCpu.textContent = l.slice(4).trim();
        if (l.startsWith("RAM:")) el.tRam.textContent = l.slice(4).trim();
        if (l.startsWith("Batarya:")) el.tBat.textContent = l.slice(8).trim();
      });
    } catch (e) {}
  }

  /* ------------------------------------------------------------ AYARLAR */
  const EDGE_VOICES = [
    ["tr-TR-EmelNeural", "tr-TR-EmelNeural (kadin, dogal)"],
    ["tr-TR-DenizNeural", "tr-TR-DenizNeural (erkek)"],
    ["en-US-AvaNeural", "en-US-AvaNeural"],
    ["en-US-GuyNeural", "en-US-GuyNeural"],
    ["en-GB-RyanNeural", "en-GB-RyanNeural (daha derin)"],
    ["de-DE-ConradNeural", "de-DE-ConradNeural"],
    ["fr-FR-DeniseNeural", "fr-FR-DeniseNeural"],
    ["en-US-AriaNeural", "en-US-AriaNeural"]
  ];
  async function openSettings() {
    const client = C.pickClient();
    try {
      const cfg = await client.settings();
      const providers = (state.status && state.status.providers) || [];
      el.setProvider.innerHTML = "";
      const list = providers.length ? providers : [
        { id: "gemini", label: "Google Gemini" }, { id: "openrouter", label: "OpenRouter" },
        { id: "groq", label: "Groq" }, { id: "ollama", label: "Ollama (yerel)" }, { id: "lmstudio", label: "LM Studio" }
      ];
      list.forEach(p => {
        const o = document.createElement("option");
        o.value = p.id; o.textContent = p.label + (p.requires_key ? (p.has_key ? " ✓" : " (anahtar gerekli)") : "");
        if (p.id === cfg.provider) o.selected = true;
        el.setProvider.appendChild(o);
      });
      const models = cfg.models || {};
      el.setModel.innerHTML = "";
      Object.keys(models).forEach(k => {
        if (k !== cfg.provider && Object.keys(models).length > 1) return;
        const o = document.createElement("option");
        o.value = models[k]; o.textContent = models[k];
        if (models[k] === cfg.model) o.selected = true;
        el.setModel.appendChild(o);
      });
      const keys = cfg.api_keys || {};
      el.keyBox.innerHTML = "";
      ["gemini", "openrouter", "groq"].forEach(name => {
        if (cfg.provider && name !== cfg.provider && !C.isNative) return;
        const wrap = document.createElement("label");
        wrap.className = "field inline";
        wrap.innerHTML = "<span>" + name + " API anahtari</span>";
        const inp = document.createElement("input");
        inp.type = "password"; inp.id = "key_" + name; inp.placeholder = "anahtari gir";
        inp.value = keys[name] || "";
        wrap.appendChild(inp);
        el.keyBox.appendChild(wrap);
      });
      el.setLan.checked = !!(cfg.server && cfg.server.allow_lan);
      el.setToken.value = (cfg.server && cfg.server.token) || "";
      el.mSettings.classList.add("open");
    } catch (e) { addSys("Ayarlar okunamadi: " + e.message); }
  }
  async function saveSettings() {
    const client = C.pickClient();
    const patch = {
      provider: el.setProvider.value,
      models: {},
      api_keys: {},
      server: { allow_lan: el.setLan.checked, token: el.setToken.value.trim() }
    };
    patch.models[el.setProvider.value] = el.setModel.value;
    ["gemini", "openrouter", "groq"].forEach(name => {
      const inp = document.getElementById("key_" + name);
      if (inp) patch.api_keys[name] = inp.value.trim();
    });
    try {
      await client.saveSettings(patch);
      el.mSettings.classList.remove("open");
      addSys("Ayarlar kaydedildi.");
      refreshStatus();
    } catch (e) { addSys("Kaydedilemedi: " + e.message); }
  }

  /* ------------------------------------------------------------ SES ATOLYESI */
  function fillVoiceForm(p) {
    if (!p) return;
    el.vName.value = p.name || "jarvis-forge";
    el.vPitch.value = p.pitch ?? -1.5; el.vSpeed.value = p.speed ?? 1;
    el.vMetal.value = p.metallic ?? 0.35; el.vRobot.value = p.robot ?? 0.25;
    el.vWarm.value = p.warmth ?? 0.55; el.vBright.value = p.brightness ?? 0.5;
    el.vEdge.value = p.edge_voice || "tr-TR-EmelNeural";
    syncLabels();
  }
  function syncLabels() {
    $("#vPitchVal").textContent = Number(el.vPitch.value).toFixed(1);
    $("#vSpeedVal").textContent = Number(el.vSpeed.value).toFixed(2);
    $("#vMetalVal").textContent = Number(el.vMetal.value).toFixed(2);
    $("#vRobotVal").textContent = Number(el.vRobot.value).toFixed(2);
    $("#vWarmVal").textContent = Number(el.vWarm.value).toFixed(2);
    $("#vBrightVal").textContent = Number(el.vBright.value).toFixed(2);
  }
  function voiceProfileFromForm() {
    return {
      name: el.vName.value || "jarvis-forge",
      pitch: Number(el.vPitch.value), speed: Number(el.vSpeed.value),
      metallic: Number(el.vMetal.value), robot: Number(el.vRobot.value),
      warmth: Number(el.vWarm.value), brightness: Number(el.vBright.value),
      edge_voice: el.vEdge.value
    };
  }
  async function openVoice() {
    if (!el.vEdge.options.length) {
      EDGE_VOICES.forEach(v => { const o = document.createElement("option"); o.value = v[0]; o.textContent = v[1]; el.vEdge.appendChild(o); });
    }
    fillVoiceForm(state.voiceProfile || {});
    el.mVoice.classList.add("open");
  }
  async function saveVoice() {
    const profile = voiceProfileFromForm();
    const client = C.pickClient();
    try {
      if (client === C.Local) {
        await client.jfetch("/api/voice/profile", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ profile })
        });
      }
      C.store.set("jarvis.voice", JSON.stringify(profile));
      el.voiceStatus.textContent = "Kaydedildi: " + profile.name;
      addSys("Ses profili kaydedildi: " + profile.name);
      refreshStatus();
    } catch (e) { el.voiceStatus.textContent = "Hata: " + e.message; }
  }
  async function testVoice() {
    el.voiceStatus.textContent = "Ses uretiliyor...";
    const client = C.pickClient();
    try {
      if (client === C.Local) {
        const r = await client.jfetch("/api/voice/preview", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ profile: voiceProfileFromForm(), text: "Patron, bu benim yeni sesim. Dinler misiniz?" })
        });
        if (r.ok && r.url) { el.player.src = r.url; await el.player.play().catch(() => {}); el.voiceStatus.textContent = "Ses calindi."; }
        else el.voiceStatus.textContent = "Hata: " + (r.error || "bilinmeyen");
      } else {
        el.voiceStatus.textContent = "Ses onizleme bilgisayar modunda calisir.";
      }
    } catch (e) { el.voiceStatus.textContent = "Hata: " + e.message; }
  }

  /* ------------------------------------------------------------ LINK */
  function openLink() {
    el.linkUrl.value = C.store.get(C.LS.pcUrl, "");
    el.linkToken.value = C.store.get(C.LS.pcToken, "");
    el.linkMode.value = C.store.get(C.LS.mode, "auto");
    const url = C.store.get(C.LS.pcUrl, "");
    el.linkInfo.innerHTML = url
      ? "Kayitli adres: <b>" + url + "</b><div style='margin-top:6px;color:#7fa6b8'>Telefonla ayni Wi-Fi aginda olmalisin.</div>"
      : "Bilgisayarinda Ayarlar > Baglanti ekranindaki adresi buraya yaz.<br/>Ornek: <b>http://192.168.1.20:8765</b>";
    el.mLink.classList.add("open");
  }
  function saveLink() {
    C.store.set(C.LS.pcUrl, el.linkUrl.value.trim().replace(/\/$/, ""));
    C.store.set(C.LS.pcToken, el.linkToken.value.trim());
    C.store.set(C.LS.mode, el.linkMode.value);
    el.mLink.classList.remove("open");
    addSys("Baglanti ayarlari kaydedildi: " + (el.linkMode.value || "auto"));
    refreshStatus();
  }

  /* ------------------------------------------------------------ ETKILESIM */
  el.run.onclick = () => send(el.text.value);
  el.mic.onclick = toggleMic;
  el.text.addEventListener("keydown", (e) => { if (e.key === "Enter") send(el.text.value); });
  $("#btnSettings").onclick = openSettings;
  $("#btnVoice").onclick = openVoice;
  $("#btnLink").onclick = openLink;
  $("#btnSaveSettings").onclick = saveSettings;
  $("#btnVoiceSave").onclick = saveVoice;
  $("#btnVoiceTest").onclick = testVoice;
  $("#btnClear").onclick = () => { el.chat.innerHTML = ""; addMsg("bot", "Yeni sohbet basladi, Patron. Emrinize amadeyim."); };
  $("#btnSaveLink").onclick = saveLink;
  $("#btnCopyLink").onclick = () => {
    const txt = (state.status && state.status.lan && state.status.lan[0] ? state.status.lan[0].url : "");
    if (txt) { navigator.clipboard.writeText(txt); addSys("Adres kopyalandi: " + txt); }
  };
  $("#btnTestBrain").onclick = async () => {
    addSys("Beyin test ediliyor...");
    try {
      const r = await C.pickClient().chat("Merhaba Jarvis, kendini tanit.");
      addSys("Cevap: " + (r.reply || "").slice(0, 160));
    } catch (e) { addSys("Hata: " + e.message); }
  };
  $("#btnFetchModels").onclick = () => {
    addSys("Model listesi yenileniyor...");
    refreshStatus();
  };
  $$("[data-close]").forEach(b => b.onclick = () => b.closest(".modal").classList.remove("open"));
  $$(".modal").forEach(m => m.addEventListener("click", (e) => { if (e.target === m) m.classList.remove("open"); }));
  $$("[data-quick]").forEach(b => b.onclick = () => send(b.dataset.quick));
  $$("[data-act]").forEach(b => b.onclick = async () => {
    const tool = b.dataset.act, arg = b.dataset.arg || "";
    miniLog(tool + " calistirildi");
    try {
      const r = await C.pickClient().act(tool, arg ? { action: arg, name: arg, command: arg } : {}, true);
      addSys(tool + " → " + String(r.result || r.error || "").slice(0, 200));
    } catch (e) { addSys("Hata: " + e.message); }
  });
  ["vPitch","vSpeed","vMetal","vRobot","vWarm","vBright"].forEach(id => {
    const node = document.getElementById(id);
    if (node) node.addEventListener("input", syncLabels);
  });
  addEventListener("keydown", (e) => {
    if (e.altKey && e.code === "Space") { e.preventDefault(); toggleMic(); }
    if (e.key === "Escape") $$(".modal").forEach(m => m.classList.remove("open"));
  });

  setInterval(() => { el.clock.textContent = new Date().toLocaleTimeString("tr-TR"); }, 1000);
  setInterval(pollSystem, 4000);
  setInterval(refreshStatus, 20000);

  /* ------------------------------------------------------------ BOOT */
  const BOOT_LINES = [
    "J.A.R.V.I.S cekirdek yukleniyor ...",
    "Holografik arayuz render ediliyor ...",
    "Ses motoru hazir (Edge TTS / Piper)",
    "Arac katalogu yukleniyor ...",
    "Yerel API dinleniyor ...",
    "[+] SISTEM HAZIR - emrinizi bekliyorum, Patron."
  ];
  (function boot() {
    const skip = C.store.get("jarvis.bootDone", "0") === "1" && C.isNative;
    let i = 0;
    const log = (line) => { el.bootLog.textContent += (el.bootLog.textContent ? "\n" : "") + line; };
    function step() {
      if (i < BOOT_LINES.length) {
        log(BOOT_LINES[i]);
        el.bootBar.style.width = Math.round(((i + 1) / BOOT_LINES.length) * 100) + "%";
        i++;
        setTimeout(step, skip ? 60 : 320);
      } else {
        setTimeout(() => { el.boot.classList.add("hide"); C.store.set("jarvis.bootDone", "1"); }, skip ? 100 : 450);
      }
    }
    setTimeout(step, 250);
  })();

  refreshStatus();
  addMsg("bot", "Merhaba Patron. Ben Jarvis. Ayarlar'dan ucretsiz bir API anahtari ekle, sonra beni calistir.");
})();
