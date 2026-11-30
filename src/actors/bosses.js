// Utilisateurs d'Échos ennemis (boss) : chacun a son Écho visible, ses schémas d'attaque et ses phases.
import * as THREE from 'three';
import { NPC } from './npcs.js';
import { Humanoid } from './humanoid.js';
import { strike } from './combat.js';
import { frand, fpick, clamp, dampAngle, damp } from '../core/util.js';

// zone d'attaque télégraphiée au sol
export function telegraph(G, pos, radius, delay, onHit, color = 0xff2a2a) {
  const m = new THREE.Mesh(new THREE.RingGeometry(radius * 0.05, radius, 40).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.25, depthWrite: false, side: THREE.DoubleSide }));
  m.position.set(pos.x, (pos.y || G.col.groundAt(pos.x, pos.z, 999)) + 0.06, pos.z); G.scene.add(m);
  const edge = new THREE.Mesh(new THREE.RingGeometry(radius * 0.94, radius, 40).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.8, depthWrite: false })); edge.position.copy(m.position); G.scene.add(edge);
  let t = 0;
  const tick = (dt) => {
    t += dt; m.material.opacity = 0.15 + (t / delay) * 0.45; m.scale.setScalar(Math.min(1, t / delay));
    if (t >= delay) {
      G.scene.remove(m); G.scene.remove(edge); m.geometry.dispose(); edge.geometry.dispose(); m.material.dispose(); edge.material.dispose();
      const P = G.player; if (P.alive && Math.hypot(P.pos.x - pos.x, P.pos.z - pos.z) < radius && P.pos.y < m.position.y + 2.5) onHit(P);
      for (const a of G.actors) if (a.team === 'ally' && a.alive && Math.hypot(a.pos.x - pos.x, a.pos.z - pos.z) < radius) onHit(a);
      return true;
    }
  };
  G.tickers.push(tick);
}

export class Boss extends NPC {
  constructor(G, o) {
    super(G, { ...o, brain: 'custom', team: 'enemy', story: true, persistent: true });
    this.standName = o.standName; this.active = false; this.defeated = false; this.phase = 1;
    this.patT = 2; this.dmgTakenMul = o.dmgTakenMul || 1; this.blockChance = o.blockChance ?? 0.12;
    this.model.addOutline(0x0a0608, 0.016);
    if (o.standColor) {
      const sm = new THREE.MeshStandardMaterial({ color: o.standColor, emissive: o.standEmissive || o.standColor, emissiveIntensity: 0.6, metalness: 0.7, roughness: 0.3, transparent: true, opacity: 0.85 });
      this.standMat = sm;
      this.stand = new Humanoid({ stand: true, standMat: sm, standEyes: new THREE.MeshBasicMaterial({ color: o.standEyes || 0xff2a2a }), hairStyle: o.standHair || 'bald', height: o.standHeight || 1.15, build: o.standBuild || 1.2, outline: true, outlineColor: 0x100010, outlineThick: 0.02 });
      if (o.standExtra) o.standExtra(this.stand, sm);
      G.scene.add(this.stand.root); this.stand.setPose('float'); this.standPos = this.pos.clone(); this.standVis = 0;
    }
    this.customThink = (dt) => this.bossThink(dt);
    this.talkable = false; this.protected = true;
    this.speedMul = 1;
  }
  activate() { this.active = true; this.patT = 1.2; this.revive(this.maxHp); }
  takeHit(h) {
    if (!this.active || this.defeated) return false;
    // garde
    if (h.kind !== 'explosion' && Math.random() < this.blockChance && this.down <= 0 && this.guardT <= 0) { this.guardT = 0.7; this.G.fx.spark(this.chestPos, 6, [0.7, 0.8, 1], 3); this.G.audio.play('clang', { pos: this.pos, vol: 0.3 }); this.G.fx.pop('GARDE', this.chestPos.setY(this.pos.y + 2.2), 'pop small', 0.5); return false; }
    if (this.guardT > 0) { h = { ...h, dmg: h.dmg * 0.25, knock: h.knock ? h.knock.clone().multiplyScalar(0.2) : null, down: false }; }
    // les boss ne tombent pas à chaque coup
    if (h.down && Math.random() < 0.6) h = { ...h, down: false };
    const r = super.takeHit(h);
    if (this.hp <= 1 && !this.defeated) this.onDefeat();
    else if (this.phase === 1 && this.hp < this.maxHp * 0.5) { this.phase = 2; this.onPhase2(); }
    return r;
  }
  onPhase2() { this.G.fx.menace(this.pos.clone().setY(this.pos.y + 2.4), 4); this.G.audio.play('menace', { vol: 0.7 }); this.G.renderer.u.uMenace.value = 0.6; this.blockChance += 0.05; }
  onDefeat() {
    this.defeated = true; this.active = false; this.hp = 1; this.down = 0; this.downRot = 0; this.model.setPose('kneel'); this.vel.set(0, 0, 0);
    this.G.projectiles.clear();
  }
  bossThink(dt) {
    const G = this.G; const P = G.player;
    if (this.defeated) { this.model.setPose('kneel'); this.physics(dt, 0, 0); return; }
    if (!this.active) { this.physics(dt, 0, 0); this.faceTo(P.pos, dt, 3); return; }
    this.patT -= dt; this.atkCD -= dt; this.guardT -= dt;
    if (this.guardT > 0) { this.model.setPose('guard'); this.faceTo(P.pos, dt, 10); this.physics(dt, 0, 0); return; }
    this.model.setPose(null);
    if (this.patT <= 0 && this.down <= 0) { this.patT = this.pattern(this.phase) || 3; }
    this.move2(dt);
  }
  // déplacement par défaut : approche et coups
  move2(dt) {
    const G = this.G, P = G.player; const d = this.dist(P);
    if (this.hover) { this.physics(dt, 0, 0); return; }
    if (d > (this.prefDist || 2)) this.move(dt, P.pos.x, P.pos.z, this.runSpeed * this.speedMul, 0.5);
    else {
      this.physics(dt, 0, 0); this.faceTo(P.pos, dt, 10);
      if (this.atkCD <= 0 && this.melee !== false) {
        this.atkCD = frand(0.7, 1.2); this.model.play(fpick(['punchR', 'punchL', 'kick']), 0.32);
        setTimeout(() => { if (this.alive && !this.defeated && this.active) strike(G, this, { range: 2, arc: 0.3, dmg: this.dmg, knock: 4, stun: 0.3, kind: 'melee', vehicles: false }) && G.audio.play('punch', { pos: this.pos, vol: 0.5 }); }, 150);
      }
    }
  }
  pattern() { return 3; }
  // tir de projectiles depuis l'Écho
  fire(kind, n, spread, speed, dmg, o = {}) {
    const G = this.G; const from = (this.stand ? this.standPos.clone() : this.pos.clone()).setY(this.pos.y + 1.5 + (o.dy || 0));
    const to = G.player.chestPos.sub(from).normalize();
    for (let i = 0; i < n; i++) {
      const a = (n === 1 ? 0 : (i / (n - 1) - 0.5) * spread);
      const dir = to.clone().applyAxisAngle(new THREE.Vector3(0, 1, 0), a);
      G.projectiles.spawn({ kind, mat: o.mat, pos: from.clone(), vel: dir.multiplyScalar(speed), dmg, owner: this, life: o.life || 3.5, radius: o.radius || 0.35, homing: o.homing || 0, target: G.player, slow: o.slow, delay: o.delay ? o.delay * i : 0, scale: o.scale, knock: o.knock, gravity: o.gravity });
    }
    G.audio.play('whoosh', { pos: this.pos, vol: 0.5 });
  }
  sync(dt) {
    super.sync(dt);
    if (this.stand) {
      const vis = this.active ? 1 : 0; this.standVis = damp(this.standVis, vis, 5, dt);
      this.stand.root.visible = this.standVis > 0.05; this.standMat.opacity = 0.85 * this.standVis;
      const f = this.fwd; const r = new THREE.Vector3(f.z, 0, -f.x);
      const want = this.standAttack ? this.pos.clone().addScaledVector(f, 1.1) : this.pos.clone().addScaledVector(r, 0.7).addScaledVector(f, -0.6);
      want.y = this.pos.y + 0.4 + Math.sin(this.G.time * 2) * 0.1;
      this.standPos.lerp(want, 1 - Math.exp(-10 * dt));
      this.stand.root.position.copy(this.standPos); this.stand.root.rotation.y = this.yaw;
      this.stand.update(dt, { speed: 0 });
      if (Math.random() < 0.3 && this.stand.root.visible) this.G.fx.aura(this.standPos, this.auraCol || [0.8, 0.3, 1], 1, 0.4);
    }
  }
  dispose() { if (this.stand) this.G.scene.remove(this.stand.root); super.dispose(); }
}

// 1) SAL MORETTI — 「RUST NEVER SLEEPS」 : rouille ralentissante, pics de rouille au sol
export class Moretti extends Boss {
  constructor(G, o) { super(G, { ...o, standName: 'RUST NEVER SLEEPS', standColor: 0x9a4a1c, standEmissive: 0x5a2000, standEyes: 0xffa040, hp: 520, dmg: 12, standBuild: 1.45, standExtra: (s, m) => { for (let k = 0; k < 6; k++) { const sp = new THREE.Mesh(new THREE.ConeGeometry(0.05, 0.25, 4), m); sp.position.set(frand(-0.15, 0.15), 0.2, -0.12); sp.rotation.x = -1; s.chest.add(sp); } } }); this.auraCol = [0.9, 0.45, 0.15]; this.runSpeed = 4.6; }
  pattern(ph) {
    const G = this.G; const r = Math.random();
    if (r < 0.4) { this.model.play('throw', 0.5); this.fire('rust', ph === 2 ? 5 : 3, 0.6, 14, 9, { slow: 2.5, scale: 0.9 }); G.fx.pop('SABIII!', this.pos.clone().setY(this.pos.y + 2.2), 'pop small'); return ph === 2 ? 2.2 : 3; }
    if (r < 0.75) { const n = ph === 2 ? 4 : 2; for (let k = 0; k < n; k++) { const p = G.player.pos.clone().add(new THREE.Vector3(frand(-3, 3) * (k ? 1 : 0), 0, frand(-3, 3) * (k ? 1 : 0))); telegraph(G, p, 2.6, 1.1 + k * 0.2, (a) => { a.takeHit({ dmg: 18, from: this, knock: new THREE.Vector3(0, 8, 0), kind: 'rust', down: true }); if (a === G.player) a.slowT = 2; }, 0xd9631a); setTimeout(() => G.fx.dust(p, 14, [0.6, 0.3, 0.12]), (1.1 + k * 0.2) * 1000); } this.model.play('stomp', 0.5); return 3.2; }
    this.speedMul = 2.2; setTimeout(() => (this.speedMul = 1), 1500); G.fx.pop('CHARGE!', this.pos.clone().setY(this.pos.y + 2), 'pop small'); return 2.5;
  }
}

// 2) VERA & MIRA VESPER — 「TWIN MIRRORS」 : clones-miroirs, éclats
export class Vesper extends Boss {
  constructor(G, o) { super(G, { ...o, standName: 'TWIN MIRRORS', standColor: 0xd8e8ff, standEmissive: 0x8090c0, standEyes: 0xff60c0, hp: o.hp || 320, dmg: 9, standHair: 'long', standBuild: 0.95 }); this.auraCol = [0.8, 0.85, 1]; this.runSpeed = 6; this.clones = []; this.blockChance = 0.08; }
  pattern(ph) {
    const G = this.G; const r = Math.random();
    if (r < 0.35 && this.clones.filter((c) => c.alive).length < 3) {
      // invoque des reflets
      for (let k = 0; k < (ph === 2 ? 3 : 2); k++) {
        const c = G.npcs.spawn({ look: { ...this.o.look }, x: this.pos.x + frand(-4, 4), z: this.pos.z + frand(-4, 4), y: this.pos.y, brain: 'hostile', team: 'enemy', hp: 1, dmg: 6, story: true, persistent: true });
        c.summonOf = this; c.isMirror = true; c.model.root.traverse((m) => { if (m.isMesh && m.material && !m.userData.outline) { m.material = m.material.clone(); m.material.transparent = true; m.material.opacity = 0.75; m.material.metalness = 0.9; m.material.roughness = 0.05; } });
        c.onDeathFx = true; this.clones.push(c); G.story.spawned.push(c);
      }
      G.audio.play('glass', { pos: this.pos, vol: 0.5 }); G.fx.pop('KIRA!', this.pos.clone().setY(this.pos.y + 2.2), 'pop small'); return 4;
    }
    if (r < 0.8) { this.model.play('throw', 0.4); this.fire('mirror', ph === 2 ? 7 : 5, 1.0, 18, 7, { delay: 0.06 }); return 2.6; }
    // téléportation par reflet
    const P = G.player; const a = frand(0, 6.28); G.fx.spark(this.chestPos, 20, [0.8, 0.9, 1], 5); this.pos.set(P.pos.x + Math.cos(a) * 3, P.pos.y, P.pos.z + Math.sin(a) * 3); G.fx.spark(this.chestPos, 20, [0.8, 0.9, 1], 5); G.audio.play('glass', { vol: 0.4 }); return 1.8;
  }
}

// 3) COMMISSAIRE GARNIER — 「PAPER PLANES」 : avions de papier à tête chercheuse, tourbillon
export class Garnier extends Boss {
  constructor(G, o) { super(G, { ...o, standName: 'PAPER PLANES', standColor: 0xf4f1ea, standEmissive: 0x707060, standEyes: 0x2060ff, hp: 560, dmg: 10, standHair: 'slick' }); this.auraCol = [1, 1, 0.95]; this.prefDist = 9; this.runSpeed = 5; }
  pattern(ph) {
    const G = this.G; const r = Math.random();
    if (r < 0.5) { this.model.play('throw', 0.4); this.fire('paper', ph === 2 ? 8 : 5, 1.6, 11, 6, { homing: 1.8, delay: 0.12, life: 5 }); G.fx.pop('SHU-SHU!', this.pos.clone().setY(this.pos.y + 2.2), 'pop small'); return 3.2; }
    if (r < 0.75) { // tourbillon de papier : zone autour de lui
      telegraph(this.G, this.pos.clone(), 5, 0.9, (a) => a.takeHit({ dmg: 16, from: this, knock: a.pos.clone().sub(this.pos).setY(0).normalize().multiplyScalar(12).setY(4), down: true, kind: 'paper' }), 0xf0f0ff);
      for (let k = 0; k < 30; k++) setTimeout(() => this.G.fx.aura(this.pos, [1, 1, 1], 2, 4), k * 30); return 2.5;
    }
    // recul sur les toits
    const P = G.player; const away = this.pos.clone().sub(P.pos).setY(0).normalize(); this.knock.add(away.multiplyScalar(10).setY(6)); G.fx.pop('FUWA!', this.pos.clone().setY(this.pos.y + 2), 'pop small'); return 1.6;
  }
}

// 4) LE CORVO — 「BLACK FEATHER MASS」 : vol stationnaire, éventails de plumes, piqué
export class Corvo extends Boss {
  constructor(G, o) { super(G, { ...o, standName: 'BLACK FEATHER MASS', standColor: 0x1a1022, standEmissive: 0x4a1a7a, standEyes: 0xb07aff, hp: 620, dmg: 11, standExtra: (s, m) => { for (const sx of [-1, 1]) { const w = new THREE.Mesh(new THREE.ConeGeometry(0.25, 1.4, 4), m); w.rotation.z = sx * 1.9; w.position.set(sx * 0.5, 0.2, -0.15); s.chest.add(w); } } }); this.auraCol = [0.5, 0.2, 0.9]; this.runSpeed = 6.5; this.flyT = 0; }
  pattern(ph) {
    const G = this.G; const r = Math.random();
    if (r < 0.45) { // envol + éventail
      this.hover = true; this.vel.y = 9; this.grounded = false;
      setTimeout(() => { if (!this.active) return; this.vel.y = 0; this.model.play('throw', 0.4); this.fire('feather', ph === 2 ? 9 : 6, 1.3, 20, 7, { mat: 'feather' }); }, 600);
      setTimeout(() => { this.hover = false; }, 1800); return 3;
    }
    if (r < 0.75) { // piqué
      const P = G.player; telegraph(G, P.pos.clone(), 2.5, 1.0, (a) => a.takeHit({ dmg: 22, from: this, knock: new THREE.Vector3(0, 7, 0), down: true }), 0xa060ff);
      const target = P.pos.clone(); setTimeout(() => { if (!this.active) return; this.pos.set(target.x, target.y + 0.2, target.z); G.fx.dust(target, 16, [0.2, 0.1, 0.3]); G.audio.play('heavy', { pos: target, vol: 0.6 }); G.rig.shake(0.3); }, 950); return 2.6;
    }
    this.fire('feather', 3, 0.3, 26, 8, { mat: 'feather', delay: 0.15 }); return 1.6;
  }
  physics(dt, wx, wz, a) { if (this.hover) { this.vel.y = Math.max(this.vel.y - 6 * dt, 0); this.pos.y += this.vel.y * dt; this.faceTo(this.G.player.pos, dt, 6); return; } super.physics(dt, wx, wz, a); }
}

// 5) NICO FALCO — 「MIDNIGHT ENGINE」 (phase à pied) : charges fantômes, phares aveuglants
export class Falco extends Boss {
  constructor(G, o) { super(G, { ...o, standName: 'MIDNIGHT ENGINE', standColor: 0x2a0a3a, standEmissive: 0xff2a6a, standEyes: 0xffffff, hp: 560, dmg: 11, standHair: 'spiky' }); this.auraCol = [1, 0.2, 0.5]; this.runSpeed = 6.2; }
  pattern(ph) {
    const G = this.G; const r = Math.random(); const P = G.player;
    if (r < 0.5) { // charge en ligne droite
      const dir = P.pos.clone().sub(this.pos).setY(0).normalize(); G.fx.pop('VROOOM!', this.pos.clone().setY(this.pos.y + 2.2), 'pop small'); G.audio.play('charge', { vol: 0.6 });
      for (let k = 1; k <= 6; k++) { const p = this.pos.clone().addScaledVector(dir, k * 2.5); telegraph(G, p, 1.5, 0.7, (a) => a.takeHit({ dmg: 9, from: this, knock: dir.clone().multiplyScalar(12).setY(5), down: true, kind: 'car' }), 0xff2a6a); }
      setTimeout(() => { if (!this.active) return; this.knock.add(dir.clone().multiplyScalar(22)); for (let k = 0; k < 10; k++) G.fx.add.spawn({ x: this.pos.x, y: this.pos.y + 1, z: this.pos.z, life: 0.6, s0: 1, s1: 0.1, r: 1, gg: 0.2, b: 0.5 }); }, 700); return 2.4;
    }
    if (r < 0.8) { this.model.play('throw', 0.4); this.fire('orb', ph === 2 ? 5 : 3, 0.8, 16, 9, { mat: 'orb' }); return 2.4; }
    G.renderer.u.uFlash.value = 0.5; G.fx.pop('HIGH BEAM!', this.pos.clone().setY(this.pos.y + 2.2), 'pop small'); P.stun = 0.6; return 2;
  }
}

// 6) DORIAN VALCOURT — 「ETERNAL SUNSET」 : téléportation, cercles de couteaux, ARRÊT DU CRÉPUSCULE
export class Valcourt extends Boss {
  constructor(G, o) {
    super(G, { ...o, standName: 'ETERNAL SUNSET', standColor: 0xff7a1a, standEmissive: 0xff3a00, standEyes: 0xfff2a0, hp: o.hp || 1300, dmg: 14, standHeight: 1.3, standBuild: 1.35, standHair: 'spiky',
      standExtra: (s, m) => { const ring = new THREE.Mesh(new THREE.TorusGeometry(0.5, 0.04, 8, 48), new THREE.MeshStandardMaterial({ color: 0xff9a2a, emissive: 0xff5a00, emissiveIntensity: 2.5 })); ring.position.set(0, 0.15, -0.25); s.head.add(ring); const crown = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.16, 0.12, 8, 1, true), m); crown.position.y = 0.27; s.head.add(crown); } });
    this.auraCol = [1, 0.45, 0.1]; this.runSpeed = 6.4; this.stopT = 12; this.knives = []; this.extraPhase = !!o.extraPhase; this.blockChance = 0.18;
  }
  onPhase2() { super.onPhase2(); this.G.hud.subtitle('Dorian Valcourt', 'Le soleil ne se couche jamais sur moi, Jourdain !', 4); this.stopT = 3; }
  bossThink(dt) {
    super.bossThink(dt);
    if (!this.active || this.defeated) return;
    if (this.phase >= 2) { this.stopT -= dt; if (this.stopT <= 0 && !this.G.timeStop) { this.stopT = this.extraPhase ? 11 : 14; this.timeStop(); } }
    if (this.extraPhase && this.phase === 2 && this.hp < this.maxHp * 0.22 && !this.phase3) { this.phase3 = true; this.G.hud.subtitle('Dorian Valcourt', 'Les éclats que tu m\'as laissés... me rendent ÉTERNEL !', 4); this.root.scale.setScalar(1.25); this.dmg *= 1.3; this.G.renderer.u.uMenace.value = 1; }
  }
  timeStop() {
    const G = this.G; const P = G.player;
    G.audio.play('timestop', { vol: 1 }); G.hud.subtitle('Dorian Valcourt', fpick(['CRÉPUSCULE ÉTERNEL ! Le temps s\'arrête !', 'Fige-toi dans la lumière du soir !', 'Que le soleil se fige !']), 3);
    G.timeStop = 2.8; // le monde est figé ; le joueur aussi, sauf s'il active l'Heure Dorée
    // couteaux en cercle autour du joueur
    const n = this.phase3 ? 14 : 10;
    for (let k = 0; k < n; k++) {
      const a = k / n * Math.PI * 2; const pos = P.pos.clone().add(new THREE.Vector3(Math.cos(a) * 6, 1.3, Math.sin(a) * 6));
      const dir = P.chestPos.sub(pos).normalize();
      G.projectiles.spawn({ kind: 'knife', pos, vel: dir.multiplyScalar(18), dmg: 7, owner: this, life: 3, radius: 0.35, delay: 2.9 + k * 0.02 });
    }
  }
  pattern(ph) {
    const G = this.G; const P = G.player; const r = Math.random();
    if (G.timeStop) return 1;
    if (r < 0.3) { const a = frand(0, 6.28); G.fx.spark(this.chestPos, 16, [1, 0.5, 0.1], 5); this.pos.set(P.pos.x + Math.cos(a) * 2.2, P.pos.y, P.pos.z + Math.sin(a) * 2.2); this.faceTo(P.pos); G.audio.play('whoosh', { vol: 0.5 }); this.standAttack = true; this.model.play('heavy', 0.5); setTimeout(() => { this.standAttack = false; if (this.active) strike(G, this, { range: 2.4, arc: 0.2, dmg: 20, knock: 12, up: 4, down: true, kind: 'stand', vehicles: false }) && G.fx.pop('FINIS!', P.pos.clone().setY(P.pos.y + 2), 'pop small'); }, 380); return 2.2; }
    if (r < 0.6) { this.model.play('throw', 0.4); this.fire('knife', ph >= 2 ? 9 : 6, 1.2, 22, 7, { delay: 0.05 }); G.fx.pop('SHIN!', this.pos.clone().setY(this.pos.y + 2.2), 'pop small'); return 2.4; }
    if (r < 0.85) { for (let k = 0; k < (ph >= 2 ? 5 : 3); k++) telegraph(G, P.pos.clone().add(new THREE.Vector3(frand(-4, 4), 0, frand(-4, 4))), 2.8, 1.2 + k * 0.15, (a) => a.takeHit({ dmg: 16, from: this, knock: new THREE.Vector3(0, 9, 0), down: true, kind: 'orb' }), 0xff7a1a); this.model.setPose('defi'); setTimeout(() => this.model.setPose(null), 900); return 3; }
    this.fire('orb', 1, 0, 9, 22, { homing: 1.2, scale: 2.2, radius: 0.8, life: 6, mat: 'dark' }); return 2.6;
  }
}
