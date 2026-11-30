// Interface : HUD (santé, Écho, étoiles, argent, horloge), minimap + GPS, grande carte, objectifs, notifications,
// dialogues cinématiques avec choix minutés, menus (titre, pause, options), écrans de chapitre/journal/fin.
import * as THREE from 'three';
import { XS, ZS, POI, DISTRICTS, districtAt, MR_SAMPLES } from '../world/layout.js';
import { gridPath } from '../vehicles/traffic.js';
import { WEATHER_NAMES } from '../gfx/environment.js';
import { clamp, formatMoney } from '../core/util.js';

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s).replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));

export class HUD {
  constructor(G) {
    this.G = G;
    this.el = { hud: $('hud'), hp: $('hp-fill'), hpLag: $('hp-lag'), en: $('en-fill'), st: $('st-fill'), money: $('money'), stars: $('stars'), clock: $('clock'), weather: $('weather'), title: $('rep-title'), obj: $('objective'), toasts: $('toasts'), hint: $('hint'), sub: $('subtitle'), dlg: $('dialogue'), dName: $('dlg-name'), dText: $('dlg-text'), dChoices: $('dlg-choices'), dTimer: $('dlg-timer'), district: $('district'), speedo: $('speedo'), boss: $('bossbar'), bossName: $('boss-name'), bossFill: $('boss-fill'), card: $('card'), fade: $('fade'), qm: $('quickmenu'), bigmap: $('bigmap'), letter: $('letterbox'), standUI: $('stand-ui'), dist: $('obj-dist') };
    this.mini = $('minimap'); this.mctx = this.mini.getContext('2d');
    this.mapCanvas = document.createElement('canvas'); this.mapCanvas.width = this.mapCanvas.height = 1024; this.drawBaseMap();
    this.toastList = []; this.lastDistrict = ''; this.objective = null; this.waypoint = null; this.route = null; this.routeT = 0;
    this.markers = []; this.hpLag = 1;
    this.dlgResolve = null; this.typing = null;
    $('bigmap-canvas').addEventListener('click', (e) => this.onMapClick(e));
  }
  // ---------- carte de base (pré-rendue) ----------
  w2m(x, z, S = 1024) { return [(x + 1000) / 2000 * S, (z + 1060) / 2000 * S]; }
  drawBaseMap() {
    const c = this.mapCanvas.getContext('2d'); const S = 1024;
    c.fillStyle = '#16384a'; c.fillRect(0, 0, S, S);
    // terre
    const land = (x0, z0, x1, z1, col) => { const [a, b] = this.w2m(x0, z0), [d, e] = this.w2m(x1, z1); c.fillStyle = col; c.fillRect(a, b, d - a, e - b); };
    land(-1000, -1060, 1000, 420, '#2c4a2c'); land(-1000, 409, 20, 470, '#c9b27c'); land(20, 409, 600, 482, '#55585c');
    land(-1000, -1060, 1000, -578, '#4a4a32');
    // quartiers
    for (let i = 0; i < XS.length - 1; i++) for (let j = 0; j < ZS.length - 1; j++) {
      const cx = (XS[i] + XS[i + 1]) / 2, cz = (ZS[j] + ZS[j + 1]) / 2; const d = districtAt(cx, cz);
      const col = { downtown: '#4a4436', commercial: '#4a3a34', residential: '#3e4a3a', industrial: '#3c4248', beach: '#4a4636', outskirts: '#34482f' }[d] || '#333';
      land(XS[i], ZS[j], XS[i + 1], ZS[j + 1], col);
    }
    // routes
    c.strokeStyle = '#a7a7a0'; c.lineCap = 'round';
    for (let i = 0; i < XS.length; i++) { c.lineWidth = i === 0 || i === XS.length - 1 ? 5 : 3; const [a, b] = this.w2m(XS[i], ZS[0]), [, e] = this.w2m(XS[i], ZS[ZS.length - 1]); c.beginPath(); c.moveTo(a, b); c.lineTo(a, e); c.stroke(); }
    for (let j = 0; j < ZS.length; j++) { c.lineWidth = j === 0 ? 5 : 3; const [a, b] = this.w2m(XS[0], ZS[j]), [d] = this.w2m(XS[XS.length - 1], ZS[j]); c.beginPath(); c.moveTo(a, b); c.lineTo(d, b); c.stroke(); }
    c.lineWidth = 3; c.beginPath(); MR_SAMPLES.forEach((p, k) => { const [a, b] = this.w2m(p.x, p.z); k ? c.lineTo(a, b) : c.moveTo(a, b); }); c.stroke();
    { const [a, b] = this.w2m(560, -320), [d] = this.w2m(690, -320); c.beginPath(); c.moveTo(a, b); c.lineTo(d, b); c.stroke(); }
    c.fillStyle = 'rgba(255,255,255,0.75)'; c.font = 'bold 15px Bangers, Impact, sans-serif'; c.textAlign = 'center';
    const lbl = [['downtown', 0, -60], ['commercial', 360, -200], ['residential', -380, -100], ['industrial', 300, 300], ['beach', -300, 440], ['mountain', 0, -700], ['forest', -800, -200], ['forest', 800, 100]];
    for (const [k, x, z] of lbl) { const [a, b] = this.w2m(x, z); c.fillText(DISTRICTS[k].name.toUpperCase(), a, b); }
  }
  // ---------- notifications ----------
  toast(text, kind = '') {
    const d = document.createElement('div'); d.className = 'toast ' + kind; d.innerHTML = esc(text);
    this.el.toasts.appendChild(d); setTimeout(() => d.classList.add('out'), 3600); setTimeout(() => d.remove(), 4200);
    while (this.el.toasts.children.length > 5) this.el.toasts.firstChild.remove();
    this.G.audio.play(kind.startsWith('memory') ? 'memory' : 'toast', { vol: 0.3 });
  }
  subtitle(name, text, dur = 4) {
    this.el.sub.innerHTML = name ? `<b>${esc(name)} :</b> ${esc(text)}` : esc(text); this.el.sub.classList.add('show');
    clearTimeout(this.subT); this.subT = setTimeout(() => this.el.sub.classList.remove('show'), dur * 1000);
  }
  setObjective(text, target = null, opts = {}) {
    this.objective = text ? { text, target, ...opts } : null;
    this.el.obj.innerHTML = text ? `<span class="obj-k">OBJECTIF</span> ${esc(text)}` : ''; this.el.obj.classList.toggle('show', !!text);
    if (text) this.el.obj.classList.remove('flash'), void this.el.obj.offsetWidth, this.el.obj.classList.add('flash');
    this.route = null; this.routeT = 0;
  }
  showBoss(name, frac) { if (name === null) { this.el.boss.classList.remove('show'); return; } this.el.boss.classList.add('show'); this.el.bossName.textContent = name; this.el.bossFill.style.width = clamp(frac, 0, 1) * 100 + '%'; }
  // ---------- cartes de titre ----------
  async card(html, dur = 3.5, cls = '') {
    const c = this.el.card; c.className = 'card show ' + cls; c.innerHTML = html;
    await this.G.wait(dur, true); c.classList.remove('show'); await this.G.wait(0.6, true);
  }
  async fadeOut(t = 0.6) { this.el.fade.style.transition = `opacity ${t}s`; this.el.fade.style.opacity = 1; await this.G.wait(t, true); }
  async fadeIn(t = 0.6) { this.el.fade.style.transition = `opacity ${t}s`; this.el.fade.style.opacity = 0; await this.G.wait(t, true); }
  letterbox(on) { this.el.letter.classList.toggle('on', on); this.el.hud.classList.toggle('cine', on); }
  // ---------- dialogues ----------
  say(name, text, o = {}) {
    const G = this.G;
    return new Promise((res) => {
      const d = this.el.dlg; d.classList.add('show'); d.style.setProperty('--accent', o.color || '#ffcf4a');
      this.el.dName.textContent = name || ''; this.el.dName.style.display = name ? '' : 'none';
      this.el.dChoices.innerHTML = ''; this.el.dTimer.style.width = '0';
      d.classList.toggle('narr', !name);
      let i = 0; const full = text; this.el.dText.textContent = '';
      clearInterval(this.typing);
      const speed = G.settings.textSpeed || 1;
      this.typing = setInterval(() => { i += 2 * speed; this.el.dText.textContent = full.slice(0, i); if (i % 6 === 0) G.audio.play('type', { vol: 0.15 }); if (i >= full.length) { clearInterval(this.typing); this.typing = null; } }, 22);
      const done = () => { d.classList.remove('show'); res(); };
      this.dlgAdvance = () => {
        if (this.typing) { clearInterval(this.typing); this.typing = null; this.el.dText.textContent = full; return; }
        this.dlgAdvance = null; done();
      };
      if (o.auto) setTimeout(() => { if (this.dlgAdvance) { if (this.typing) { clearInterval(this.typing); this.typing = null; } this.dlgAdvance = null; done(); } }, o.auto * 1000);
    });
  }
  advance() { if (this.dlgAdvance) this.dlgAdvance(); }
  choose(prompt, options, o = {}) {
    const G = this.G;
    return new Promise((res) => {
      const d = this.el.dlg; d.classList.add('show'); d.classList.remove('narr');
      d.style.setProperty('--accent', o.color || '#ff5fd2');
      this.el.dName.textContent = o.name || 'CHOIX'; this.el.dName.style.display = '';
      this.el.dText.textContent = prompt;
      const box = this.el.dChoices; box.innerHTML = '';
      let picked = false; const opts = options.filter((x) => !x.hidden);
      const pick = (op) => { if (picked || op.disabled) return; picked = true; clearInterval(tm); G.audio.play('select', { vol: 0.5 }); box.innerHTML = ''; this.el.dTimer.style.width = '0'; d.classList.remove('show'); this.keyChoice = null; res(op.id); };
      opts.forEach((op, k) => {
        const b = document.createElement('button'); b.className = 'choice' + (op.disabled ? ' disabled' : '') + (op.tag ? ' ' + op.tag : '');
        b.innerHTML = `<span class="ck">${k + 1}</span> ${esc(op.text)}${op.hint ? `<small>${esc(op.hint)}</small>` : ''}`;
        b.onclick = () => pick(op); box.appendChild(b);
      });
      this.keyChoice = (n) => { if (opts[n]) pick(opts[n]); };
      let tm = null;
      if (o.timer) {
        const t0 = performance.now(); const T = o.timer * 1000;
        tm = setInterval(() => { const u = (performance.now() - t0) / T; this.el.dTimer.style.width = (1 - u) * 100 + '%'; if (u >= 1) { const def = opts.find((x) => x.id === o.default) || opts[opts.length - 1]; pick(def); } }, 50);
      }
      G.input.unlock();
    });
  }
  quickMenu(title, options, cb) {
    const G = this.G; const q = this.el.qm; q.innerHTML = `<div class="qm-title">${esc(title)}</div>`;
    G.setState('menu-quick');
    const close = (id) => { q.classList.remove('show'); this.keyChoice = null; G.setState('play'); if (id) cb(id); };
    options.forEach((op, k) => { const b = document.createElement('button'); b.className = 'choice' + (op.disabled ? ' disabled' : ''); b.innerHTML = `<span class="ck">${k + 1}</span> ${esc(op.text)}`; b.onclick = () => !op.disabled && close(op.id); q.appendChild(b); });
    const x = document.createElement('button'); x.className = 'choice small'; x.textContent = 'Partir'; x.onclick = () => close(null); q.appendChild(x);
    this.keyChoice = (n) => { const op = options[n]; if (op && !op.disabled) close(op.id); else if (n === options.length) close(null); };
    q.classList.add('show'); G.input.unlock();
    this.qmClose = () => close(null);
  }
  // ---------- carte ----------
  toggleMap(on) {
    const G = this.G; const show = on ?? !this.el.bigmap.classList.contains('show');
    this.el.bigmap.classList.toggle('show', show);
    if (show) this.drawBigMap();
  }
  drawBigMap() {
    const cv = $('bigmap-canvas'); const S = Math.min(innerWidth, innerHeight) * 0.86; cv.width = cv.height = S; const c = cv.getContext('2d');
    c.drawImage(this.mapCanvas, 0, 0, S, S);
    const G = this.G; const k = S / 1024;
    c.font = `${Math.round(16 * k + 6)}px "Segoe UI Symbol", sans-serif`; c.textAlign = 'center'; c.textBaseline = 'middle';
    for (const key in POI) { const p = POI[key]; const [x, y] = this.w2m(p.x, p.z, S); c.fillStyle = 'rgba(0,0,0,0.55)'; c.beginPath(); c.arc(x, y, 9 * k + 4, 0, 7); c.fill(); c.fillStyle = '#fff'; c.fillText(p.icon, x, y + 1); }
    for (const m of this.markers) { const [x, y] = this.w2m(m.pos.x, m.pos.z, S); c.fillStyle = m.color || '#ffcf4a'; c.beginPath(); c.arc(x, y, 9, 0, 7); c.fill(); c.fillStyle = '#000'; c.font = 'bold 12px sans-serif'; c.fillText(m.label || '!', x, y + 1); }
    if (this.objective?.target) { const t = this.objective.target; const [x, y] = this.w2m(t.x, t.z, S); c.strokeStyle = '#ffcf4a'; c.lineWidth = 3; c.beginPath(); c.arc(x, y, 14, 0, 7); c.stroke(); }
    if (this.waypoint) { const [x, y] = this.w2m(this.waypoint.x, this.waypoint.z, S); c.fillStyle = '#ff5fd2'; c.beginPath(); c.moveTo(x, y); c.lineTo(x - 8, y - 18); c.lineTo(x + 8, y - 18); c.fill(); }
    const pp = G.player.vehicle ? G.player.vehicle.pos : G.player.pos; const [x, y] = this.w2m(pp.x, pp.z, S);
    c.save(); c.translate(x, y); c.rotate(-G.player.yaw + Math.PI); c.fillStyle = '#4fd7ff'; c.beginPath(); c.moveTo(0, -11); c.lineTo(8, 8); c.lineTo(0, 4); c.lineTo(-8, 8); c.fill(); c.restore();
    $('bigmap-info').innerHTML = `<b>${esc(G.rep.title)}</b> · Honneur ${Math.round(G.rep.karma)} · Célébrité ${Math.round(G.rep.fame)} · ${formatMoney(G.rep.money)}<br><small>Clic : placer/retirer un point de passage GPS</small>`;
  }
  onMapClick(e) {
    const cv = e.target; const r = cv.getBoundingClientRect(); const S = cv.width;
    const mx = (e.clientX - r.left) / r.width * S, my = (e.clientY - r.top) / r.height * S;
    const x = mx / S * 2000 - 1000, z = my / S * 2000 - 1060;
    if (this.waypoint && Math.hypot(this.waypoint.x - x, this.waypoint.z - z) < 40) this.waypoint = null; else this.waypoint = new THREE.Vector3(x, 0, z);
    this.route = null; this.routeT = 0; this.drawBigMap(); this.G.audio.play('ui', { vol: 0.4 });
  }
  // ---------- mise à jour par image ----------
  update(dt) {
    const G = this.G, P = G.player, R = G.rep, S = G.stand;
    const hpF = clamp(P.hp / P.maxHp, 0, 1); this.el.hp.style.width = hpF * 100 + '%';
    this.hpLag = Math.max(hpF, this.hpLag - dt * 0.4); this.el.hpLag.style.width = this.hpLag * 100 + '%';
    this.el.hp.classList.toggle('low', hpF < 0.3);
    this.el.en.style.width = S.energy + '%'; this.el.st.style.width = P.stamina + '%';
    this.el.standUI.classList.toggle('on', S.active); this.el.standUI.classList.toggle('hidden', !G.flags.standAwakened);
    this.el.money.textContent = formatMoney(R.money);
    const h = G.police.heat; let st = ''; for (let i = 0; i < 5; i++) st += `<i class="${i < h ? 'on' : ''} ${G.police.searching ? 'blink' : ''}">★</i>`;
    this.el.stars.innerHTML = st; this.el.stars.classList.toggle('show', h > 0);
    this.el.clock.textContent = G.env.clock; this.el.weather.textContent = WEATHER_NAMES[G.env.weather];
    this.el.title.textContent = R.title; this.el.title.className = R.karma >= 25 ? 'good' : R.karma <= -25 ? 'bad' : '';
    // indication d'interaction
    const hint = P.interactHint; let ht = '';
    if (G.state === 'play') {
      if (hint) ht = `<kbd>${G.input.label('KeyE')}</kbd> ${esc(hint.label)}`;
      else if (!P.vehicle) { const v = G.vehicles.list.find((v) => !v.dead && !v.locked && v.pos.distanceTo(P.pos) < 4.2); if (v) ht = `<kbd>${G.input.label('KeyF')}</kbd> ${v.driver || v.npcDriver ? 'Voler' : 'Monter'} — ${esc(v.spec.name)}`; }
    }
    this.el.hint.innerHTML = ht; this.el.hint.classList.toggle('show', !!ht);
    // quartier
    const pp = P.vehicle ? P.vehicle.pos : P.pos;
    const d = G.interiorActive ? '' : districtAt(pp.x, pp.z);
    if (d && d !== this.lastDistrict) { this.lastDistrict = d; const dd = this.el.district; dd.textContent = DISTRICTS[d].name; dd.style.color = DISTRICTS[d].color; dd.classList.remove('show'); void dd.offsetWidth; dd.classList.add('show'); }
    // compteur
    if (P.vehicle) { this.el.speedo.classList.add('show'); this.el.speedo.innerHTML = `<b>${Math.round(P.vehicle.kmh)}</b><small>km/h</small><div class="veh-hp"><div style="width:${clamp(P.vehicle.hp / P.vehicle.maxHp, 0, 1) * 100}%"></div></div><div class="veh-name">${esc(P.vehicle.spec.name)}</div>`; }
    else this.el.speedo.classList.remove('show');
    // distance objectif
    if (this.objective?.target && !G.interiorActive) { const t = this.objective.target; this.el.dist.textContent = Math.round(Math.hypot(t.x - pp.x, t.z - pp.z)) + ' m'; } else this.el.dist.textContent = '';
    this.drawMinimap(dt);
  }
  drawMinimap(dt) {
    const G = this.G, c = this.mctx, S = this.mini.width; const P = G.player;
    const pp = P.vehicle ? P.vehicle.pos : P.pos;
    const ppm = P.vehicle ? 0.75 - Math.min(0.35, P.vehicle.speedAbs / 100) : 0.95; // pixels par mètre
    const k = ppm / (1024 / 2000);
    const r = G.rig.yaw;
    c.save(); c.clearRect(0, 0, S, S);
    c.beginPath(); c.arc(S / 2, S / 2, S / 2 - 2, 0, 7); c.clip();
    c.fillStyle = '#16384a'; c.fillRect(0, 0, S, S);
    c.translate(S / 2, S / 2); c.rotate(r); c.scale(k, k);
    const [mx, my] = this.w2m(pp.x, pp.z); c.translate(-mx, -my);
    if (!G.interiorActive) c.drawImage(this.mapCanvas, 0, 0);
    const target = this.objective?.target || this.waypoint;
    this.routeT -= dt;
    if (target && !G.interiorActive && (this.routeT <= 0 || !this.route)) { this.routeT = 1.5; const path = gridPath(pp, target); path.push(target); this.route = path; }
    if (target && this.route && !G.interiorActive) {
      c.strokeStyle = this.objective?.target ? '#ffcf4a' : '#ff5fd2'; c.lineWidth = 4 / k; c.lineJoin = 'round'; c.lineCap = 'round'; c.beginPath();
      c.moveTo(mx, my);
      for (const p of this.route) { const [x, y] = this.w2m(p.x, p.z); c.lineTo(x, y); } c.stroke();
    }
    const dot = (x, z, col, rad = 3) => { const [a, b] = this.w2m(x, z); c.fillStyle = col; c.beginPath(); c.arc(a, b, rad / k, 0, 7); c.fill(); };
    for (const a of G.actors) { if (!a.alive || a === P || a.hidden) continue; if (a.team === 'enemy' || a.brain === 'hostile' || a.state === 'fight') dot(a.pos.x, a.pos.z, '#ff3b3b', 3); else if (a.team === 'police' && G.police.heat > 0) dot(a.pos.x, a.pos.z, '#3b7bff', 3); else if (a.team === 'ally') dot(a.pos.x, a.pos.z, '#4fff8a', 3); }
    for (const v of G.vehicles.list) if (v.spec.police && v.siren) dot(v.pos.x, v.pos.z, (Math.floor(G.time * 4) % 2) ? '#ff3b3b' : '#3b7bff', 4);
    for (const m of this.markers) dot(m.pos.x, m.pos.z, m.color || '#ffcf4a', 5);
    if (target) dot(target.x, target.z, this.objective?.target ? '#ffcf4a' : '#ff5fd2', 6);
    c.restore();
    c.save(); c.translate(S / 2, S / 2);
    const cr = Math.cos(r), sr = Math.sin(r);
    if (target) {
      const dx = target.x - pp.x, dz = target.z - pp.z; const dd = Math.hypot(dx, dz) * ppm;
      if (dd > S / 2 - 10) { const ex = (dx * cr - dz * sr), ey = (dx * sr + dz * cr); const l = Math.hypot(ex, ey) || 1; c.fillStyle = this.objective?.target ? '#ffcf4a' : '#ff5fd2'; c.beginPath(); c.arc(ex / l * (S / 2 - 10), ey / l * (S / 2 - 10), 6, 0, 7); c.fill(); }
    }
    c.fillStyle = '#ffcf4a'; c.font = 'bold 13px sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle';
    c.fillText('N', sr * (S / 2 - 12), -cr * (S / 2 - 12));
    c.rotate(r - (P.vehicle ? P.vehicle.heading : P.yaw)); c.fillStyle = '#4fd7ff'; c.strokeStyle = '#000'; c.lineWidth = 2; c.beginPath(); c.moveTo(0, 9); c.lineTo(7, -7); c.lineTo(0, -3); c.lineTo(-7, -7); c.closePath(); c.fill(); c.stroke();
    c.restore();
    c.strokeStyle = 'rgba(255,207,74,0.8)'; c.lineWidth = 3; c.beginPath(); c.arc(S / 2, S / 2, S / 2 - 2, 0, 7); c.stroke();
  }
}
