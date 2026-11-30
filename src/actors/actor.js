// Classe de base des personnages (joueur, PNJ, ennemis, alliés) : physique, collisions, dégâts,
// chute/projection ("ragdoll" simplifié), nage.
import * as THREE from 'three';
import { Humanoid } from './humanoid.js';
import { damp, clamp, dampAngle, frand } from '../core/util.js';
import { SEA_LEVEL } from '../world/layout.js';

let NEXT_ID = 1;
export class Actor {
  constructor(G, o = {}) {
    this.G = G; this.id = NEXT_ID++; this.o = o;
    this.name = o.name || ''; this.kind = o.kind || 'civ'; this.team = o.team || 'civ';
    this.model = new Humanoid(o.look || {});
    this.root = this.model.root; G.scene.add(this.root);
    this.pos = new THREE.Vector3(o.x || 0, o.y ?? 0.14, o.z || 0);
    this.vel = new THREE.Vector3(); this.knock = new THREE.Vector3();
    this.yaw = o.yaw || 0; this.radius = 0.33; this.height = 1.8 * (o.look?.height || 1);
    this.maxHp = this.hp = o.hp || 100; this.alive = true;
    this.grounded = true; this.stun = 0; this.invuln = 0; this.down = 0; this.downRot = 0; this.downSpin = 0;
    this.vehicle = null; this.anim = { speed: 0, grounded: true, vy: 0, crouch: false, talk: false, lookYaw: 0 };
    this.dmgTakenMul = o.dmgTakenMul || 1; this.swimming = false; this.hidden = false;
    this.lastHitBy = null; this.lastHitT = 0; this.deadT = 0; this.protected = !!o.protected;
    this.root.position.copy(this.pos);
    G.actors.push(this);
  }
  get eye() { return new THREE.Vector3(this.pos.x, this.pos.y + this.height * 0.9, this.pos.z); }
  get chestPos() { return new THREE.Vector3(this.pos.x, this.pos.y + this.height * 0.68, this.pos.z); }
  get fwd() { return new THREE.Vector3(Math.sin(this.yaw), 0, Math.cos(this.yaw)); }
  dist(o) { return Math.hypot(this.pos.x - o.pos.x, this.pos.z - o.pos.z); }
  faceTo(p, dt = 1, k = 12) { const a = Math.atan2(p.x - this.pos.x, p.z - this.pos.z); this.yaw = dt >= 1 ? a : dampAngle(this.yaw, a, k, dt); }

  // wish : vitesse horizontale souhaitée (x,z) ; accel : réactivité
  physics(dt, wx = 0, wz = 0, accel = 12) {
    const G = this.G;
    if (this.vehicle) return;
    if (this.down > 0) { wx = 0; wz = 0; accel = 3; }
    if (this.stun > 0) { this.stun -= dt; wx *= 0.1; wz *= 0.1; }
    if (this.invuln > 0) this.invuln -= dt;
    const k = 1 - Math.exp(-accel * dt * (this.grounded ? 1 : 0.25));
    this.vel.x += (wx - this.vel.x) * k; this.vel.z += (wz - this.vel.z) * k;
    // projection
    if (this.knock.lengthSq() > 0.01) {
      this.vel.x += this.knock.x; this.vel.z += this.knock.z; if (this.knock.y > 0) { this.vel.y = Math.max(this.vel.y, this.knock.y); this.grounded = false; }
      this.knock.set(0, 0, 0);
    }
    this.vel.y -= (this.swimming ? 4 : 22) * dt;
    const p = this.pos;
    p.x += this.vel.x * dt; p.y += this.vel.y * dt; p.z += this.vel.z * dt;
    // collisions statiques
    const hit = G.col.resolveCircle(p, this.radius, p.y, this.height);
    if (hit) { const vn = this.vel.x * hit.nx + this.vel.z * hit.nz; if (vn < 0) { this.vel.x -= vn * hit.nx; this.vel.z -= vn * hit.nz; if (vn < -9 && this.down > 0) this.onWallSlam(-vn); } }
    // véhicules
    for (const v of G.vehicles.list) {
      if (v.dead && !v.mesh.visible) continue;
      v.pushActor(this);
    }
    // sol
    const g = G.col.groundAt(p.x, p.z, p.y);
    if (p.y <= g + 0.02 && this.vel.y <= 0) {
      if (!this.grounded && this.vel.y < -16) this.onHardLanding(-this.vel.y);
      p.y = g; this.vel.y = 0; this.grounded = true;
    } else if (p.y > g + 0.25) this.grounded = false;
    else if (this.grounded) p.y = g;
    // eau
    this.swimming = p.y < SEA_LEVEL - 1.0;
    if (this.swimming) { if (p.y < SEA_LEVEL - 1.2) { p.y = damp(p.y, SEA_LEVEL - 1.15, 6, dt); this.vel.y = Math.max(this.vel.y, 0); } this.grounded = true; }
    // bornes du monde
    if (!this.G.interiorActive) { p.x = clamp(p.x, -990, 990); p.z = clamp(p.z, -1050, 900); }
  }
  onHardLanding(v) { if (this.kind !== 'player' || !this.G.stand?.active) this.takeHit({ dmg: (v - 16) * 4, kind: 'fall' }); }
  onWallSlam(v) { this.takeHit({ dmg: v * 1.2, kind: 'wall' }); this.G.fx.dust(this.pos, 6); }

  takeHit(h) {
    if (!this.alive || this.invuln > 0) return false;
    const dmg = (h.dmg || 0) * this.dmgTakenMul;
    this.hp -= dmg; this.lastHitBy = h.from || null; this.lastHitT = this.G.time;
    if (h.knock) this.knock.add(h.knock);
    if (h.stun) this.stun = Math.max(this.stun, h.stun);
    if (dmg > 0) this.model.flinch = 1;
    if (h.down || (h.knock && h.knock.length() > 9)) { this.down = h.downTime || 1.6; this.downSpin = frand(-4, 4); }
    else if (dmg > 0 && !this.model.busy) this.model.play('hit', 0.3);
    this.G.events.emit('hit', { target: this, ...h, dmg });
    if (this.hp <= 0) {
      if (this.protected) { this.hp = 1; this.down = Math.max(this.down, 3); }
      else this.die(h.from, h.kind);
    }
    return true;
  }
  die(from, kind) {
    if (!this.alive) return;
    this.alive = false; this.hp = 0; this.down = 1e9; this.deadT = 0;
    this.model.setPose('dead');
    this.G.events.emit('death', { actor: this, from, kind });
  }
  revive(hp = this.maxHp) { this.alive = true; this.hp = hp; this.down = 0; this.downRot = 0; this.model.setPose(null); this.root.rotation.set(0, this.yaw, 0); }
  sync(dt) {
    if (this.vehicle) return;
    // chute au sol
    const lying = this.down > 0;
    if (lying) { this.down -= dt; this.downRot = damp(this.downRot, 1, 8, dt); if (!this.alive) this.deadT += dt; }
    else this.downRot = damp(this.downRot, 0, 6, dt);
    if (this.downRot > 0.02 && this.alive && this.down <= 0) this.model.setPose(null);
    else if (lying && this.alive) this.model.setPose('dead');
    this.root.position.set(this.pos.x, this.pos.y + this.downRot * 0.25, this.pos.z);
    this.root.rotation.set(-this.downRot * Math.PI / 2 * 0.98, this.yaw + this.downSpin * this.downRot * 0.1, 0, 'YXZ');
    this.root.visible = !this.hidden && !this.culled;
    const hs = Math.hypot(this.vel.x, this.vel.z);
    this.anim.speed = this.down > 0 ? 0 : hs; this.anim.grounded = this.grounded || this.swimming; this.anim.vy = this.vel.y;
    if (this.swimming) { this.anim.speed = hs * 0.6; }
    this.model.update(dt, this.anim);
    if (this.swimming) { this.model.spine.rotation.x = 1.2; }
  }
  dispose() {
    this.G.scene.remove(this.root);
    const i = this.G.actors.indexOf(this); if (i >= 0) this.G.actors.splice(i, 1);
    this.disposed = true;
  }
}
