// Audio entièrement synthétisé (WebAudio) : effets spatialisés, moteur de véhicule, ambiances (ville, mer, pluie)
// et musique procédurale adaptative (exploration, combat, boss, menace, émotion, victoire).
import { clamp, frand } from '../core/util.js';

const NOTE = (n) => 440 * Math.pow(2, (n - 69) / 12);

export class Audio {
  constructor(G) {
    this.G = G; this.ctx = null; this.ok = false; this.mood = null; this.nextMood = 'explore';
  }
  init() {
    if (this.ctx) { if (this.ctx.state === 'suspended') this.ctx.resume(); return; }
    try { this.ctx = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { return; }
    const c = this.ctx; this.ok = true;
    this.master = c.createGain(); this.master.connect(c.destination);
    this.comp = c.createDynamicsCompressor(); this.comp.threshold.value = -14; this.comp.ratio.value = 4; this.comp.connect(this.master);
    this.sfx = c.createGain(); this.sfx.connect(this.comp);
    this.music = c.createGain(); this.music.connect(this.comp);
    this.amb = c.createGain(); this.amb.connect(this.comp);
    // réverbération synthétique
    const len = c.sampleRate * 2.2; const ir = c.createBuffer(2, len, c.sampleRate);
    for (let ch = 0; ch < 2; ch++) { const d = ir.getChannelData(ch); for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 3); }
    this.verb = c.createConvolver(); this.verb.buffer = ir; this.verbGain = c.createGain(); this.verbGain.gain.value = 0.22; this.verb.connect(this.verbGain); this.verbGain.connect(this.comp);
    this.noiseBuf = c.createBuffer(1, c.sampleRate * 2, c.sampleRate); const nd = this.noiseBuf.getChannelData(0); for (let i = 0; i < nd.length; i++) nd[i] = Math.random() * 2 - 1;
    const bb = c.createBuffer(1, c.sampleRate * 4, c.sampleRate); const bd = bb.getChannelData(0); let last = 0; for (let i = 0; i < bd.length; i++) { last = (last + 0.02 * (Math.random() * 2 - 1)) / 1.02; bd[i] = last * 3.5; } this.brownBuf = bb;
    this.applyVolumes();
    this.setupAmbience();
    this.musicT = c.currentTime + 0.1; this.step = 0; this.bar = 0;
    setInterval(() => this.schedule(), 40);
  }
  applyVolumes() { if (!this.ok) return; const s = this.G.settings; this.master.gain.value = s.volMaster; this.sfx.gain.value = s.volSfx; this.music.gain.value = s.volMusic * 0.55; this.amb.gain.value = s.volSfx * 0.6; }
  // ---------- outils ----------
  env(g, t, a, peak, d, sustain = 0) { g.gain.cancelScheduledValues(t); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(peak, t + a); g.gain.exponentialRampToValueAtTime(Math.max(0.0001, sustain), t + a + d); }
  osc(type, f, t, dur, vol, out, f2 = null, a = 0.005) {
    const c = this.ctx; const o = c.createOscillator(); const g = c.createGain(); o.type = type; o.frequency.setValueAtTime(f, t);
    if (f2) o.frequency.exponentialRampToValueAtTime(f2, t + dur);
    this.env(g, t, a, vol, dur); o.connect(g); g.connect(out); o.start(t); o.stop(t + dur + a + 0.05); return o;
  }
  noise(t, dur, vol, out, type = 'lowpass', f = 1000, f2 = null, q = 1, a = 0.002) {
    const c = this.ctx; const s = c.createBufferSource(); s.buffer = this.noiseBuf; s.loop = true;
    const fl = c.createBiquadFilter(); fl.type = type; fl.frequency.setValueAtTime(f, t); fl.Q.value = q; if (f2) fl.frequency.exponentialRampToValueAtTime(f2, t + dur);
    const g = c.createGain(); this.env(g, t, a, vol, dur); s.connect(fl); fl.connect(g); g.connect(out); s.start(t, Math.random()); s.stop(t + dur + 0.05);
  }
  spatial(pos, vol) {
    const c = this.ctx; const out = c.createGain(); const pan = c.createStereoPanner ? c.createStereoPanner() : null;
    let v = vol;
    if (pos) {
      const cam = this.G.camera; const dx = pos.x - cam.position.x, dz = pos.z - cam.position.z; const d = Math.hypot(dx, dz);
      v *= 1 / (1 + d / 14); if (d > 120) return null;
      if (pan) { const r = this.G.rig.right; pan.pan.value = clamp((dx * r.x + dz * r.z) / (d + 3), -0.9, 0.9); }
    }
    out.gain.value = v;
    if (pan) { out.connect(pan); pan.connect(this.sfx); } else out.connect(this.sfx);
    setTimeout(() => { try { out.disconnect(); pan && pan.disconnect(); } catch (e) {} }, 4000);
    return out;
  }
  play(name, o = {}) {
    if (!this.ok) return; const c = this.ctx; const t = c.currentTime;
    const out = this.spatial(o.pos, o.vol ?? 0.5); if (!out) return;
    const verbSend = (g) => { const s = c.createGain(); s.gain.value = 0.5; g.connect(s); s.connect(this.verb); };
    switch (name) {
      case 'step': this.noise(t, 0.05, 0.5, out, 'lowpass', frand(500, 900)); break;
      case 'jump': this.noise(t, 0.15, 0.4, out, 'bandpass', 600, 1800, 2); break;
      case 'whoosh': this.noise(t, 0.18, 0.4, out, 'bandpass', 1500, 400, 3); break;
      case 'punch': this.osc('sine', 140, t, 0.14, 0.9, out, 45); this.noise(t, 0.06, 0.6, out, 'lowpass', 2500); break;
      case 'punchFast': this.osc('sine', frand(150, 200), t, 0.07, 0.8, out, 60); this.noise(t, 0.04, 0.4, out, 'highpass', 1500); break;
      case 'heavy': this.osc('sine', 110, t, 0.45, 1, out, 28); this.osc('triangle', 70, t, 0.3, 0.6, out, 30); this.noise(t, 0.25, 0.9, out, 'lowpass', 3000, 200); verbSend(out); break;
      case 'clang': for (const f of [880, 1320, 2150, 3100]) this.osc('sine', f * frand(0.97, 1.03), t, 0.6, 0.18, out); break;
      case 'gunshot': this.noise(t, 0.28, 1, out, 'lowpass', 4000, 300); this.osc('sine', 120, t, 0.12, 0.8, out, 40); verbSend(out); break;
      case 'ricochet': this.osc('sine', 3000, t, 0.25, 0.15, out, 900); break;
      case 'crash': this.noise(t, 0.6, 1, out, 'bandpass', 1800, 400, 0.7); this.osc('sine', 90, t, 0.3, 0.8, out, 35); for (let k = 0; k < 4; k++) this.osc('square', frand(1500, 4000), t + k * 0.05, 0.08, 0.05, out); break;
      case 'bodyHit': this.osc('sine', 100, t, 0.2, 1, out, 40); this.noise(t, 0.1, 0.5, out, 'lowpass', 1200); break;
      case 'explosion': this.noise(t, 2.2, 1, out, 'lowpass', 1200, 80, 0.7, 0.01); this.osc('sine', 60, t, 1.5, 1, out, 20); verbSend(out); break;
      case 'horn': this.osc('square', 392, t, 0.45, 0.25, out); this.osc('square', 494, t, 0.45, 0.2, out); break;
      case 'siren': { const o2 = c.createOscillator(); const g = c.createGain(); o2.type = 'sine'; o2.frequency.setValueAtTime(700, t); for (let k = 0; k < 4; k++) { o2.frequency.linearRampToValueAtTime(1300, t + k * 0.6 + 0.3); o2.frequency.linearRampToValueAtTime(700, t + k * 0.6 + 0.6); } this.env(g, t, 0.05, 0.25, 2.4); o2.connect(g); g.connect(out); o2.start(t); o2.stop(t + 2.6); break; }
      case 'door': this.osc('sine', 220, t, 0.08, 0.5, out, 120); this.noise(t + 0.06, 0.06, 0.4, out, 'lowpass', 900); break;
      case 'standOn': [523, 659, 784, 1046].forEach((f, k) => this.osc('triangle', f, t + k * 0.05, 0.7, 0.18, out, f * 1.01)); this.noise(t, 0.5, 0.3, out, 'highpass', 3000, 8000); verbSend(out); break;
      case 'standOff': [1046, 784, 523].forEach((f, k) => this.osc('triangle', f, t + k * 0.04, 0.3, 0.12, out)); break;
      case 'superjump': this.noise(t, 0.4, 0.7, out, 'bandpass', 300, 2500, 1.5); this.osc('sine', 90, t, 0.3, 0.8, out, 40); break;
      case 'goldenHour': [261, 329, 392, 523, 659, 784].forEach((f, k) => this.osc('sine', f, t + k * 0.08, 2.5, 0.12, out)); this.osc('sine', 65, t, 2.5, 0.5, out, 130); verbSend(out); break;
      case 'rewind': this.osc('sawtooth', 1800, t, 0.8, 0.2, out, 120); this.noise(t, 0.8, 0.3, out, 'bandpass', 4000, 500, 4); break;
      case 'menace': for (let k = 0; k < 4; k++) { this.osc('sawtooth', 55, t + k * 0.32, 0.28, 0.35, out, 52); this.osc('square', 110, t + k * 0.32, 0.2, 0.08, out); } verbSend(out); break;
      case 'charge': this.osc('sawtooth', 120, t, 0.3, 0.2, out, 600); break;
      case 'shout': { const o2 = c.createOscillator(); o2.type = 'sawtooth'; o2.frequency.setValueAtTime(frand(180, 240), t); o2.frequency.exponentialRampToValueAtTime(140, t + 0.12); const f1 = c.createBiquadFilter(); f1.type = 'bandpass'; f1.frequency.value = 800; f1.Q.value = 5; const f2 = c.createBiquadFilter(); f2.type = 'bandpass'; f2.frequency.value = 1200; f2.Q.value = 6; const g = c.createGain(); this.env(g, t, 0.01, 0.5, 0.13); o2.connect(f1); o2.connect(f2); f1.connect(g); f2.connect(g); g.connect(out); o2.start(t); o2.stop(t + 0.2); break; }
      case 'alert': this.osc('square', 880, t, 0.12, 0.2, out); this.osc('square', 660, t + 0.15, 0.12, 0.2, out); break;
      case 'fire': this.noise(t, 1.5, 0.5, out, 'bandpass', 900, 600, 0.5, 0.2); break;
      case 'thunder': this.noise(t, 3.5, 1, out, 'lowpass', 600, 60, 0.6, 0.05); this.osc('sine', 40, t, 2.5, 0.8, out, 25); break;
      case 'ui': this.osc('sine', 880, t, 0.06, 0.25, out, 1200); break;
      case 'select': this.osc('triangle', 660, t, 0.1, 0.3, out); this.osc('triangle', 990, t + 0.06, 0.12, 0.25, out); break;
      case 'toast': this.osc('sine', 1320, t, 0.15, 0.15, out); break;
      case 'memory': [784, 988, 1175].forEach((f, k) => this.osc('sine', f, t + k * 0.09, 0.5, 0.15, out)); verbSend(out); break;
      case 'mission': [523, 659, 784, 1046, 1318].forEach((f, k) => { this.osc('square', f, t + k * 0.1, 0.25, 0.08, out); this.osc('triangle', f / 2, t + k * 0.1, 0.4, 0.15, out); }); verbSend(out); break;
      case 'fail': [392, 330, 262, 196].forEach((f, k) => this.osc('sawtooth', f, t + k * 0.18, 0.4, 0.1, out)); break;
      case 'type': this.osc('square', frand(900, 1100), t, 0.02, 0.04, out); break;
      case 'pickup': this.osc('sine', 988, t, 0.1, 0.3, out); this.osc('sine', 1318, t + 0.08, 0.2, 0.3, out); break;
      case 'cash': [1568, 2093].forEach((f, k) => this.osc('square', f, t + k * 0.07, 0.12, 0.08, out)); break;
      case 'glass': for (let k = 0; k < 8; k++) this.osc('sine', frand(2000, 6000), t + k * 0.02, 0.3, 0.06, out); this.noise(t, 0.3, 0.4, out, 'highpass', 3000); break;
      case 'timestop': this.osc('sine', 1200, t, 1.2, 0.3, out, 60); this.noise(t, 1, 0.4, out, 'bandpass', 2000, 200, 3); verbSend(out); break;
    }
  }
  // ---------- moteur ----------
  engine(v) {
    if (!this.ok) return;
    const c = this.ctx;
    if (this.eng) { const e = this.eng; e.g.gain.setTargetAtTime(0, c.currentTime, 0.1); setTimeout(() => { try { e.o1.stop(); e.o2.stop(); } catch (er) {} }, 500); this.eng = null; }
    if (!v) return;
    const o1 = c.createOscillator(), o2 = c.createOscillator(); o1.type = 'sawtooth'; o2.type = 'square';
    const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 800; f.Q.value = 3;
    const g = c.createGain(); g.gain.value = 0;
    o1.connect(f); o2.connect(f); f.connect(g); g.connect(this.sfx); o1.start(); o2.start();
    this.eng = { o1, o2, f, g, v, gear: 1 };
  }
  // ---------- ambiances ----------
  setupAmbience() {
    const c = this.ctx;
    const mk = (buf, type, freq, q = 0.7) => { const s = c.createBufferSource(); s.buffer = buf; s.loop = true; const fl = c.createBiquadFilter(); fl.type = type; fl.frequency.value = freq; fl.Q.value = q; const g = c.createGain(); g.gain.value = 0; s.connect(fl); fl.connect(g); g.connect(this.amb); s.start(); return { g, fl }; };
    this.ambCity = mk(this.brownBuf, 'lowpass', 500);
    this.ambSea = mk(this.brownBuf, 'lowpass', 900);
    this.ambRain = mk(this.noiseBuf, 'highpass', 2500);
    this.ambWind = mk(this.brownBuf, 'bandpass', 400, 0.5);
  }
  update(dt) {
    if (!this.ok) return;
    const G = this.G; const c = this.ctx; const t = c.currentTime;
    const p = G.camera.position;
    const inCity = Math.abs(p.x) < 600 && p.z > -600 && p.z < 420 && !G.interiorActive;
    const nearSea = !G.interiorActive && p.z > 330 ? clamp((p.z - 330) / 120, 0, 1) : 0;
    const set = (a, v) => a.g.gain.setTargetAtTime(v, t, 0.5);
    set(this.ambCity, inCity ? (G.env.isNight ? 0.25 : 0.45) : 0.05);
    set(this.ambSea, nearSea * (0.5 + 0.35 * Math.sin(t * 0.5)));
    set(this.ambRain, G.interiorActive ? G.env.w.rain * 0.08 : G.env.w.rain * 0.4);
    set(this.ambWind, (p.y > 30 ? 0.5 : 0.08) + G.env.w.wind * 0.15);
    if (this.eng) {
      const e = this.eng, v = e.v; const sp = Math.abs(v.fwdSpeed); const ratio = sp / v.spec.vmax;
      const gears = 5; const gearF = ratio * gears; const gear = Math.min(gears - 1, Math.floor(gearF)); const inGear = gearF - gear;
      const rpm = 0.25 + inGear * 0.75 * (gear === 0 ? 1 : 0.8) + (v.throttle > 0 && sp < 2 ? 0.2 : 0);
      const base = v.spec.bike ? 60 : v.spec.profile === 'truck' ? 28 : v.type === 'sports' || v.type === 'muscle' ? 42 : 34;
      const fr = base * (1 + rpm * 2.4);
      e.o1.frequency.setTargetAtTime(fr, t, 0.05); e.o2.frequency.setTargetAtTime(fr * 0.5, t, 0.05);
      e.f.frequency.setTargetAtTime(400 + rpm * 1800 + Math.abs(v.throttle) * 600, t, 0.05);
      e.g.gain.setTargetAtTime(v.dead ? 0 : 0.07 + Math.abs(v.throttle) * 0.08, t, 0.05);
    }
  }
  // ---------- musique procédurale ----------
  setMood(m) { this.nextMood = m; }
  schedule() {
    if (!this.ok) return; const c = this.ctx;
    if (this.G.settings.volMusic <= 0.001) { this.musicT = c.currentTime + 0.1; return; }
    while (this.musicT < c.currentTime + 0.25) { this.playStep(this.musicT); this.musicT += this.stepDur; }
  }
  get stepDur() { const bpm = { explore: 96, combat: 128, boss: 140, menace: 80, sad: 70, victory: 110, drive: 118, tension: 100, credits: 92, silent: 90, night: 84 }[this.mood || 'explore'] || 96; return 60 / bpm / 4; }
  playStep(t) {
    const s = this.step % 16;
    if (s === 0 && this.bar % 2 === 0 && this.nextMood !== this.mood) { this.mood = this.nextMood; }
    const m = this.mood || 'explore'; if (m === 'silent') { this.step++; if (s === 15) this.bar++; return; }
    const P = {
      explore: { root: 50, prog: [0, 5, 3, 7], scale: [0, 2, 3, 5, 7, 9, 10], kick: [0, 6, 10], snare: [4, 12], hat: 2, bassPat: [0, 0, 7, 0, 10, 0, 7, 5], pad: 'triangle', lead: 0.25, bright: 1200 },
      night: { root: 45, prog: [0, 8, 3, 10], scale: [0, 2, 3, 5, 7, 8, 10], kick: [0, 10], snare: [8], hat: 4, bassPat: [0, 0, 0, 7, 0, 0, 10, 0], pad: 'sine', lead: 0.12, bright: 800 },
      drive: { root: 52, prog: [0, 3, 5, 3], scale: [0, 2, 3, 5, 7, 9, 10], kick: [0, 4, 8, 12], snare: [4, 12], hat: 1, bassPat: [0, 12, 0, 12, 0, 12, 10, 7], pad: 'sawtooth', lead: 0.3, bright: 1800 },
      combat: { root: 52, prog: [0, 1, 0, -2], scale: [0, 1, 3, 5, 7, 8, 10], kick: [0, 3, 8, 11], snare: [4, 12], hat: 1, bassPat: [0, 0, 12, 0, 0, 13, 12, 10], pad: 'sawtooth', lead: 0.45, bright: 2500 },
      boss: { root: 47, prog: [0, 1, 6, 5], scale: [0, 1, 3, 5, 6, 8, 10], kick: [0, 2, 4, 8, 10, 12, 14], snare: [4, 12], hat: 1, bassPat: [0, 12, 0, 13, 0, 12, 6, 7], pad: 'sawtooth', lead: 0.6, bright: 3000 },
      menace: { root: 40, prog: [0, 1, 0, 6], scale: [0, 1, 3, 4, 6, 7, 10], kick: [0, 8], snare: [], hat: 0, bassPat: [0, 0, 0, 0, 1, 0, 0, 0], pad: 'sawtooth', lead: 0, bright: 500 },
      tension: { root: 45, prog: [0, 0, 1, 0], scale: [0, 1, 3, 5, 7, 8, 10], kick: [0, 7, 10], snare: [12], hat: 2, bassPat: [0, 0, 0, 0, 0, 0, 1, 0], pad: 'triangle', lead: 0.1, bright: 900 },
      sad: { root: 45, prog: [0, 8, 5, 7], scale: [0, 2, 3, 5, 7, 8, 10], kick: [], snare: [], hat: 0, bassPat: [0, 0, 0, 0, 0, 0, 0, 0], pad: 'sine', lead: 0.18, bright: 700 },
      victory: { root: 53, prog: [0, 5, 7, 5], scale: [0, 2, 4, 5, 7, 9, 11], kick: [0, 8], snare: [4, 12], hat: 2, bassPat: [0, 0, 7, 0, 12, 0, 7, 0], pad: 'triangle', lead: 0.5, bright: 2000 },
      credits: { root: 48, prog: [0, 9, 5, 7], scale: [0, 2, 4, 5, 7, 9, 11], kick: [0, 10], snare: [4, 12], hat: 2, bassPat: [0, 0, 7, 0, 9, 0, 7, 4], pad: 'triangle', lead: 0.35, bright: 1500 },
    }[m];
    const out = this.music; const chordRoot = P.root + P.prog[this.bar % P.prog.length];
    // batterie
    if (P.kick.includes(s)) { this.osc('sine', 150, t, 0.25, 0.9, out, 40); }
    if (P.snare.includes(s)) { this.noise(t, 0.14, 0.4, out, 'highpass', 1200); this.osc('triangle', 220, t, 0.08, 0.2, out, 120); }
    if (P.hat && s % P.hat === 0) this.noise(t, 0.03, s % 4 === 2 ? 0.16 : 0.08, out, 'highpass', 8000);
    // basse
    if (s % 2 === 0) { const iv = P.bassPat[(s / 2) % 8]; if (iv !== undefined && (iv !== 0 || s % 4 === 0)) { const c = this.ctx; const o = c.createOscillator(); o.type = 'sawtooth'; o.frequency.value = NOTE(chordRoot - 12 + iv); const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.setValueAtTime(P.bright * 0.5, t); f.frequency.exponentialRampToValueAtTime(150, t + 0.2); f.Q.value = 6; const g = c.createGain(); this.env(g, t, 0.005, 0.32, this.stepDur * 1.8); o.connect(f); f.connect(g); g.connect(out); o.start(t); o.stop(t + 0.4); } }
    // accords
    if (s === 0 || (m === 'explore' && (s === 6 || s === 10))) {
      const sc = P.scale; const deg = sc.map((x) => x);
      for (const k of [0, 2, 4, 6]) { const n = chordRoot + deg[k % deg.length] + (k >= 7 ? 12 : 0); const c = this.ctx; const o = c.createOscillator(); o.type = P.pad; o.frequency.value = NOTE(n); const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = P.bright; const g = c.createGain(); const dur = s === 0 ? this.stepDur * (m === 'sad' || m === 'menace' ? 15 : 5) : this.stepDur * 2; this.env(g, t, m === 'sad' ? 0.3 : 0.02, P.pad === 'sawtooth' ? 0.035 : 0.06, dur); o.connect(f); f.connect(g); g.connect(out); const sd = this.ctx.createGain(); sd.gain.value = 0.4; g.connect(sd); sd.connect(this.verb); o.start(t); o.stop(t + dur + 0.4); }
    }
    // mélodie
    if (P.lead > 0 && Math.random() < P.lead * (s % 2 === 0 ? 1 : 0.4)) {
      const n = chordRoot + 12 + P.scale[Math.floor(Math.random() * P.scale.length)] + (Math.random() < 0.3 ? 12 : 0);
      this.osc(m === 'boss' || m === 'combat' ? 'square' : 'triangle', NOTE(n), t, this.stepDur * (Math.random() < 0.3 ? 3 : 1.5), 0.05, out);
    }
    this.step++; if (s === 15) this.bar++;
  }
}
