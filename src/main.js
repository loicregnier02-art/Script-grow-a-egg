// L'ÉCHO DORÉ — point d'entrée : construction du monde, boucle de jeu, états, intérieurs, sauvegarde, menus.
import * as THREE from 'three';
import { Input } from './core/input.js';
import { Emitter, clamp, damp, frand } from './core/util.js';
import { Renderer } from './gfx/renderer.js';
import { Environment } from './gfx/environment.js';
import { FX } from './gfx/fx.js';
import { CollisionWorld } from './world/collision.js';
import { createMaterials, buildCity } from './world/city.js';
import { buildTerrain } from './world/terrain.js';
import { buildNature } from './world/nature.js';
import { buildInteriors, INTERIORS } from './world/interiors.js';
import * as layout from './world/layout.js';
import { CameraRig } from './actors/camera.js';
import { Player, Stand } from './actors/player.js';
import { NPCs } from './actors/npcs.js';
import { Projectiles } from './actors/combat.js';
import { Vehicles } from './vehicles/traffic.js';
import { Police } from './systems/police.js';
import { Reputation } from './systems/reputation.js';
import { WorldEvents } from './systems/events.js';
import { Audio } from './audio/audio.js';
import { HUD } from './ui/hud.js';
import { Story } from './story/runner.js';
import { CHAPTERS } from './story/chapters.js';
import { TouchControls, IS_TOUCH } from './ui/touch.js';

const $ = (id) => document.getElementById(id);
const SETTINGS_KEY = 'echo-dore-settings', SAVE_KEY = 'echo-dore-save';
const defaults = { quality: IS_TOUCH ? 0 : 2, sens: 1, invert: false, volMaster: 0.8, volMusic: 0.6, volSfx: 0.8, textSpeed: 1, touchSens: 2 };
let settings = { ...defaults };
try { Object.assign(settings, JSON.parse(localStorage.getItem(SETTINGS_KEY) || '{}')); } catch (e) {}
const saveSettings = () => { try { localStorage.setItem(SETTINGS_KEY, JSON.stringify(settings)); } catch (e) {} };

const G = window.G = {
  settings, events: new Emitter(), actors: [], interactables: [], tickers: [], flags: {}, layout,
  time: 0, timeScale: 1, hitstopT: 0, timeStop: 0, state: 'loading', interiorActive: null, populationDensity: 1, trafficDensity: 1,
};
G.wait = (s, real = true) => new Promise((r) => setTimeout(r, s * 1000));
G.hitstop = (s) => { G.hitstopT = Math.max(G.hitstopT, s); };
G.setState = (s) => {
  G.state = s;
  document.body.dataset.state = s;
  if (s === 'play') G.input.lock();
};

async function progress(p, msg) { $('load-fill').style.width = p + '%'; $('load-msg').textContent = msg; await new Promise((r) => setTimeout(r, 16)); }

async function boot() {
  await progress(3, 'Initialisation du rendu...');
  const R = G.renderer = new Renderer($('game'), settings);
  G.scene = R.scene; G.camera = R.camera;
  G.input = new Input(R.canvas);
  G.audio = new Audio(G);
  await progress(8, 'Ciel et lumière de Porto Fiamma...');
  G.env = new Environment(R, R.scene, settings);
  G.col = new CollisionWorld();
  await progress(15, 'Peinture des façades...');
  const M = createMaterials();
  await progress(35, 'Construction de la ville...');
  G.world = buildCity(R.scene, G.col, M);
  await progress(55, 'Sculpture des collines et de la mer...');
  G.terrain = buildTerrain(R.scene);
  await progress(65, 'Plantation des forêts...');
  G.nature = buildNature(R.scene, G.world, G.col, settings.quality);
  await progress(72, 'Aménagement des intérieurs...');
  buildInteriors(G);
  await progress(80, 'Réveil des habitants...');
  G.fx = new FX(G);
  G.rep = new Reputation(G);
  G.vehicles = new Vehicles(G);
  G.npcs = new NPCs(G);
  G.projectiles = new Projectiles(G);
  G.player = new Player(G);
  G.stand = new Stand(G, G.player);
  G.rig = new CameraRig(G);
  G.police = new Police(G);
  G.hud = new HUD(G);
  G.story = new Story(G, CHAPTERS);
  G.worldEvents = new WorldEvents(G);
  G.save = { write: writeSave, read: readSave };
  G.env.onThunder = () => G.audio.play('thunder', { vol: 0.8 });
  // portes
  for (const d of G.world.doors) {
    if (d.interior === 'towerLift') G.interactables.push({ pos: new THREE.Vector3(d.x, 0.14, d.z), label: d.label, radius: 1, onUse: () => teleportFade(G.world.landmarks.towerTop, Math.PI) });
    else if (d.interior === 'towerDown') G.interactables.push({ pos: new THREE.Vector3(d.x, d.y, d.z), label: d.label, radius: 1, onUse: () => teleportFade({ x: layout.POI.tower.x - 2, y: 0.14, z: layout.POI.tower.z }, -Math.PI / 2) });
    else if (d.interior && INTERIORS[d.interior]) G.interactables.push({ pos: new THREE.Vector3(d.x, 0.14, d.z), label: d.label, radius: 1, onUse: () => G.enterInterior(d.interior, d) });
  }
  // éclairage dynamique : réserve fixe de lumières ponctuelles (pas de recompilation des shaders)
  G.lightPool = []; for (let k = 0; k < 6; k++) { const l = new THREE.PointLight(0xffd9a0, 0, 24, 2); R.scene.add(l); G.lightPool.push(l); }
  G.headlight = new THREE.SpotLight(0xfff2d8, 0, 60, 0.55, 0.5, 1.2); R.scene.add(G.headlight, G.headlight.target);
  await progress(92, 'Compilation des shaders...');
  G.player.pos.set(-280, 0.14, 9);
  G.env.update(0.016, G.camera.position, G.player.pos);
  R.renderer.compile(R.scene, R.camera);
  await progress(100, 'Prêt.');
  setupMenus();
  if (IS_TOUCH) G.touch = new TouchControls(G);
  G.setState('menu');
  $('loading').classList.add('done');
  showMainMenu();
  requestAnimationFrame(loop);
  window.__done = true;
}

// ---------------- intérieurs ----------------
async function teleportFade(p, yaw) {
  G.setState('dialogue'); await G.hud.fadeOut(0.4);
  G.player.pos.set(p.x, p.y ?? 0.14, p.z); G.player.vel.set(0, 0, 0); G.player.yaw = yaw; G.rig.yaw = yaw + Math.PI;
  await G.wait(0.2); G.setState('play'); await G.hud.fadeIn(0.5);
}
G.enterInterior = async (key, door) => {
  const I = INTERIORS[key]; if (!I) return;
  if (G.police.heat > 0 && !G.story.active) { G.hud.toast('Impossible d\'entrer : la police te recherche !', 'bad'); return; }
  const prev = G.state; G.setState('dialogue');
  await G.hud.fadeOut(0.45);
  G.returnPos = door ? new THREE.Vector3(door.x, 0.14, door.z) : new THREE.Vector3(layout.POI[key].x, 0.14, layout.POI[key].z);
  G.returnYaw = door ? door.yaw : 0;
  G.interiorActive = key; G.npcs.clearAmbient(); G.vehicles.clearTraffic();
  G.player.pos.copy(I.spawn); G.player.vel.set(0, 0, 0); G.player.yaw = Math.PI; G.rig.yaw = 0; G.rig.pitch = 0.15;
  if (G.stand.active) G.stand.toggle(false);
  G.audio.play('door', { vol: 0.6 });
  await G.wait(0.25);
  G.setState(prev === 'play' ? 'play' : prev);
  if (G.state !== 'play' && !G.story.active) G.setState('play');
  await G.hud.fadeIn(0.5);
};
G.leaveInterior = async () => {
  if (!G.interiorActive) return;
  const prev = G.state; G.setState('dialogue');
  await G.hud.fadeOut(0.45);
  G.leaveInteriorInstant();
  await G.wait(0.2); G.setState(prev === 'dialogue' && !G.story.active ? 'play' : prev === 'dialogue' ? 'play' : prev); await G.hud.fadeIn(0.5);
};
G.leaveInteriorInstant = () => {
  const p = G.returnPos || new THREE.Vector3(layout.POI.apartment.x, 0.14, layout.POI.apartment.z);
  G.interiorActive = null; G.player.pos.copy(p); G.player.vel.set(0, 0, 0); G.player.yaw = G.returnYaw || 0; G.rig.yaw = G.player.yaw + Math.PI;
  G.audio.play('door', { vol: 0.6 });
};

// ---------------- mort ----------------
G.deathScreen = async (msg) => {
  G.setState('dead'); G.audio.play('fail', { vol: 0.6 }); G.audio.setMood('silent');
  const d = $('death'); d.querySelector('.death-msg').textContent = msg || (G.player.alive ? '' : 'Jonas est tombé... mais l\'histoire continue.');
  d.classList.add('show'); G.renderer.u.uSat.value = 0.1;
  await G.wait(3.2); await G.hud.fadeOut(0.6);
  d.classList.remove('show'); G.renderer.u.uSat.value = 1.12;
  G.projectiles.clear(); G.timeStop = 0; G.timeScale = 1;
};
G.freeRoamDeath = async () => {
  await G.wait(1.5);
  await G.deathScreen(G.police.heat > 0 ? 'Les médecins de San Marco t\'ont recousu. La police a perdu ta trace.' : 'Les médecins de l\'Hôpital San Marco t\'ont remis sur pied.');
  if (G.interiorActive) G.leaveInteriorInstant();
  const h = G.world.landmarks.hospital; const fee = Math.min(G.rep.money, Math.round(G.rep.money * 0.1 + 20)); G.rep.money -= fee;
  G.player.respawn(new THREE.Vector3(h.x, 0.14, h.z)); G.police.clear(true);
  G.setState('play'); await G.hud.fadeIn(0.8); G.hud.toast(`Frais d'hôpital : -${fee} €`, 'bad'); G.audio.setMood('explore');
};

// ---------------- sauvegarde ----------------
function writeSave() {
  try {
    const flags = {}; for (const k in G.flags) { const v = G.flags[k]; if (typeof v !== 'object' || v === null || k === 'finalAllies') flags[k] = v; }
    const data = { v: 1, chapter: G.story.chapter, flags, rep: G.rep.serialize(), hours: G.env.hours, weather: G.env.weather,
      stand: { unlocked: G.stand.unlocked, dmgMul: G.stand.dmgMul }, pos: G.interiorActive ? null : [G.player.pos.x, G.player.pos.y, G.player.pos.z], date: Date.now() };
    localStorage.setItem(SAVE_KEY, JSON.stringify(data));
    $('save-ind').classList.remove('show'); void $('save-ind').offsetWidth; $('save-ind').classList.add('show');
  } catch (e) { console.warn('save failed', e); }
}
function canAutoSave() { return G.state === 'play' && !G.story.active && G.player.alive && G.police.heat === 0; }
addEventListener('visibilitychange', () => { if (document.hidden && G.story && canAutoSave()) writeSave(); });
addEventListener('pagehide', () => { if (G.story && canAutoSave()) writeSave(); });
function readSave() { try { return JSON.parse(localStorage.getItem(SAVE_KEY) || 'null'); } catch (e) { return null; } }
function loadSave(d) {
  G.story.chapter = d.chapter; Object.assign(G.flags, d.flags); G.rep.load(d.rep);
  G.env.setTime(d.hours); G.env.setWeather(d.weather, true);
  Object.assign(G.stand.unlocked, d.stand.unlocked); G.stand.dmgMul = d.stand.dmgMul;
  const ch = CHAPTERS[d.chapter];
  if (ch) { const p = G.story.startPos(ch); G.player.pos.set(p.x + 4, p.y ?? 0.14, p.z + 4); }
  else if (d.pos) G.player.pos.set(...d.pos);
  if (d.chapter >= CHAPTERS.length) G.story.complete = true;
}

// ---------------- menus ----------------
function showMainMenu() {
  $('menu').classList.add('show'); $('btn-continue').style.display = readSave() ? '' : 'none';
  G.rig.setCine(new THREE.Vector3(-120, 60, 150), new THREE.Vector3(40, 40, -40), 50, 10);
  G.env.setTime(19.3); G.env.locked = true;
}
function startGame(load) {
  G.audio.init();
  if (IS_TOUCH) { try { const r = document.documentElement.requestFullscreen?.(); if (r && r.then) r.then(() => screen.orientation?.lock?.('landscape').catch(() => {})).catch(() => {}); } catch (e) {} }
  $('menu').classList.remove('show'); G.rig.clearCine(); G.env.locked = false;
  if (load) { loadSave(readSave()); G.setState('play'); G.audio.setMood('explore'); G.hud.toast('Partie chargée.', 'good'); }
  else { try { localStorage.removeItem(SAVE_KEY); } catch (e) {} G.setState('play'); G.story.startChapter(); }
}
function setupMenus() {
  const twice = (btn, label, fn) => { let armed = 0; const orig = btn.textContent; btn.onclick = () => { if (Date.now() - armed < 3000) { btn.textContent = orig; fn(); return; } armed = Date.now(); btn.textContent = label; setTimeout(() => { btn.textContent = orig; }, 3000); }; };
  $('btn-new').onclick = () => startGame(false);
  if (readSave()) twice($('btn-new'), 'Écraser la sauvegarde ? Reclique', () => startGame(false));
  $('btn-continue').onclick = () => startGame(true);
  document.querySelectorAll('[data-open]').forEach((b) => (b.onclick = () => { G.audio.init(); $(b.dataset.open).classList.add('show'); }));
  document.querySelectorAll('[data-close]').forEach((b) => (b.onclick = () => { $(b.dataset.close).classList.remove('show'); }));
  $('btn-resume').onclick = () => togglePause(false);
  $('btn-save').onclick = () => { if (G.story.active) G.hud.toast('Pendant une mission, la partie est sauvegardée au début du chapitre. Hors mission : sauvegarde auto toutes les 45 s.', 'info'); else { writeSave(); G.hud.toast('Partie sauvegardée.', 'good'); } };
  twice($('btn-quit'), 'Progression du chapitre perdue ? Reclique', () => location.reload());
  $('btn-map').onclick = () => { togglePause(false); openMap(true); };
  // options
  const q = $('opt-quality'), s = $('opt-sens'), inv = $('opt-invert'), vm = $('opt-vol'), vmu = $('opt-music'), vs = $('opt-sfx'), ts = $('opt-text'), tsn = $('opt-touch');
  q.value = settings.quality; s.value = settings.sens; inv.checked = settings.invert; vm.value = settings.volMaster; vmu.value = settings.volMusic; vs.value = settings.volSfx; ts.value = settings.textSpeed;
  const apply = () => {
    const nq = +q.value; const qc = nq !== settings.quality;
    Object.assign(settings, { quality: nq, sens: +s.value, invert: inv.checked, volMaster: +vm.value, volMusic: +vmu.value, volSfx: +vs.value, textSpeed: +ts.value, touchSens: +tsn.value });
    saveSettings(); G.audio.applyVolumes();
    if (qc) { G.renderer.applyQuality(); G.hud.toast('Qualité graphique appliquée (ombres/forêts : au prochain lancement).', 'info'); }
  };
  tsn.value = settings.touchSens;
  [q, s, inv, vm, vmu, vs, ts].forEach((e) => (e.onchange = apply)); tsn.oninput = tsn.onchange = apply;
  G.renderer.canvas.addEventListener('click', () => { if (G.state === 'play') G.input.lock(); G.audio.init(); });
  document.addEventListener('pointerlockchange', () => { if (!document.pointerLockElement && G.state === 'play' && !G._ignoreUnlock) togglePause(true); G._ignoreUnlock = false; });
}
function togglePause(on) {
  if (on && G.state !== 'play') return;
  if (on) { G.setState('pause'); $('pause').classList.add('show'); G.input.unlock(); $('pause-stats').innerHTML = `Chapitre ${Math.min(G.story.chapter, CHAPTERS.length - 1)} / ${CHAPTERS.length - 1} · ${G.rep.title} · Honneur ${Math.round(G.rep.karma)} · ${Math.round(G.rep.stats.playTime / 60)} min de jeu`; }
  else { $('pause').classList.remove('show'); document.querySelectorAll('.panel.show').forEach((p) => p.classList.remove('show')); G.setState('play'); }
}
function openMap(on) {
  if (on) { G.prevState = G.state; G.setState('map'); G.input.unlock(); G.hud.toggleMap(true); }
  else { G.hud.toggleMap(false); G.setState('play'); }
}

// ---------------- boucle ----------------
const clock = new THREE.Clock();
const tmpV = new THREE.Vector3();
function loop() {
  requestAnimationFrame(loop);
  const realDt = Math.min(clock.getDelta(), 0.05);
  const I = G.input; const st = G.state;
  // touches globales
  if (I.pressed.has('Escape')) {
    G._ignoreUnlock = true;
    if (st === 'play') togglePause(true); else if (st === 'pause') togglePause(false); else if (st === 'map') openMap(false); else if (st === 'menu-quick') G.hud.qmClose?.();
  }
  if (I.pressed.has('KeyM')) { if (st === 'play') { G._ignoreUnlock = true; openMap(true); } else if (st === 'map') openMap(false); }
  if (st === 'dialogue' && (I.pressed.has('Space') || I.pressed.has('Enter') || I.pressed.has('KeyE') || I.mPressed[0])) G.hud.advance();
  if ((st === 'dialogue' || st === 'menu-quick') && G.hud.keyChoice) for (let k = 1; k <= 5; k++) if (I.pressed.has('Digit' + k) || I.pressed.has('Numpad' + k)) G.hud.keyChoice(k - 1);
  const running = st !== 'menu' && st !== 'pause' && st !== 'map' && st !== 'loading';
  const P = G.player, S = G.stand, U = G.renderer.u;
  if (running) {
    if (st === 'play' && (I.locked || I.noLock)) G.rig.input(I.mdx, I.mdy, settings.sens, settings.invert);
    if (I.wheel) G.rig.zoom = clamp(G.rig.zoom + I.wheel * 0.1, 0.6, 1.8);
    let pdt = realDt, wdt = realDt;
    if (G.hitstopT > 0) { G.hitstopT -= realDt; pdt = 0; wdt = 0; }
    const ts = G.timeScale * (S.goldT > 0 ? 0.25 : 1);
    wdt *= ts;
    if (G.timeStop > 0) { G.timeStop -= realDt; wdt = 0; pdt = S.goldT > 0 ? pdt * 0.7 : 0; U.uFreeze.value = damp(U.uFreeze.value, 1, 10, realDt); if (G.timeStop <= 0) G.audio.play('timestop', { vol: 0.4 }); }
    else U.uFreeze.value = damp(U.uFreeze.value, 0, 6, realDt);
    G.time += wdt; G.rep.stats.playTime += realDt;
    // sauvegarde automatique toutes les 45 s en exploration libre
    G.autoSaveT = (G.autoSaveT ?? 45) - realDt;
    if (G.autoSaveT <= 0) { G.autoSaveT = 45; if (canAutoSave()) writeSave(); }
    G.env.update(st === 'menu' ? realDt : wdt, G.camera.position, P.vehicle ? P.vehicle.pos : P.pos);
    P.update(wdt, pdt); P.sync(pdt);
    S.update(wdt, pdt);
    G.npcs.update(wdt);
    const wantEnter = st === 'play' && I.hit('KeyF') && !P.vehicle && P.alive && P.controlsEnabled;
    G.vehicles.update(wdt);
    if (wantEnter) G.vehicles.tryEnter(P);
    G.police.update(wdt);
    G.projectiles.update(wdt);
    for (let i = G.tickers.length - 1; i >= 0; i--) if (G.tickers[i](wdt)) G.tickers.splice(i, 1);
    G.worldEvents.update(wdt);
    G.story.tick(realDt);
    G.rep.stats.distance += Math.hypot(P.vel.x, P.vel.z) * pdt;
    // le joueur meurt hors mission
    if (!P.alive && !G._deathHandled) { G._deathHandled = true; }
    if (P.alive) G._deathHandled = false;
    // musique selon la situation (hors scénario)
    if (!G.story.active && st === 'play') G.audio.setMood(G.police.heat > 0 ? 'combat' : P.vehicle && P.vehicle.speedAbs > 15 ? 'drive' : G.env.isNight ? 'night' : 'explore');
  } else if (st === 'menu') {
    G.time += realDt; G.env.update(realDt, G.camera.position, tmpV.set(0, 0, 0));
    G.rig.cine && G.rig.cine.pos.applyAxisAngle(new THREE.Vector3(0, 1, 0), realDt * 0.03);
  }
  G.fx.update(realDt);
  G.rig.update(realDt, realDt);
  animateWorld(realDt);
  updateLights();
  G.audio.update(realDt);
  if (st !== 'menu' && st !== 'loading') G.hud.update(realDt);
  if (G.touch) G.touch.update();
  // étalonnage
  U.uGold.value = damp(U.uGold.value, S.goldT > 0 ? 1 : 0, 6, realDt);
  U.uMenace.value = damp(U.uMenace.value, 0, 0.8, realDt);
  U.uFlash.value = damp(U.uFlash.value, 0, 5, realDt);
  U.uSpeed.value = damp(U.uSpeed.value, P.vehicle ? clamp((P.vehicle.speedAbs - 25) / 30, 0, 0.6) : P.sprinting ? 0.08 : 0, 5, realDt);
  U.uDamage.value = damp(U.uDamage.value, P.alive ? clamp(1 - P.hp / P.maxHp - 0.55, 0, 0.45) * 2 : 0.8, 3, realDt);
  G.renderer.render(G.time);
  I.endFrame();
}
function animateWorld(dt) {
  const t = G.time; G.terrain.update(t); G.nature.update(t, G.env.w.wind);
  const night = G.env.nightFactor;
  for (const m of G.world.nightMats) m.emissiveIntensity = night * 1.6;
  G.world.lampHeadMat.emissiveIntensity = night * 4;
  for (const s of G.world.signs) s.emissiveIntensity = 0.25 + night * 1.5;
  for (const a of G.world.animated) {
    if (a.type === 'ferris') { a.hub.rotation.z = t * 0.05; for (const c of a.cabins) c.rotation.z = -t * 0.05; }
    else if (a.type === 'lighthouse') { a.pivot.rotation.y = t * 0.8; a.beam.visible = night > 0.3; }
    else if (a.type === 'blink') a.mesh.visible = Math.floor(t * 1.2) % 2 === 0;
    else if (a.type === 'fountain' && Math.random() < 0.7 && G.camera.position.distanceTo(tmpV.set(a.x, a.y, a.z)) < 70) G.fx.smoke.spawn({ x: a.x, y: a.y, z: a.z, vx: frand(-1.2, 1.2), vy: frand(2.5, 4), vz: frand(-1.2, 1.2), g: 9, drag: 0.3, life: 0.9, s0: 0.25, s1: 0.5, r: 0.75, gg: 0.88, b: 1, a: 0.5 });
  }
}
let lightT = 0;
function updateLights() {
  const pool = G.lightPool; lightT -= 1 / 60;
  if (G.interiorActive) {
    const L = INTERIORS[G.interiorActive].lights;
    pool.forEach((l, k) => { const s = L[k]; if (s) { l.position.copy(s.pos); l.color.set(s.color); l.intensity = s.intensity; l.distance = 18; } else l.intensity = 0; });
  } else if (lightT <= 0) {
    lightT = 0.4;
    const night = G.env.nightFactor; const cp = G.camera.position;
    if (night > 0.2) {
      const near = G.world.lampSpots.map((s) => [s, (s.lx - cp.x) ** 2 + (s.lz - cp.z) ** 2]).sort((a, b) => a[1] - b[1]).slice(0, pool.length);
      pool.forEach((l, k) => { const s = near[k]?.[0]; if (s) { l.position.set(s.lx, s.ly - 0.4, s.lz); l.color.set(0xffd09a); l.intensity = 30 * night; l.distance = 22; } else l.intensity = 0; });
    } else pool.forEach((l) => (l.intensity = 0));
  }
  // phares de la voiture du joueur
  const v = G.player.vehicle; const hl = G.headlight;
  if (v && !v.dead && (G.env.nightFactor > 0.3 || G.env.w.fog > 0.5)) { const f = v.fwd; hl.intensity = 60; hl.position.set(v.pos.x + f.x * v.spec.len * 0.5, v.pos.y + 0.8, v.pos.z + f.z * v.spec.len * 0.5); hl.target.position.set(v.pos.x + f.x * 20, v.pos.y - 1, v.pos.z + f.z * 20); }
  else hl.intensity = 0;
}

boot().catch((e) => { console.error(e); $('load-msg').textContent = 'Erreur : ' + e.message; });
