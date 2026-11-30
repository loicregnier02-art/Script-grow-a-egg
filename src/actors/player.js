// Jonas "JoJo" Jourdain : contrôles, combat au corps à corps, interactions, et son Écho « GOLDEN HOUR ».
import * as THREE from 'three';
import { Actor } from './actor.js';
import { Humanoid, POSE_NAMES } from './humanoid.js';
import { strike, friendly } from './combat.js';
import { clamp, damp, dampAngle, frand, fpick } from '../core/util.js';

export const JONAS_LOOK = {
  skin: '#e7b994', shirt: '#14141c', pants: '#1c1c2a', shoes: '#2a1408', hair: '#1a1014', hairStyle: 'pompadour',
  coat: '#2d2a6e', accessory: 'gold', outline: true, eyes: '#3a6aa0', height: 1.04, build: 1.05, longSleeves: true,
};

export class Player extends Actor {
  constructor(G) {
    super(G, { name: 'Jonas', kind: 'player', team: 'player', hp: 160, look: JONAS_LOOK, x: -280, z: 9 });
    this.stamina = 100; this.sprinting = false; this.combo = 0; this.comboT = 0; this.atkCD = 0;
    this.slowT = 0; this.history = []; this.histT = 0; this.regenT = 0; this.poseT = 0; this.poseIdx = 0;
    this.controlsEnabled = true; this.crouch = false; this.interactHint = null; this.jumpBuffer = 0; this.coyote = 0;
    this.respawnPoint = new THREE.Vector3(-280, 0.14, 9);
  }
  target(range = 5, arc = 0.2) {
    let best = null, bd = 1e9; const f = this.G.rig.forward;
    for (const a of this.G.actors) {
      if (a === this || !a.alive || a.vehicle || friendly(this, a) || a.hidden) continue;
      const dx = a.pos.x - this.pos.x, dz = a.pos.z - this.pos.z; const d = Math.hypot(dx, dz);
      if (d > range) continue;
      const dot = (dx * f.x + dz * f.z) / (d || 1);
      if (dot < arc) continue;
      const score = d - dot * 2 + (a.team === 'civ' ? 3 : 0);
      if (score < bd) { bd = score; best = a; }
    }
    return best;
  }
  update(dt, realDt) {
    const G = this.G, I = G.input; const S = G.stand;
    // l'Heure Dorée : le joueur bouge à vitesse normale, le monde ralentit
    const pdt = realDt;
    this.atkCD -= pdt; this.comboT -= pdt; this.jumpBuffer -= pdt; this.coyote -= pdt;
    if (this.slowT > 0) this.slowT -= pdt;
    // historique pour le Rembobinage
    this.histT += pdt; if (this.histT > 0.1) { this.histT = 0; this.history.push({ x: this.pos.x, y: this.pos.y, z: this.pos.z, hp: this.hp, yaw: this.yaw }); if (this.history.length > 45) this.history.shift(); }
    if (!this.alive) { this.physics(pdt, 0, 0); return; }
    // régénération hors combat
    if (G.time - this.lastHitT > 6 && this.hp < this.maxHp) this.hp = Math.min(this.maxHp, this.hp + pdt * 6);
    if (this.vehicle) { this.anim.speed = 0; return; }
    const can = this.controlsEnabled && G.state === 'play';
    let mx = 0, mz = 0;
    if (can) { mx = I.axis('KeyA', 'KeyD'); mz = I.axis('KeyS', 'KeyW'); if (I.key('ArrowLeft')) mx -= 1; if (I.key('ArrowRight')) mx += 1; if (I.key('ArrowUp')) mz += 1; if (I.key('ArrowDown')) mz -= 1; if (I.joy && I.joy.active) { mx = I.joy.x; mz = I.joy.y; } }
    const f = G.rig.forward, r = G.rig.right;
    let wx = f.x * mz + r.x * mx, wz = f.z * mz + r.z * mx; const wl = Math.hypot(wx, wz);
    if (wl > 1) { wx /= wl; wz /= wl; }
    if (can && I.hit('KeyC')) this.crouch = !this.crouch;
    this.sprinting = can && (I.key('ShiftLeft') || !!(I.joy && I.joy.sprint && I.joy.active)) && wl > 0.1 && this.stamina > 1 && !this.crouch;
    if (this.sprinting) this.stamina = Math.max(0, this.stamina - pdt * 9); else this.stamina = Math.min(100, this.stamina + pdt * 14);
    let speed = this.crouch ? 2.0 : this.sprinting ? 8.2 : 4.6;
    if (S.active) speed *= 1.08;
    if (this.slowT > 0) speed *= 0.45;
    if (this.swimming) speed *= 0.45;
    const attacking = this.model.busy && ['punchR', 'punchL', 'kick', 'heavy', 'uppercut'].includes(this.model.action?.name);
    if (attacking || S.mode === 'barrage' || S.mode === 'heavy') speed *= 0.3;
    if (this.poseT > 0) speed = 0;
    // orientation
    if (wl > 0.1 && !attacking) this.yaw = dampAngle(this.yaw, Math.atan2(wx, wz), 12, pdt);
    if (S.mode === 'barrage') { const t = this.target(6, 0.0); this.yaw = dampAngle(this.yaw, t ? Math.atan2(t.pos.x - this.pos.x, t.pos.z - this.pos.z) : Math.atan2(f.x, f.z), 10, pdt); }
    // saut
    if (this.grounded) this.coyote = 0.12;
    if (can && I.hit('Space')) this.jumpBuffer = 0.15;
    if (this.jumpBuffer > 0 && this.coyote > 0 && this.down <= 0) {
      this.jumpBuffer = 0; this.coyote = 0;
      if (S.active && S.unlocked.jump && S.energy >= 12) { this.vel.y = 16.5; S.energy -= 12; G.fx.ring(this.pos, 4, 0.35); G.fx.dust(this.pos, 10); G.audio.play('superjump', { vol: 0.7 }); G.fx.pop('BAM!', this.pos.clone().setY(this.pos.y + 0.5), 'pop small'); }
      else { this.vel.y = 7.2; G.audio.play('jump', { vol: 0.25 }); }
      this.grounded = false;
    }
    // combat
    if (can && !this.swimming) this.combat(pdt);
    // pose
    if (can && I.hit('KeyV') && this.grounded) this.strikePose();
    if (this.poseT > 0) { this.poseT -= pdt; if (this.poseT <= 0) this.model.setPose(null); }
    this.anim.crouch = this.crouch;
    this.physics(pdt, wx * speed, wz * speed, this.grounded ? 14 : 3);
    // pas
    if (this.grounded && Math.hypot(this.vel.x, this.vel.z) > 1) { this.stepT = (this.stepT || 0) + pdt * Math.hypot(this.vel.x, this.vel.z) * 0.55; if (this.stepT > 1) { this.stepT = 0; G.audio.play('step', { vol: this.sprinting ? 0.22 : 0.12 }); } }
    // interactions
    this.updateInteract(can);
  }
  combat(dt) {
    const G = this.G, I = G.input, S = G.stand;
    if (I.hit('KeyR')) S.toggle();
    if (S.active) {
      S.wantBarrage = I.held(0) && S.unlocked.barrage;
      if (I.click(2) && S.mode !== 'heavy') S.heavy();
    } else if (this.atkCD <= 0 && this.down <= 0) {
      if (I.click(0)) {
        const t = this.target(3.5); if (t) this.faceTo(t.pos);
        const seq = ['punchR', 'punchL', 'kick'];
        if (this.comboT <= 0) this.combo = 0;
        const name = seq[this.combo % 3]; this.combo++; this.comboT = 0.7;
        this.model.play(name, name === 'kick' ? 0.42 : 0.3); this.atkCD = name === 'kick' ? 0.42 : 0.26;
        setTimeout(() => { if (!this.alive) return; const n = strike(G, this, { range: name === 'kick' ? 1.9 : 1.6, arc: 0.3, dmg: name === 'kick' ? 15 : 9, knock: name === 'kick' ? 6 : 2.5, up: name === 'kick' ? 2 : 0, stun: 0.35, kind: 'melee', heavy: name === 'kick' }); if (n) { G.audio.play('punch', { vol: 0.5 }); G.hitstop(0.04); G.rig.shake(0.05); } else G.audio.play('whoosh', { vol: 0.2 }); }, 110);
      }
      if (I.click(2)) {
        const t = this.target(3.5); if (t) this.faceTo(t.pos);
        this.model.play('uppercut', 0.5); this.atkCD = 0.6;
        setTimeout(() => { if (!this.alive) return; const n = strike(G, this, { range: 1.7, arc: 0.3, dmg: 18, knock: 5, up: 7, stun: 0.6, kind: 'melee', heavy: true, down: true }); if (n) { G.audio.play('heavy', { vol: 0.6 }); G.hitstop(0.08); G.rig.shake(0.12); G.fx.pop('DOGA!', this.chestPos.add(this.fwd), 'pop'); } }, 220);
      }
    }
    if (I.hit('KeyG')) S.goldenHour();
    if (I.hit('KeyB')) S.rewind();
  }
  strikePose() {
    const G = this.G;
    const name = POSE_NAMES[this.poseIdx++ % POSE_NAMES.length];
    this.model.setPose(name); this.poseT = 2.2;
    G.fx.menace(this.pos.clone().setY(this.pos.y + 2.2), 4);
    G.audio.play('menace', { vol: 0.6 });
    G.events.emit('pose', { pos: this.pos.clone() });
    G.stand.energy = Math.min(100, G.stand.energy + 15);
    const ang = this.yaw + frand(-0.8, 0.8);
    const cp = new THREE.Vector3(this.pos.x + Math.sin(ang) * 3.2, this.pos.y + 0.6, this.pos.z + Math.cos(ang) * 3.2);
    G.rig.setCine(cp, this.pos.clone().setY(this.pos.y + 1.3), 40, 5);
    G.renderer.u.uMenace.value = 0.75;
    setTimeout(() => { if (G.rig.mode === 'cine' && G.state === 'play') G.rig.clearCine(); }, 1900);
  }
  updateInteract(can) {
    const G = this.G; let best = null, bd = 2.6;
    for (const it of G.interactables) {
      if (it.enabled === false) continue;
      const d = Math.hypot(it.pos.x - this.pos.x, it.pos.z - this.pos.z) - (it.radius || 0);
      if (d < bd && Math.abs((it.pos.y ?? this.pos.y) - this.pos.y) < 3) { bd = d; best = it; }
    }
    if (!best) {
      for (const a of G.actors) {
        if (a === this || !a.alive || a.vehicle || !a.talkable) continue;
        const d = this.dist(a); if (d < 2.2 && d < bd) { bd = d; best = { label: a.talkLabel || ('Parler à ' + (a.displayName || 'ce passant')), actor: a }; }
      }
    }
    this.interactHint = best;
    if (can && best && G.input.hit('KeyE')) {
      if (best.actor) G.npcs.interact(best.actor); else best.onUse && best.onUse();
    }
  }
  respawn(p) {
    this.revive(this.maxHp); this.pos.copy(p || this.respawnPoint); this.vel.set(0, 0, 0); this.stamina = 100;
    if (this.vehicle) this.G.vehicles.exit(this, true);
  }
}

// ---------------------------------------------------------------------
export class Stand {
  constructor(G, owner) {
    this.G = G; this.owner = owner;
    const sm = new THREE.MeshStandardMaterial({ color: 0xffcc55, emissive: 0xff9a1a, emissiveIntensity: 0.55, metalness: 0.85, roughness: 0.22, transparent: true, opacity: 0.92 });
    this.mat = sm;
    this.model = new Humanoid({ stand: true, standMat: sm, standEyes: new THREE.MeshBasicMaterial({ color: 0x8ff7ff }), hairStyle: 'spiky', hair: '#ffcc55', height: 1.12, build: 1.25, outline: true, outlineColor: 0x3a1a00, outlineThick: 0.02 });
    const root = this.root = this.model.root;
    // halo-cadran solaire derrière la tête (identité de GOLDEN HOUR)
    const halo = this.halo = new THREE.Group();
    const ringM = new THREE.MeshStandardMaterial({ color: 0xffe9a8, emissive: 0xffc04a, emissiveIntensity: 1.8, metalness: 1, roughness: 0.2, transparent: true, opacity: 0.85 });
    halo.add(new THREE.Mesh(new THREE.TorusGeometry(0.42, 0.025, 8, 48), ringM));
    for (let k = 0; k < 12; k++) { const t = new THREE.Mesh(new THREE.BoxGeometry(0.02, k % 3 ? 0.06 : 0.12, 0.02), ringM); const a = k / 12 * Math.PI * 2; t.position.set(Math.cos(a) * 0.36, Math.sin(a) * 0.36, 0); t.rotation.z = a + Math.PI / 2; halo.add(t); }
    this.hand1 = new THREE.Mesh(new THREE.BoxGeometry(0.02, 0.3, 0.02), ringM); this.hand1.geometry.translate(0, 0.15, 0); halo.add(this.hand1);
    this.hand2 = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.2, 0.02), ringM); this.hand2.geometry.translate(0, 0.1, 0); halo.add(this.hand2);
    halo.position.set(0, 0.12, -0.2); this.model.head.add(halo);
    for (const sh of [this.model.lSh, this.model.rSh]) { const pad = new THREE.Mesh(new THREE.SphereGeometry(0.1, 12, 8, 0, Math.PI * 2, 0, Math.PI / 2), sm); pad.position.y = 0.03; sh.add(pad); }
    const crest = new THREE.Mesh(new THREE.ConeGeometry(0.05, 0.22, 4), ringM); crest.position.set(0, 0.28, 0.05); crest.rotation.x = 0.3; this.model.head.add(crest);
    G.scene.add(root); root.visible = false;
    this.active = false; this.alpha = 0; this.energy = 100; this.mode = 'idle'; this.modeT = 0; this.wantBarrage = false;
    this.hitT = 0; this.shoutT = 0; this.barrageTime = 0; this.blocking = false;
    this.pos = new THREE.Vector3(); this.yaw = 0; this.bob = 0;
    this.unlocked = { barrage: true, heavy: true, jump: true, gold: false, rewind: false };
    this.goldT = 0; this.goldCD = 0; this.rewindCD = 0; this.dmgMul = 1;
  }
  toggle(force) {
    const G = this.G; const on = force ?? !this.active;
    if (on === this.active) return;
    if (on && !G.flags.standAwakened) return;
    this.active = on;
    if (on) { this.pos.copy(this.owner.pos); G.audio.play('standOn', { vol: 0.7 }); G.fx.ring(this.owner.pos.clone().setY(this.owner.pos.y + 0.1), 3, 0.4, [1, 0.85, 0.4]); G.fx.aura(this.owner.pos, [1, 0.85, 0.3], 20, 0.8); G.fx.pop('GOLDEN HOUR!', this.owner.pos.clone().setY(this.owner.pos.y + 2.3), 'pop stand', 1.2, 0.8); }
    else { G.audio.play('standOff', { vol: 0.4 }); this.mode = 'idle'; G.fx.barrage(null, null, false); }
  }
  heavy() {
    const G = this.G; if (this.energy < 18) { G.hud.toast('Énergie de l\'Écho insuffisante'); return; }
    this.energy -= 18; this.mode = 'heavy'; this.modeT = 0; this.model.play('heavy', 0.55);
    const t = this.owner.target(6, 0.1); if (t) this.owner.faceTo(t.pos);
    G.audio.play('charge', { vol: 0.5 });
    setTimeout(() => {
      if (!this.active) return;
      const o = this.owner; const dir = o.fwd;
      const origin = this.pos.clone(); origin.y = o.pos.y;
      const n = strike(G, o, { origin, dir, range: 2.8, arc: 0.25, dmg: 34 * this.dmgMul, knock: 15, up: 5, stun: 1, kind: 'stand', heavy: true, down: true, downTime: 2 });
      G.fx.ring(this.chest(), 7, 0.35, [1, 0.85, 0.4], true, o.yaw);
      G.audio.play('heavy', { vol: 0.9 }); G.rig.shake(n ? 0.35 : 0.15); if (n) { G.hitstop(0.12); G.fx.pop(fpick(['DOGOOON!', 'BAKOOM!', 'ZUGAN!']), this.chest().addScaledVector(dir, 1.5), 'pop big'); G.renderer.u.uFlash.value = 0.25; }
    }, 260);
  }
  chest() { return new THREE.Vector3(this.pos.x, this.pos.y + 1.3, this.pos.z); }
  goldenHour() {
    const G = this.G;
    if (!this.active) { this.toggle(true); if (!this.active) return; }
    if (!this.unlocked.gold) { G.hud.toast("Pouvoir encore endormi…"); return; }
    if (this.goldCD > 0 || this.energy < 40) { G.hud.toast('L\'Heure Dorée se recharge'); return; }
    this.energy -= 40; this.goldT = 5; this.goldCD = 14;
    G.audio.play('goldenHour', { vol: 0.9 }); G.fx.pop("L'HEURE DORÉE !", this.chest().setY(this.pos.y + 2.5), 'pop stand', 1.6, 1.1);
    G.events.emit('goldenHour', {});
  }
  rewind() {
    const G = this.G; const o = this.owner;
    if (!this.unlocked.rewind) { G.hud.toast('Pouvoir encore endormi…'); return; }
    if (this.rewindCD > 0 || this.energy < 45 || o.history.length < 10 || o.vehicle) { G.hud.toast('Rembobinage indisponible'); return; }
    const s = o.history[0]; this.energy -= 45; this.rewindCD = 20;
    o.pos.set(s.x, s.y, s.z); o.hp = Math.max(o.hp, s.hp); o.yaw = s.yaw; o.vel.set(0, 0, 0); o.down = 0; o.history.length = 0;
    G.renderer.u.uFlash.value = 0.8; G.audio.play('rewind', { vol: 0.9 }); G.fx.pop('REMBOBINAGE !', o.chestPos.setY(o.pos.y + 2.3), 'pop stand', 1.4);
    G.events.emit('rewind', {});
  }
  onDeflect() { this.energy = Math.min(100, this.energy + 2); }
  update(dt, realDt) {
    const G = this.G, o = this.owner;
    this.goldCD -= realDt; this.rewindCD -= realDt;
    if (this.goldT > 0) { this.goldT -= realDt; }
    const target = this.active && o.alive && !o.vehicle ? 1 : 0;
    this.alpha = damp(this.alpha, target, 8, realDt);
    this.root.visible = this.alpha > 0.02;
    this.mat.opacity = 0.92 * this.alpha;
    if (!this.active) this.energy = Math.min(100, this.energy + realDt * 9);
    else if (this.mode !== 'barrage') this.energy = Math.min(100, this.energy + realDt * 4);
    if (!this.root.visible) { this.blocking = false; return; }
    if (o.vehicle && this.active) this.toggle(false);
    // barrage
    if (this.wantBarrage && this.energy > 2 && this.mode !== 'heavy') {
      if (this.mode !== 'barrage') { this.mode = 'barrage'; this.barrageTime = 0; this.model.play('barrage', 10, { loop: true }); }
      this.barrageTime += realDt; this.energy -= realDt * 15;
      this.hitT -= realDt; this.shoutT -= realDt;
      if (this.hitT <= 0) {
        this.hitT = 0.07;
        const origin = this.pos.clone(); origin.y = o.pos.y;
        const n = strike(G, o, { origin, dir: o.fwd, range: 2.2, arc: 0.25, dmg: 3.4 * this.dmgMul, knock: 0.9, stun: 0.35, kind: 'stand' });
        if (n) { G.audio.play('punchFast', { vol: 0.35 }); G.rig.shake(0.04); }
      }
      if (this.shoutT <= 0) { this.shoutT = 0.2; G.fx.pop('VAI!', this.chest().addScaledVector(o.fwd, 0.9).add(new THREE.Vector3(frand(-0.6, 0.6), frand(-0.2, 0.7), 0)), 'pop vai', 0.6, frand(0.7, 1.2)); G.audio.play('shout', { vol: 0.25 }); }
      G.fx.barrage(this.chest().addScaledVector(o.fwd, 0.4), o.fwd, true);
      G.renderer.u.uSpeed.value = Math.max(G.renderer.u.uSpeed.value, 0.25);
    } else if (this.mode === 'barrage') {
      // coup final
      this.mode = 'idle'; this.model.action = null; G.fx.barrage(null, null, false);
      if (this.barrageTime > 0.6) {
        this.model.play('heavy', 0.4);
        const origin = this.pos.clone(); origin.y = o.pos.y;
        const n = strike(G, o, { origin, dir: o.fwd, range: 2.6, arc: 0.25, dmg: 16 * this.dmgMul, knock: 13, up: 4, stun: 0.8, kind: 'stand', heavy: true, down: true });
        G.fx.pop('VAIIIII!!', this.chest().addScaledVector(o.fwd, 1.2), 'pop big', 1.1);
        G.audio.play('heavy', { vol: 0.8 }); if (n) { G.hitstop(0.1); G.rig.shake(0.3); }
      }
    }
    if (this.mode === 'heavy') { this.modeT += realDt; if (this.modeT > 0.6) this.mode = 'idle'; }
    this.blocking = this.mode === 'barrage';
    // placement
    this.bob += realDt * 2;
    const f = o.fwd, r = new THREE.Vector3(f.z, 0, -f.x);
    let want;
    if (this.mode === 'barrage' || this.mode === 'heavy') want = o.pos.clone().addScaledVector(f, 1.05).setY(o.pos.y + 0.15);
    else want = o.pos.clone().addScaledVector(r, -0.75).addScaledVector(f, -0.55).setY(o.pos.y + 0.35 + Math.sin(this.bob) * 0.08);
    this.pos.lerp(want, 1 - Math.exp(-(this.mode === 'idle' ? 9 : 22) * realDt));
    this.yaw = dampAngle(this.yaw, o.yaw, 10, realDt);
    this.root.position.copy(this.pos); this.root.rotation.y = this.yaw;
    if (this.mode === 'idle') this.model.setPose('float'); else this.model.setPose(null);
    this.model.update(realDt, { speed: 0, grounded: true });
    // cadran
    const h = G.env.hours; this.hand1.rotation.z = -(h % 1) * Math.PI * 2; this.hand2.rotation.z = -(h / 12) * Math.PI * 2;
    this.halo.rotation.z += realDt * (this.mode === 'barrage' ? 8 : 0.3);
    if (Math.random() < 0.5) G.fx.aura(this.pos, [1, 0.82, 0.35], 1, 0.4);
  }
}
