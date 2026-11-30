// Moteur de mission : chapitres découpés en étapes (points de contrôle), API de script asynchrone
// (déplacements, dialogues, choix, combats, boss, poursuites, cinématiques), gestion des échecs et de la mort.
import * as THREE from 'three';
import { NPC } from '../actors/npcs.js';
import { POI, terrainHeight } from '../world/layout.js';
import { frand, clamp } from '../core/util.js';

export class Abort extends Error { constructor(r) { super(r || 'abort'); this.abort = true; } }
export class Fail extends Error { constructor(r) { super(r); this.fail = true; } }

export const CHAR = {
  jonas: { name: 'Jonas', color: '#ffcf4a' }, marco: { name: 'Marco', color: '#ff8a5a' }, kanda: { name: 'Pr. Kanda', color: '#9fd8ff' },
  lucia: { name: 'Lucia', color: '#ff7af0' }, bastien: { name: 'Insp. Bastien', color: '#7fa8ff' }, moretti: { name: 'Sal Moretti', color: '#d9823a' },
  mira: { name: 'Mira Vesper', color: '#c9b8ff' }, vera: { name: 'Vera Vesper', color: '#ff9ab8' }, serpente: { name: 'Don Ottavio Serpente', color: '#7dff9a' },
  garnier: { name: 'Commissaire Garnier', color: '#e8e8e8' }, corvo: { name: 'Le Corvo', color: '#b07aff' }, falco: { name: 'Nico Falco', color: '#ff4f6a' },
  valcourt: { name: 'Dorian Valcourt', color: '#ff3b3b' }, giuseppe: { name: 'Giuseppe Jourdain', color: '#e0c890' }, nonna: { name: 'Signora Roux', color: '#f0d0b0' },
  pesce: { name: 'Signor Pesce', color: '#a0e0c0' }, clerk: { name: 'Vendeuse', color: '#ffd0e0' }, thug: { name: 'Voyou', color: '#9a9a9a' }, voice: { name: '???', color: '#ff5fd2' }, tonino: { name: 'Tonino', color: '#ffb060' },
};

export class Story {
  constructor(G, chapters) {
    this.G = G; this.chapters = chapters; this.chapter = 0; this.step = 0; this.active = false; this.token = 0;
    this.spawned = []; this.actors = {}; this.marker = null; this.started = false; this.complete = false;
    this.beamMat = new THREE.MeshBasicMaterial({ color: 0xffcf4a, transparent: true, opacity: 0.35, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide });
    this.beam = new THREE.Mesh(new THREE.CylinderGeometry(1.2, 1.2, 90, 20, 1, true), this.beamMat); this.beam.visible = false; G.scene.add(this.beam);
    this.ring = new THREE.Mesh(new THREE.TorusGeometry(2.2, 0.12, 8, 40), new THREE.MeshBasicMaterial({ color: 0xffcf4a })); this.ring.rotation.x = Math.PI / 2; this.ring.visible = false; G.scene.add(this.ring);
    this.frameWaiters = [];
    G.events.on('death', (e) => { if (e.actor === G.player) this.onPlayerDeath(); });
  }
  // ----------- boucle -----------
  tick(dt) {
    const G = this.G;
    for (let i = this.frameWaiters.length - 1; i >= 0; i--) { const w = this.frameWaiters[i]; if (w.tok !== this.token) { this.frameWaiters.splice(i, 1); w.rej(new Abort()); continue; } let ok = false; try { ok = w.fn(dt); } catch (e) { this.frameWaiters.splice(i, 1); w.rej(e); continue; } if (ok) { this.frameWaiters.splice(i, 1); w.res(ok); } }
    // repère du chapitre suivant en exploration libre
    if (!this.active && !this.complete && G.state === 'play') {
      const ch = this.chapters[this.chapter]; if (!ch) return;
      const p = this.startPos(ch);
      G.hud.markers = [{ pos: p, label: ch.letter || '!', color: '#ffcf4a' }];
      if (!G.hud.objective || G.hud.objective.free !== ch.id) G.hud.setObjective(`Chapitre ${this.chapter} — rends-toi au repère « ${ch.letter} » : ${ch.where}`, p, { free: ch.id });
      this.showBeam(p);
      const pp = G.player.vehicle ? G.player.vehicle.pos : G.player.pos;
      if (Math.hypot(pp.x - p.x, pp.z - p.z) < 5 && Math.abs(pp.y - p.y) < 6 && !G.player.vehicle) this.startChapter();
    }
    if (this.beam.visible) { this.beamMat.opacity = 0.25 + Math.sin(G.time * 3) * 0.08; this.ring.rotation.z += dt; this.ring.scale.setScalar(1 + Math.sin(G.time * 4) * 0.08); }
  }
  startPos(ch) { const p = ch.start.poi ? POI[ch.start.poi] : ch.start; return new THREE.Vector3(p.x, p.y ?? Math.max(0.14, terrainHeight(p.x, p.z)), p.z); }
  showBeam(p, color = 0xffcf4a) { if (!p) { this.beam.visible = this.ring.visible = false; return; } this.beam.visible = this.ring.visible = true; this.beam.position.set(p.x, (p.y || 0) + 45, p.z); this.ring.position.set(p.x, (p.y || 0) + 0.3, p.z); this.beamMat.color.set(color); this.ring.material.color.set(color); }
  async startChapter() {
    const G = this.G; if (this.active) return;
    this.active = true; this.step = 0; G.hud.markers = []; this.showBeam(null);
    const ch = this.chapters[this.chapter];
    G.save.write();
    await this.runFrom(ch);
  }
  async runFrom(ch) {
    const G = this.G;
    while (this.step < ch.steps.length) {
      const tok = ++this.token;
      try {
        this.cp = null;
        await ch.steps[this.step](this.api(tok));
        this.cleanup(false);
        this.step++;
      } catch (e) {
        if (e && (e.abort || e.fail)) {
          if (tok !== this.token && !e.fail && !this._dead) return; // annulé par chargement
          await this.handleFailure(e);
          continue;
        }
        console.error(e); this.step++; // ne bloque jamais le joueur
      }
    }
    // chapitre terminé
    this.cleanup(true);
    this.active = false; this.chapter++;
    if (this.chapter >= 1) G.flags.standAwakened = true; if (this.chapter >= 4) G.stand.unlocked.gold = true; if (this.chapter >= 8) G.stand.unlocked.rewind = true;
    G.hud.setObjective(null); G.hud.showBoss(null);
    G.player.controlsEnabled = true; G.rig.clearCine(); G.hud.letterbox(false); G.env.locked = false; G.populationDensity = 1; G.trafficDensity = 1;
    G.save.write();
    if (this.chapter >= this.chapters.length) this.complete = true;
  }
  async handleFailure(e) {
    const G = this.G; this._dead = false;
    this.cleanup(false);
    G.hud.showBoss(null); G.rig.clearCine(); G.hud.letterbox(false); G.renderer.u.uMenace.value = 0;
    const msg = e.fail ? e.message : null;
    await G.deathScreen(msg);
    const cp = this.cp || this.lastCp;
    if (G.interiorActive && !(cp && cp.interior)) G.leaveInteriorInstant();
    G.player.respawn(cp ? new THREE.Vector3(cp.x, cp.y ?? 0.2, cp.z) : null);
    G.police.clear(true); G.projectiles.clear();
    G.player.controlsEnabled = true; G.setState('play');
    await G.hud.fadeIn(0.8);
  }
  onPlayerDeath() {
    const G = this.G;
    if (this.active) { this._dead = true; this.token++; for (const w of this.frameWaiters) w.rej(new Abort()); this.frameWaiters.length = 0; if (this._sleep) this._sleep.forEach((r) => r(new Abort())); }
    else G.freeRoamDeath();
  }
  cleanup(final) {
    const G = this.G;
    for (const o of this.spawned) {
      if (o.keep && !final) continue;
      if (o instanceof NPC || o.model) { G.npcs.remove(o); }
      else if (o.mesh) { o.storyRef = false; if (o !== G.player.vehicle) G.vehicles.remove(o); }
      else if (o.cleanup) o.cleanup();
    }
    this.spawned = this.spawned.filter((o) => o.keep && !final && !o.disposed);
    G.interactables = G.interactables.filter((i) => !i.story);
    G.hud.markers = [];
    this.showBeam(null);
    G.projectiles.clear();
  }
  // ----------- API de script -----------
  api(tok) {
    const G = this.G, story = this;
    const check = () => { if (tok !== story.token) throw new Abort(); };
    const frame = (fn) => new Promise((res, rej) => { check(); story.frameWaiters.push({ fn, res, rej, tok }); });
    const S = {
      G, story, check,
      get flags() { return G.flags; }, get rep() { return G.rep; },
      wait: (s) => { let t = 0; return frame((dt) => (t += dt) >= s); },
      until: (fn, timeout = 0, failMsg = null) => { let t = 0; return frame((dt) => { t += dt; if (timeout && t > timeout) { if (failMsg) throw new Fail(failMsg); return true; } return fn(); }); },
      checkpoint(x, z, y, interior) { story.cp = story.lastCp = { x, z, y, interior }; },
      async goTo(pos, text, o = {}) {
        check(); const p = new THREE.Vector3(pos.x, pos.y ?? 0.14, pos.z);
        G.hud.setObjective(text, p); story.showBeam(p, o.color);
        const r = o.radius || 4;
        await frame(() => { const pp = G.player.vehicle ? G.player.vehicle.pos : G.player.pos; if (o.onFoot && G.player.vehicle) return false; if (o.inVehicle && !G.player.vehicle) return false; return Math.hypot(pp.x - p.x, pp.z - p.z) < (G.player.vehicle ? r * 2.2 : r) && Math.abs(pp.y - p.y) < (o.dy || 6); });
        story.showBeam(null); G.hud.setObjective(null); G.audio.play('pickup', { vol: 0.4 });
      },
      objective(text, target) { G.hud.setObjective(text, target ? new THREE.Vector3(target.x, target.y || 0, target.z) : null); },
      async talk(lines, o = {}) {
        check();
        const wasCtl = G.player.controlsEnabled; G.player.controlsEnabled = true;
        G.setState('dialogue'); G.hud.letterbox(true);
        if (G.player.vehicle && o.exitCar !== false) G.vehicles.exit(G.player, true);
        G.player.vel.set(0, 0, 0);
        for (const L of lines) {
          check();
          if (typeof L === 'function') { await L(); continue; }
          const [who, text, lo = {}] = L; const c = CHAR[who];
          const actor = who === 'jonas' ? G.player : story.actors[who];
          if (actor && o.cam !== false && !lo.noCam) S.shotOn(actor, lo.shot);
          if (actor && actor.model) { actor.anim.talk = true; if (actor !== G.player) actor.faceTo(G.player.pos); else if (story.actors[o.with]) G.player.faceTo(story.actors[o.with].pos); }
          if (lo.pose && actor) actor.model.setPose(lo.pose); if (lo.anim && actor) actor.model.play(lo.anim, lo.animDur || 1);
          if (lo.menace) { G.fx.menace((actor || G.player).pos.clone().setY((actor || G.player).pos.y + 2.2), 3); G.audio.play('menace', { vol: 0.5 }); }
          if (lo.sfx) G.audio.play(lo.sfx, { vol: 0.7 });
          await G.hud.say(c ? c.name : (who === 'narr' ? '' : who), text, { color: c?.color, auto: lo.auto });
          if (actor && actor.model) actor.anim.talk = false;
        }
        G.hud.letterbox(false); if (o.keepCam !== true) G.rig.clearCine(); G.setState('play'); G.player.controlsEnabled = wasCtl;
        check();
      },
      async choice(prompt, options, o = {}) {
        check(); G.setState('dialogue'); G.hud.letterbox(true); G.renderer.u.uMenace.value = 0.25;
        const id = await G.hud.choose(prompt, options, o);
        G.renderer.u.uMenace.value = 0; G.hud.letterbox(false); G.setState('play'); if (!o.keepCam) G.rig.clearCine();
        check(); return id;
      },
      shotOn(actor, kind = 'close') {
        const p = actor.pos; const f = new THREE.Vector3(Math.sin(actor.yaw), 0, Math.cos(actor.yaw)); const r = new THREE.Vector3(f.z, 0, -f.x);
        const head = p.clone().setY(p.y + actor.height * 0.88);
        let cp;
        if (kind === 'wide') cp = head.clone().addScaledVector(f, 5).addScaledVector(r, 2.5).setY(p.y + 2.2);
        else if (kind === 'low') cp = head.clone().addScaledVector(f, 2.2).addScaledVector(r, 0.6).setY(p.y + 0.5);
        else cp = head.clone().addScaledVector(f, 1.9).addScaledVector(r, 0.75 * (actor === G.player ? -1 : 1)).setY(head.y + 0.05);
        // éviter de traverser un mur
        const t = G.col.raycast(head.x, head.y, head.z, cp.x, cp.y, cp.z); if (t < 1) cp = head.clone().lerp(cp, Math.max(0.3, t - 0.05));
        G.rig.setCine(cp, head, kind === 'wide' ? 50 : 38, 5);
      },
      cam(pos, look, fov = 45, speed = 3) { G.rig.setCine(new THREE.Vector3(...pos), new THREE.Vector3(...look), fov, speed); },
      camReset() { G.rig.clearCine(); },
      spawn(key, o) {
        check();
        const n = G.npcs.spawn({ story: true, persistent: true, talkable: false, brain: 'idle', ...o });
        n.storyKey = key; if (key) story.actors[key] = n; if (o.name) n.displayName = o.name;
        if (o.outline !== false && o.named) n.model.addOutline();
        story.spawned.push(n); if (o.keep) n.keep = true; return n;
      },
      enemies(list, o = {}) {
        const out = [];
        for (const e of list) {
          const n = S.spawn(null, { profile: e.profile || 'enemy', team: e.team || 'enemy', brain: 'hostile', weapon: e.gun ? 'gun' : null, hp: e.hp || 70, dmg: e.dmg || 7, x: e.x, z: e.z, y: e.y ?? G.col.groundAt(e.x, e.z, (e.y ?? 0) + 2), look: e.look, aggroRange: 60 });
          n.aggroRange = e.aggro || 60; n.runSpeed = e.speed || 5.6; out.push(n);
        }
        return out;
      },
      async fight(list, text = 'Élimine les ennemis', o = {}) {
        check(); const foes = Array.isArray(list) && list[0] instanceof NPC ? list : S.enemies(list);
        G.audio.setMood(o.music || 'combat');
        G.hud.setObjective(`${text} (${foes.length})`);
        await frame(() => { const n = foes.filter((f) => f.alive).length; G.hud.objective && (G.hud.el.obj.innerHTML = `<span class="obj-k">OBJECTIF</span> ${text} (${n})`); if (o.protect) for (const p of o.protect) if (!p.alive) throw new Fail(`${p.displayName} n'a pas survécu.`); return n === 0; });
        G.hud.setObjective(null); G.audio.setMood(o.after || 'explore');
        return foes;
      },
      async boss(boss, o = {}) {
        check(); story.spawned.push(boss); G.audio.setMood('boss');
        await G.hud.card(`<div class="stand-card"><small>${o.user}</small><h1>「${boss.standName}」</h1><em>${o.desc || ''}</em></div>`, 2.4, 'standcard');
        boss.activate();
        await frame(() => { G.hud.showBoss(`${o.user} — 「${boss.standName}」`, boss.hp / boss.maxHp); if (o.protect) for (const p of o.protect) if (!p.alive) throw new Fail(`${p.displayName} n'a pas survécu.`); return boss.defeated; });
        G.hud.showBoss(null); G.audio.setMood('tension'); G.projectiles.clear();
        for (const a of [...G.actors]) if (a.team === 'enemy' && a !== boss && a.alive && a.summonOf === boss) a.die();
        G.hitstop(0.3); G.renderer.u.uFlash.value = 0.6; G.fx.pop('VICTOIRE', boss.pos.clone().setY(boss.pos.y + 2.5), 'pop big', 1.4);
        G.rep.addFame(4);
        return boss;
      },
      vehicle(type, x, z, heading = 0, o = {}) { const v = G.vehicles.spawn(type, { x, z, heading, persistent: true, ...o }); v.storyRef = true; story.spawned.push(v); if (o.keep) v.keep = true; return v; },
      interact(pos, label, o = {}) {
        check();
        return new Promise((res, rej) => {
          const it = { pos: new THREE.Vector3(pos.x, pos.y ?? G.player.pos.y, pos.z), label, radius: o.radius || 0.6, story: true, onUse: () => { G.interactables.splice(G.interactables.indexOf(it), 1); G.audio.play('pickup', { vol: 0.5 }); res(); } };
          G.interactables.push(it);
          if (o.marker !== false) G.hud.markers.push({ pos: it.pos, color: '#4fd7ff', label: '?' });
          story.frameWaiters.push({ fn: () => false, res, rej, tok });
        });
      },
      async title(n, title, sub) {
        check(); G.audio.setMood('silent');
        await G.hud.card(`<div class="chap"><small>CHAPITRE ${n}</small><h1>${title}</h1><em>${sub}</em></div>`, 4, 'chapter');
      },
      async news(lines) {
        if (!lines.length) return;
        check(); G.setState('dialogue');
        await G.hud.card(`<div class="news"><div class="np-head">LA GAZZETTA DI FIAMMA</div><div class="np-date">Édition spéciale</div>${lines.map((l, i) => `<div class="${i ? 'np-sub' : 'np-main'}">${l}</div>`).join('')}</div>`, 4 + lines.length * 1.2, 'newspaper');
        G.setState('play');
      },
      setTime(h, lock = true) { G.env.setTime(h); G.env.locked = lock; G.env.envT = 99; },
      weather(w, instant = true) { G.env.setWeather(w, instant); },
      music(m) { G.audio.setMood(m); },
      freeze(on) { G.player.controlsEnabled = !on; if (on) G.player.vel.set(0, 0, 0); },
      async fade(fn) { await G.hud.fadeOut(0.5); check(); if (fn) await fn(); await G.hud.fadeIn(0.6); check(); },
      teleport(x, z, yaw, y) { G.player.pos.set(x, y ?? G.col.groundAt(x, z, 999), z); G.player.vel.set(0, 0, 0); if (yaw !== undefined) { G.player.yaw = yaw; G.rig.yaw = yaw + Math.PI; } },
      async enter(interior) { await G.enterInterior(interior); check(); },
      async exit() { await G.leaveInterior(); check(); },
      protect(...actors) { for (const a of actors) a.protected = false; story._protect = actors; },
      async timer(sec, text, fn) {
        let t = sec; G.hud.timer = true;
        await frame((dt) => { t -= dt; G.hud.el.obj.innerHTML = `<span class="obj-k">${Math.ceil(t)} s</span> ${text}`; if (t <= 0) throw new Fail('Temps écoulé.'); return fn(); });
        G.hud.timer = false;
      },
      async qte(key, text, window = 2.5) {
        check(); G.setState('qte'); G.qteKey = key; const el = G.hud.el.card; el.className = 'card show qte'; el.innerHTML = `<div class="qte-box"><kbd>${G.input.label(key)}</kbd><span>${text}</span><div class="qte-bar"></div></div>`;
        let t = 0; let ok = false;
        await frame((dt) => { t += dt / Math.max(0.05, G.timeScale); el.querySelector('.qte-bar').style.width = (1 - t / window) * 100 + '%'; if (G.input.hit(key)) { ok = true; return true; } return t >= window; });
        el.classList.remove('show'); G.qteKey = null; G.setState('play'); return ok;
      },
      ally(n, lines) { n.brain = 'ally'; n.team = 'ally'; if (lines) n.allyLines = lines; },
      flag(k, v) { G.flags[k] = v; },
      keep(o) { o.keep = true; return o; },
    };
    return S;
  }
}
