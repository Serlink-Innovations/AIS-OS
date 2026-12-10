// SIAIOS HUD client.
const $ = (id) => document.getElementById(id);
// In-memory copy so the page still works when localStorage is blocked (private tabs, some phones).
const mem = {};
const store = {
  get(k, d = null) {
    try { const v = localStorage.getItem(k); if (v !== null) return v; } catch { /* private mode */ }
    return k in mem ? mem[k] : d;
  },
  set(k, v) { mem[k] = v; try { localStorage.setItem(k, v); } catch { /* private mode */ } },
};

const params = new URLSearchParams(location.search);
if (params.get("token")) { store.set("siaios_token", params.get("token")); history.replaceState(null, "", "/"); }

const ui = {
  state: "idle",
  profile: store.get("siaios_profile", "arc"),
  wake: store.get("siaios_wake", "0") === "1",
  ptt: false,
  micLevel: 0,
  outLevel: 0,
  health: null,
};

let ws = null;
let audioCtx = null;
let analyser = null;
let freq = null;
let playHead = 0;
let playing = 0;
let currentAi = null;

// ------------------------------------------------------------------ boot

const bootlog = $("bootlog");
function bootLine(text, cls = "") {
  const span = document.createElement("span");
  if (cls) span.className = cls;
  span.textContent = text + "\n";
  bootlog.append(span);
}

async function probe() {
  bootlog.textContent = "";
  bootLine("> SIAIOS core handshake ...");
  const token = store.get("siaios_token", "");
  let res;
  try {
    res = await fetch(`/api/health?token=${encodeURIComponent(token)}`);
  } catch {
    bootLine("  core unreachable", "bad");
    return false;
  }
  if (res.status === 401) {
    bootLine("  access token required", "bad");
    $("tokenRow").hidden = false;
    $("tokenInput").focus();
    return false;
  }
  const h = await res.json();
  ui.health = h;
  bootLine(`  linked to ${h.host}`, "ok");
  bootLine(`> reasoning core ........ ${h.model}`, "ok");
  bootLine(`> speech recognition .... ${h.stt || "OFFLINE"}`, h.stt ? "ok" : "bad");
  bootLine(`> voice synthesis ....... ${h.tts.length ? h.tts.join(" + ") : "OFFLINE"}`, h.tts.length ? "ok" : "bad");
  bootLine(`> wake word ............. ${h.wake || "OFFLINE"}`, h.wake ? "ok" : "bad");
  for (const [k, v] of Object.entries(h.errors || {})) bootLine(`  ${k}: ${v}`, "bad");
  bootLine("> ready. awaiting initialization.");
  return true;
}

$("initBtn").addEventListener("click", async () => {
  const tokenField = $("tokenInput");
  if (!$("tokenRow").hidden && tokenField.value) store.set("siaios_token", tokenField.value.trim());
  if (!ui.health && !(await probe())) return;
  await startAudio();
  $("boot").hidden = true;
  $("hud").hidden = false;
  fillFacts();
  resize();
  connect();
  chime(660, 0.08); setTimeout(() => chime(990, 0.12), 110);
});
$("tokenInput").addEventListener("keydown", (e) => { if (e.key === "Enter") $("initBtn").click(); });

// ------------------------------------------------------------------ audio

async function startAudio() {
  audioCtx = new AudioContext();
  analyser = audioCtx.createAnalyser();
  analyser.fftSize = 256;
  analyser.smoothingTimeConstant = 0.75;
  analyser.connect(audioCtx.destination);
  freq = new Uint8Array(analyser.frequencyBinCount);
  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 },
    });
    await audioCtx.audioWorklet.addModule("/static/pcm-worklet.js");
    const src = audioCtx.createMediaStreamSource(stream);
    const node = new AudioWorkletNode(audioCtx, "pcm-capture");
    const mute = audioCtx.createGain();
    mute.gain.value = 0;
    src.connect(node).connect(mute).connect(audioCtx.destination);
    node.port.onmessage = ({ data }) => {
      ui.micLevel = data.level;
      if ((ui.ptt || ui.wake) && ws && ws.readyState === 1) ws.send(data.pcm);
    };
  } catch (err) {
    addMsg("err", "SYSTEM", `Microphone unavailable: ${err.message}. Voice input needs HTTPS or localhost.`);
    $("micBtn").disabled = true;
  }
}

function chime(freqHz, dur, vol = 0.05) {
  if (!audioCtx) return;
  const o = audioCtx.createOscillator();
  const g = audioCtx.createGain();
  o.type = "sine";
  o.frequency.value = freqHz;
  g.gain.setValueAtTime(vol, audioCtx.currentTime);
  g.gain.exponentialRampToValueAtTime(0.0001, audioCtx.currentTime + dur);
  o.connect(g).connect(audioCtx.destination);
  o.start();
  o.stop(audioCtx.currentTime + dur);
}

// Sentences arrive as separate WAVs. Decode and schedule them one at a time, in arrival order:
// decoding in parallel lets a short sentence overtake a long one and play out of order.
let playChain = Promise.resolve();
let speechEpoch = 0;  // bumped by stopSpeech so sentences already decoding are dropped
function queueWav(b64) {
  const epoch = speechEpoch;
  playChain = playChain.then(() => playWav(b64, epoch)).catch((err) => console.warn("audio chunk skipped", err));
}

async function playWav(b64, epoch) {
  if (audioCtx.state !== "running") { try { await audioCtx.resume(); } catch { /* needs a tap */ } }
  const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
  const buf = await audioCtx.decodeAudioData(bytes.buffer);
  if (epoch !== speechEpoch) return;
  const src = audioCtx.createBufferSource();
  src.buffer = buf;
  src.connect(analyser);
  const start = Math.max(audioCtx.currentTime + 0.02, playHead);
  src.start(start);
  playHead = start + buf.duration + 0.08;
  playing++;
  setState("speaking");
  src.onended = () => {
    playing--;
    if (playing === 0 && ui.state === "speaking") setState("idle");
  };
  activeSources.add(src);
  src.addEventListener("ended", () => activeSources.delete(src));
}
const activeSources = new Set();

function stopSpeech() {
  for (const s of activeSources) { try { s.stop(); } catch { /* already stopped */ } }
  activeSources.clear();
  speechEpoch++;
  playing = 0;
  playHead = 0;
}

// ------------------------------------------------------------------ socket

let retry = 0;
function connect() {
  const proto = location.protocol === "https:" ? "wss" : "ws";
  const token = encodeURIComponent(store.get("siaios_token", ""));
  ws = new WebSocket(`${proto}://${location.host}/ws?token=${token}`);
  ws.binaryType = "arraybuffer";
  ws.onopen = () => {
    retry = 0;
    setState("idle");
    send({ type: "profile", profile: ui.profile });
    send({ type: "wake_mode", on: ui.wake });
  };
  ws.onclose = (e) => {
    setState("offline");
    if (e.code === 4401) { addMsg("err", "SYSTEM", "Access token rejected. Reload and enter it again."); store.set("siaios_token", ""); return; }
    setTimeout(connect, Math.min(1000 * 2 ** retry++, 15000));
  };
  ws.onmessage = (e) => handle(JSON.parse(e.data));
}

function send(obj) { if (ws && ws.readyState === 1) ws.send(JSON.stringify(obj)); }

function handle(m) {
  switch (m.type) {
    case "hello":
      if (!m.wake) { $("wakeBtn").disabled = true; ui.wake = false; }
      break;
    case "status":
      if (!(m.state === "idle" && playing > 0)) setState(m.state);
      break;
    case "history":
      restoreHistory(m);
      break;
    case "wake":
      stopSpeech();
      chime(880, 0.1); setTimeout(() => chime(1320, 0.14), 90);
      break;
    case "wake_mode":
      ui.wake = m.on; reflectToggles();
      break;
    case "transcript":
      addMsg("user", "YOU", m.text);
      break;
    case "delta":
      if (!currentAi) { currentAi = addMsg("ai", "SIAIOS", ""); currentAi.raw = ""; }
      currentAi.raw += m.text;
      currentAi.body.textContent = currentAi.raw;
      $("caption").textContent = lastSentence(currentAi.raw);
      scrollLog();
      break;
    case "reply_done":
      if (currentAi) { renderRich(currentAi.body, currentAi.raw); currentAi = null; }
      if (playing === 0) setState("idle");
      break;
    case "tool":
      logTool(m.text);
      break;
    case "audio":
      queueWav(m.wav);
      break;
    case "telemetry":
      telemetry(m);
      break;
    case "reset":
      $("log").textContent = "";
      $("caption").textContent = "";
      addMsg("ai", "SIAIOS", "Fresh session. What's next?");
      break;
    case "error":
      addMsg("err", "SYSTEM", m.text);
      break;
  }
}

// ------------------------------------------------------------------ ui helpers

function setState(s) {
  ui.state = s;
  const labels = { idle: ui.wake ? "AWAITING WAKE WORD" : "STANDING BY", listening: "LISTENING", transcribing: "PROCESSING SPEECH",
    thinking: "THINKING", speaking: "SPEAKING", offline: "CORE OFFLINE" };
  $("stateText").textContent = labels[s] || s.toUpperCase();
  document.querySelector(".state").dataset.state = s;
}

// The server owns the thread. On every (re)connect it sends the transcript,
// plus any reply that kept streaming while this device was offline.
function restoreHistory(m) {
  $("log").textContent = "";
  currentAi = null;
  for (const item of m.items || []) {
    const ai = item.role === "ai";
    const msg = addMsg(ai ? "ai" : "user", ai ? "SIAIOS" : "YOU", item.text, item.ts * 1000);
    if (ai) renderRich(msg.body, item.text);
  }
  if (m.live !== null && m.live !== undefined) {
    currentAi = addMsg("ai", "SIAIOS", m.live);
    currentAi.raw = m.live;
  }
  if (m.state && m.state !== "idle") setState(m.state);
}

function addMsg(kind, who, text, when = Date.now()) {
  const el = document.createElement("div");
  el.className = `msg ${kind}`;
  const w = document.createElement("div");
  w.className = "who";
  w.textContent = `${who} · ${new Date(when).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`;
  const body = document.createElement("div");
  body.className = "body";
  body.textContent = text;
  el.append(w, body);
  $("log").append(el);
  scrollLog();
  return { el, body };
}

function renderRich(body, raw) {
  body.textContent = "";
  raw.split(/```[\w-]*\n?/).forEach((part, i) => {
    if (!part.trim()) return;
    if (i % 2 === 1) { const pre = document.createElement("pre"); pre.textContent = part.trimEnd(); body.append(pre); }
    else body.append(document.createTextNode(part.replace(/\*\*(.+?)\*\*/g, "$1")));
  });
}

function scrollLog() { const l = $("log"); l.scrollTop = l.scrollHeight; }

function lastSentence(text) {
  const clean = text.replace(/```[\s\S]*?(```|$)/g, " ").trim();
  const parts = clean.split(/(?<=[.!?])\s+/);
  return (parts.at(-1) || parts.at(-2) || "").slice(-160);
}

function logTool(text) {
  const li = document.createElement("li");
  li.textContent = text;
  const list = $("toolLog");
  list.prepend(li);
  while (list.children.length > 30) list.lastChild.remove();
}

function telemetry(m) {
  $("cpuBar").style.width = `${m.cpu}%`; $("cpuVal").textContent = `${Math.round(m.cpu)}%`;
  $("ramBar").style.width = `${m.ram}%`; $("ramVal").textContent = `${Math.round(m.ram)}%`;
  const h = Math.floor(m.uptime / 3600), mi = Math.floor((m.uptime % 3600) / 60);
  $("factUptime").textContent = `${h}h ${mi}m`;
  $("factTurns").textContent = m.turns;
  $("factCost").textContent = `$${m.cost.toFixed(2)}`;
}

function fillFacts() {
  const h = ui.health || {};
  $("factModel").textContent = h.model || "-";
  $("factHost").textContent = h.host || "-";
  const fact = (id, val) => { $(id).textContent = val || "offline"; $(id).classList.toggle("bad", !val); };
  fact("factStt", h.stt);
  fact("factTts", h.voices && h.voices[ui.profile]);
  fact("factWake", h.wake);
}

function reflectToggles() {
  $("wakeBtn").setAttribute("aria-pressed", String(ui.wake));
  $("profileBtn").textContent = ui.profile === "ember" ? "Ember" : "Arc";
  document.body.dataset.profile = ui.profile;
  accent = readAccent();
  if (ui.state === "idle") setState("idle");
  fillFacts();
}

// ------------------------------------------------------------------ controls

let pttEndTimer = null;
function pttDown() {
  if ($("micBtn").disabled) return;
  if (pttEndTimer) {  // pressed again before the last release finished: carry on, don't end this press
    clearTimeout(pttEndTimer); pttEndTimer = null;
    $("micBtn").classList.add("active");
    return;
  }
  if (ui.ptt) return;
  stopSpeech();
  ui.ptt = true;
  $("micBtn").classList.add("active");
  chime(740, 0.06);
  send({ type: "ptt_start" });
}
function pttUp() {
  if (!ui.ptt) return;
  // keep streaming a beat longer so the last word isn't clipped
  if (pttEndTimer) return;
  pttEndTimer = setTimeout(() => { pttEndTimer = null; ui.ptt = false; send({ type: "ptt_end" }); }, 250);
  $("micBtn").classList.remove("active");
}

const mic = $("micBtn");
mic.addEventListener("pointerdown", (e) => { e.preventDefault(); mic.setPointerCapture(e.pointerId); pttDown(); });
mic.addEventListener("pointerup", pttUp);
mic.addEventListener("pointercancel", pttUp);

document.addEventListener("keydown", (e) => {
  if ($("hud").hidden) return;
  const typing = document.activeElement && document.activeElement.tagName === "INPUT";
  if (e.code === "Space" && !typing && !e.repeat) { e.preventDefault(); pttDown(); }
  if (e.key === "Escape") { stopSpeech(); send({ type: "stop" }); }
});
document.addEventListener("keyup", (e) => { if (e.code === "Space") pttUp(); });

// Files picked for review. They upload when Send is pressed, then travel with the message.
const MAX_FILES = 5;
const MAX_MB = 15;
let picked = [];

function renderChips() {
  const box = $("chips");
  box.replaceChildren();
  picked.forEach((f, i) => {
    const chip = document.createElement("span");
    chip.className = "chip";
    chip.append(f.name);
    const x = document.createElement("button");
    x.type = "button";
    x.title = "Remove";
    x.textContent = "×";
    x.addEventListener("click", () => { picked.splice(i, 1); renderChips(); });
    chip.append(x);
    box.append(chip);
  });
  box.hidden = picked.length === 0;
  $("attachBtn").classList.toggle("has", picked.length > 0);
}

$("attachBtn").addEventListener("click", () => $("fileInput").click());
$("fileInput").addEventListener("change", (e) => {
  for (const f of e.target.files) {
    if (picked.length >= MAX_FILES) { addMsg("err", "SYSTEM", `Up to ${MAX_FILES} files at a time.`); break; }
    if (f.size > MAX_MB * 1048576) { addMsg("err", "SYSTEM", `${f.name} is over ${MAX_MB} MB.`); continue; }
    picked.push(f);
  }
  e.target.value = "";  // lets the same file be picked again after removing it
  renderChips();
});

async function uploadPicked() {
  const body = new FormData();
  picked.forEach((f) => body.append("files", f));
  const token = encodeURIComponent(store.get("siaios_token", ""));
  const res = await fetch(`/api/upload?token=${token}`, { method: "POST", body });
  if (!res.ok) {
    let why = `upload failed (${res.status})`;
    try { why = (await res.json()).detail || why; } catch { /* not JSON */ }
    throw new Error(why);
  }
  return (await res.json()).files.map((f) => f.id);
}

let sending = false;
$("askForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  if (sending) return;
  const input = $("askInput");
  const text = input.value.trim();
  if (!text && picked.length === 0) return;
  if (!ws || ws.readyState !== 1) {
    addMsg("err", "SYSTEM", "Not connected yet. Reconnecting, try again in a moment.");
    return;
  }
  let files;
  if (picked.length) {
    sending = true;
    $("attachBtn").disabled = true;
    try { files = await uploadPicked(); }
    catch (err) { addMsg("err", "SYSTEM", `Files not sent: ${err.message}`); return; }  // keep text and files so retry is one tap
    finally { sending = false; $("attachBtn").disabled = false; }
  }
  ask(text, files);
  input.value = "";
  picked = [];
  renderChips();
  input.blur();
});

function ask(text, files) {
  stopSpeech();
  if (!ws || ws.readyState !== 1) {
    addMsg("err", "SYSTEM", "Not connected yet. Reconnecting, try again in a moment.");
    return;
  }
  send({ type: "text", text, ...(files && files.length ? { files } : {}) });  // the server echoes it back as a transcript line
}

document.querySelectorAll(".quick button").forEach((b) => b.addEventListener("click", () => ask(b.dataset.say)));

$("wakeBtn").addEventListener("click", () => {
  ui.wake = !ui.wake;
  store.set("siaios_wake", ui.wake ? "1" : "0");
  send({ type: "wake_mode", on: ui.wake });
  reflectToggles();
  holdScreen();
});
$("profileBtn").addEventListener("click", () => {
  ui.profile = ui.profile === "arc" ? "ember" : "arc";
  store.set("siaios_profile", ui.profile);
  send({ type: "profile", profile: ui.profile });
  reflectToggles();
});
$("stopBtn").addEventListener("click", () => { stopSpeech(); send({ type: "stop" }); });
$("resetBtn").addEventListener("click", () => { stopSpeech(); send({ type: "reset" }); });

// ------------------------------------------------------------------ mobile resilience

// Phones suspend audio and drop sockets in the background. Recover on return.
let wakeLock = null;
async function holdScreen() {
  // Keep the screen on in hands-free mode so the mic keeps streaming.
  try {
    if (ui.wake && "wakeLock" in navigator && !wakeLock) {
      wakeLock = await navigator.wakeLock.request("screen");
      wakeLock.addEventListener("release", () => { wakeLock = null; });
    } else if (!ui.wake && wakeLock) {
      await wakeLock.release();
    }
  } catch { /* not supported or denied */ }
}

document.addEventListener("visibilitychange", () => {
  if (document.visibilityState !== "visible" || $("hud").hidden) return;
  if (audioCtx && audioCtx.state !== "running") audioCtx.resume();
  if (!ws || ws.readyState > 1) { retry = 0; connect(); }
  holdScreen();
});
document.addEventListener("pointerdown", () => {
  if (audioCtx && audioCtx.state !== "running") audioCtx.resume();
}, { capture: true });
window.addEventListener("online", () => { if (!ws || ws.readyState > 1) { retry = 0; connect(); } });

// ------------------------------------------------------------------ clock

function tick() {
  const now = new Date();
  $("clockTime").textContent = now.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  $("clockDate").textContent = now.toLocaleDateString([], { weekday: "long", day: "numeric", month: "long" });
}
setInterval(tick, 1000); tick();

// ------------------------------------------------------------------ visuals

const orb = $("orb");
const octx = orb.getContext("2d");
const grid = $("grid");
const gctx = grid.getContext("2d");
let accent = readAccent();

function readAccent() {
  const hex = getComputedStyle(document.body).getPropertyValue("--accent").trim() || "#3fd8ff";
  const n = parseInt(hex.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}
const rgba = (a) => `rgba(${accent[0]},${accent[1]},${accent[2]},${a})`;

function resize() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  for (const c of [orb, grid]) {
    const r = c.getBoundingClientRect();
    c.width = Math.max(1, r.width * dpr);
    c.height = Math.max(1, r.height * dpr);
  }
  drawGrid();
}
window.addEventListener("resize", resize);

function drawGrid() {
  const { width: w, height: h } = grid;
  gctx.clearRect(0, 0, w, h);
  const step = 46 * (window.devicePixelRatio || 1);
  gctx.fillStyle = rgba(0.18);
  for (let x = step / 2; x < w; x += step) for (let y = step / 2; y < h; y += step) gctx.fillRect(x, y, 1.5, 1.5);
}

let level = 0;
function frame(t) {
  requestAnimationFrame(frame);
  if ($("hud").hidden) return;
  const w = orb.width, h = orb.height, cx = w / 2, cy = h / 2;
  const R = Math.min(w, h) / 2 * 0.94;

  // audio energy: speaker output when talking, mic when listening, synthetic when thinking
  let bins = null;
  if (analyser && playing > 0) { analyser.getByteFrequencyData(freq); bins = freq; }
  const outEnergy = bins ? bins.slice(2, 40).reduce((a, b) => a + b, 0) / (38 * 255) : 0;
  const micEnergy = ui.state === "listening" ? Math.min(1, ui.micLevel * 6) : 0;
  const think = ui.state === "thinking" || ui.state === "transcribing" ? 0.25 + 0.15 * Math.sin(t / 180) : 0;
  const target = Math.max(outEnergy * 1.4, micEnergy, think);
  level += (target - level) * 0.18;

  octx.clearRect(0, 0, w, h);
  octx.lineCap = "round";
  const spin = t / 1000;
  const speedUp = ui.state === "thinking" ? 4 : 1;

  // outer tick ring
  octx.save(); octx.translate(cx, cy); octx.rotate(spin * 0.05);
  for (let i = 0; i < 180; i++) {
    const a = (i / 180) * Math.PI * 2;
    const long = i % 15 === 0;
    octx.strokeStyle = rgba(long ? 0.8 : 0.28);
    octx.lineWidth = long ? 2.2 : 1;
    const r0 = R * (long ? 0.93 : 0.955), r1 = R * 0.985;
    octx.beginPath(); octx.moveTo(Math.cos(a) * r0, Math.sin(a) * r0); octx.lineTo(Math.cos(a) * r1, Math.sin(a) * r1); octx.stroke();
  }
  octx.restore();

  // segmented arcs, counter-rotating
  const arcs = (radius, segs, gap, width, speed, alpha) => {
    octx.save(); octx.translate(cx, cy); octx.rotate(spin * speed * speedUp);
    octx.strokeStyle = rgba(alpha); octx.lineWidth = width;
    const span = (Math.PI * 2) / segs;
    for (let i = 0; i < segs; i++) {
      octx.beginPath(); octx.arc(0, 0, radius, i * span + gap, (i + 1) * span - gap); octx.stroke();
    }
    octx.restore();
  };
  arcs(R * 0.86, 3, 0.35, R * 0.018, 0.22, 0.75);
  arcs(R * 0.80, 24, 0.04, R * 0.008, -0.12, 0.4);
  arcs(R * 0.47, 6, 0.18, R * 0.012, 0.4, 0.55);

  // listening pulse
  if (ui.state === "listening") {
    const p = (t % 1400) / 1400;
    octx.strokeStyle = rgba(0.6 * (1 - p)); octx.lineWidth = 2;
    octx.beginPath(); octx.arc(cx, cy, R * (0.5 + p * 0.45), 0, Math.PI * 2); octx.stroke();
  }

  // radial spectrum ring
  const N = 96, base = R * 0.56;
  octx.save(); octx.translate(cx, cy); octx.rotate(-Math.PI / 2);
  for (let i = 0; i < N; i++) {
    const mirror = i < N / 2 ? i : N - 1 - i;
    let v;
    if (bins) v = bins[2 + Math.floor((mirror / (N / 2)) * 60)] / 255;
    else v = level * (0.5 + 0.5 * Math.sin(i * 0.7 + t / 140)) + 0.03 * Math.sin(i * 1.3 + t / 900);
    const len = R * (0.02 + Math.max(0, v) * 0.17);
    const a = (i / N) * Math.PI * 2;
    octx.strokeStyle = rgba(0.35 + Math.min(0.6, v)); octx.lineWidth = R * 0.011;
    octx.beginPath();
    octx.moveTo(Math.cos(a) * base, Math.sin(a) * base);
    octx.lineTo(Math.cos(a) * (base + len), Math.sin(a) * (base + len));
    octx.stroke();
  }
  octx.restore();

  // thinking satellites
  if (think) {
    for (let k = 0; k < 3; k++) {
      const a = spin * 3 + (k * Math.PI * 2) / 3;
      octx.fillStyle = rgba(0.9);
      octx.beginPath(); octx.arc(cx + Math.cos(a) * R * 0.66, cy + Math.sin(a) * R * 0.66, R * 0.012, 0, Math.PI * 2); octx.fill();
    }
  }

  // hexagon frame
  octx.save(); octx.translate(cx, cy); octx.rotate(-spin * 0.15);
  octx.strokeStyle = rgba(0.5); octx.lineWidth = R * 0.006;
  octx.beginPath();
  for (let i = 0; i <= 6; i++) {
    const a = (i / 6) * Math.PI * 2, r = R * 0.38;
    i ? octx.lineTo(Math.cos(a) * r, Math.sin(a) * r) : octx.moveTo(Math.cos(a) * r, Math.sin(a) * r);
  }
  octx.stroke(); octx.restore();

  // core glow
  const coreR = R * (0.26 + level * 0.1 + 0.01 * Math.sin(t / 600));
  const g = octx.createRadialGradient(cx, cy, 0, cx, cy, coreR);
  g.addColorStop(0, "rgba(255,255,255,0.95)");
  g.addColorStop(0.25, rgba(0.85));
  g.addColorStop(0.6, rgba(0.25 + level * 0.3));
  g.addColorStop(1, rgba(0));
  octx.fillStyle = g;
  octx.beginPath(); octx.arc(cx, cy, coreR, 0, Math.PI * 2); octx.fill();
  octx.strokeStyle = rgba(0.8); octx.lineWidth = R * 0.008;
  octx.beginPath(); octx.arc(cx, cy, R * 0.2, 0, Math.PI * 2); octx.stroke();
}

reflectToggles();
requestAnimationFrame(frame);
probe();
