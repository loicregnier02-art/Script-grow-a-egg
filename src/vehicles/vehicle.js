// Véhicules : modèles procéduraux (profil extrudé, vitrages, intérieur, roues, phares), physique de conduite
// arcade-réaliste (adhérence, dérive, masse, suspension visuelle), collisions, dégâts et déformation.
import * as THREE from 'three';
import { clamp, damp, lerp, frand, fpick, wrapAngle } from '../core/util.js';
import { SEA_LEVEL } from '../world/layout.js';
import { headlightTex } from '../gfx/textures.js';

export const SPECS = {
  compact: { name: 'Fiamma Pico', len: 3.7, w: 1.7, h: 1.45, mass: 950, vmax: 36, accel: 6.5, grip: 7.5, steer: 0.62, profile: 'hatch', colors: ['#d8342c', '#f2f0e8', '#3a7bd5', '#f5c542', '#4caf50', '#222'] },
  sedan: { name: 'Varenne Berlina', len: 4.6, w: 1.82, h: 1.45, mass: 1400, vmax: 44, accel: 9, grip: 7, steer: 0.55, profile: 'sedan', colors: ['#1d1d22', '#c0c4c8', '#7a1220', '#203a5a', '#e8e6e0', '#4a4f55'] },
  sports: { name: 'Saetta GT', len: 4.4, w: 1.95, h: 1.18, mass: 1250, vmax: 64, accel: 15, grip: 9.5, steer: 0.55, profile: 'sport', colors: ['#e0201c', '#ffb400', '#101010', '#1a6aff', '#f4f4f4', '#6a1aa0'] },
  muscle: { name: 'Toro 72', len: 4.9, w: 1.95, h: 1.32, mass: 1550, vmax: 56, accel: 12.5, grip: 6.2, steer: 0.5, profile: 'muscle', colors: ['#1a3a6a', '#7a1a1a', '#e8b030', '#0e0e0e'] },
  van: { name: 'Corriere', len: 5.2, w: 2.0, h: 2.3, mass: 2300, vmax: 31, accel: 8.5, grip: 6, steer: 0.5, profile: 'van', colors: ['#f2f2f0', '#2a5a8a', '#c8a040', '#555'] },
  truck: { name: 'Titano', len: 7.6, w: 2.45, h: 3.2, mass: 6500, vmax: 26, accel: 4.2, grip: 6, steer: 0.42, profile: 'truck', colors: ['#c84a1a', '#2a6a3a', '#3a3a3a', '#e0e0e0'] },
  taxi: { name: 'Taxi Fiamma', len: 4.6, w: 1.82, h: 1.45, mass: 1400, vmax: 44, accel: 9, grip: 7, steer: 0.55, profile: 'sedan', colors: ['#f6c21a'], taxi: true },
  police: { name: 'Polizia Interceptor', len: 4.7, w: 1.85, h: 1.45, mass: 1500, vmax: 58, accel: 13, grip: 8.5, steer: 0.58, profile: 'sedan', colors: ['#f4f4f4'], police: true },
  moto: { name: 'Scintilla 125', len: 2.0, w: 0.7, h: 1.1, mass: 180, vmax: 40, accel: 11, grip: 8, steer: 0.7, profile: 'moto', colors: ['#d02020', '#2050d0', '#e0e0e0', '#ffb020'], bike: true },
  phantom: { name: 'Fantôme de Minuit', len: 4.8, w: 1.95, h: 1.25, mass: 1600, vmax: 64, accel: 15, grip: 8, steer: 0.55, profile: 'muscle', colors: ['#120018'], phantom: true },
};

const PROFILES = {
  // points (x le long de la longueur normalisée -0.5..0.5, y en fraction de la hauteur) : caisse basse puis vitrage
  hatch: { body: [[-0.5, 0.18], [-0.5, 0.55], [-0.42, 0.6], [0.32, 0.58], [0.5, 0.45], [0.5, 0.18]], cab: [[-0.46, 0.58], [-0.4, 0.97], [0.05, 1.0], [0.28, 0.6]] },
  sedan: { body: [[-0.5, 0.2], [-0.5, 0.52], [-0.33, 0.6], [0.25, 0.6], [0.5, 0.47], [0.5, 0.2]], cab: [[-0.32, 0.6], [-0.2, 0.98], [0.08, 1.0], [0.24, 0.6]] },
  sport: { body: [[-0.5, 0.2], [-0.5, 0.58], [-0.3, 0.62], [0.2, 0.6], [0.5, 0.38], [0.5, 0.2]], cab: [[-0.3, 0.62], [-0.12, 0.97], [0.05, 0.98], [0.2, 0.6]] },
  muscle: { body: [[-0.5, 0.2], [-0.5, 0.6], [-0.3, 0.64], [0.12, 0.64], [0.5, 0.58], [0.5, 0.2]], cab: [[-0.28, 0.64], [-0.15, 0.98], [0.06, 0.98], [0.12, 0.64]] },
  van: { body: [[-0.5, 0.12], [-0.5, 0.95], [0.25, 0.98], [0.5, 0.55], [0.5, 0.12]], cab: [[0.24, 0.92], [0.27, 0.95], [0.42, 0.62], [0.36, 0.6]] },
  truck: { body: [[-0.5, 0.15], [-0.5, 1.0], [0.18, 1.0], [0.18, 0.4], [0.5, 0.4], [0.5, 0.15]], cab: [[0.2, 0.42], [0.2, 0.85], [0.47, 0.85], [0.5, 0.45]] },
};

const glassMat = new THREE.MeshStandardMaterial({ color: 0x0f161d, roughness: 0.05, metalness: 0.9, envMapIntensity: 2, transparent: true, opacity: 0.88 });
const tireMat = new THREE.MeshStandardMaterial({ color: 0x151515, roughness: 0.9 });
const rimMat = new THREE.MeshStandardMaterial({ color: 0xd6d9de, roughness: 0.25, metalness: 1 });
const chromeMat = new THREE.MeshStandardMaterial({ color: 0xeeeeee, roughness: 0.1, metalness: 1 });
const darkMat = new THREE.MeshStandardMaterial({ color: 0x1a1a1c, roughness: 0.7 });
const seatMat = new THREE.MeshStandardMaterial({ color: 0x3a2a22, roughness: 0.8 });
const wreckMat = new THREE.MeshStandardMaterial({ color: 0x1a1612, roughness: 1 });
let glowTex = null;

function extrude(points, len, h, width, bevel = 0.06) {
  const s = new THREE.Shape(); points.forEach(([x, y], i) => (i ? s.lineTo(x * len, y * h) : s.moveTo(x * len, y * h)));
  const g = new THREE.ExtrudeGeometry(s, { depth: width - bevel * 2, bevelEnabled: true, bevelThickness: bevel, bevelSize: bevel, bevelSegments: 3, curveSegments: 4, steps: 2 });
  g.translate(0, 0, -(width - bevel * 2) / 2);
  g.rotateY(-Math.PI / 2); // longueur suivant +z (avant)
  return g;
}

export class Vehicle {
  constructor(G, type, o = {}) {
    this.G = G; this.type = type; const sp = this.spec = SPECS[type];
    this.color = o.color || fpick(sp.colors);
    this.pos = new THREE.Vector3(o.x || 0, o.y ?? 0, o.z || 0); this.heading = o.heading || 0;
    this.vel = new THREE.Vector3(); this.vy = 0; this.angVel = 0;
    this.throttle = 0; this.steer = 0; this.steerVis = 0; this.brake = 0; this.handbrake = false;
    this.hp = o.hp || (sp.police ? 1400 : 1000); this.maxHp = this.hp; this.dead = false; this.burnT = 0; this.wreckT = 0;
    this.driver = null; this.mode = o.mode || 'dynamic'; this.ai = null; this.persistent = !!o.persistent;
    this.siren = false; this.sirenT = 0; this.horn = false; this.airborne = false; this.pitch = 0; this.roll = 0; this.susp = 0;
    this.wheelRot = 0; this.lightsOn = false; this.locked = !!o.locked;
    this.build();
    G.scene.add(this.mesh);
    G.vehicles.list.push(this);
  }
  build() {
    const sp = this.spec; const g = this.mesh = new THREE.Group();
    const L = sp.len, H = sp.h, W = sp.w;
    this.bodyMat = new THREE.MeshPhysicalMaterial({ color: this.color, roughness: 0.32, metalness: 0.55, clearcoat: 1, clearcoatRoughness: 0.08, envMapIntensity: 1.2 });
    if (sp.phantom) { this.bodyMat.emissive = new THREE.Color(0x5a1aa0); this.bodyMat.emissiveIntensity = 0.6; }
    const lift = sp.bike ? 0 : 0.0;
    if (sp.bike) {
      const frame = new THREE.Mesh(new THREE.BoxGeometry(0.25, 0.4, 1.3), this.bodyMat); frame.position.set(0, 0.62, 0); g.add(frame);
      const tank = new THREE.Mesh(new THREE.CapsuleGeometry(0.18, 0.5, 4, 10).rotateX(Math.PI / 2), this.bodyMat); tank.position.set(0, 0.85, 0.15); g.add(tank);
      const seat = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.1, 0.6), darkMat); seat.position.set(0, 0.92, -0.35); g.add(seat);
      const bar = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.7).rotateZ(Math.PI / 2), chromeMat); bar.position.set(0, 1.08, 0.62); g.add(bar);
      const fork = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.7), chromeMat); fork.position.set(0, 0.7, 0.75); fork.rotation.x = -0.35; g.add(fork);
      this.body = frame;
    } else {
      const P = PROFILES[sp.profile];
      const bg = extrude(P.body, L, H, W, 0.07);
      this.body = new THREE.Mesh(bg, this.bodyMat); this.body.castShadow = true; this.body.receiveShadow = true; g.add(this.body);
      const cg = extrude(P.cab, L, H, W * 0.86, 0.05);
      const cab = new THREE.Mesh(cg, glassMat); cab.castShadow = true; g.add(cab);
      // toit opaque
      if (sp.profile !== 'van' && sp.profile !== 'truck') {
        const roof = new THREE.Mesh(new THREE.BoxGeometry(W * 0.8, 0.05, L * 0.25), this.bodyMat); roof.position.set(0, H * 0.99, (P.cab[1][0] + P.cab[2][0]) / 2 * L); g.add(roof);
      }
      // intérieur (sièges, volant) visible à travers les vitres
      for (const sx of [-0.25, 0.25]) { const s = new THREE.Mesh(new THREE.BoxGeometry(W * 0.3, H * 0.35, 0.18), seatMat); s.position.set(sx * W, H * 0.62, -0.05 * L); g.add(s); }
      const wheel = new THREE.Mesh(new THREE.TorusGeometry(0.17, 0.025, 6, 16), darkMat); wheel.position.set(0.25 * W, H * 0.68, 0.12 * L); wheel.rotation.x = -0.4; g.add(wheel);
      // pare-chocs et calandre
      const bump = new THREE.BoxGeometry(W * 0.98, H * 0.12, 0.12);
      const bf = new THREE.Mesh(bump, sp.profile === 'muscle' ? chromeMat : darkMat); bf.position.set(0, H * 0.25, L * 0.5 + 0.02); g.add(bf);
      const br = new THREE.Mesh(bump, sp.profile === 'muscle' ? chromeMat : darkMat); br.position.set(0, H * 0.25, -L * 0.5 - 0.02); g.add(br);
      // phares / feux
      this.headMat = new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xfff2d0, emissiveIntensity: 0.4 });
      this.tailMat = new THREE.MeshStandardMaterial({ color: 0x550000, emissive: 0xff1010, emissiveIntensity: 0.3 });
      const hy = sp.profile === 'truck' ? H * 0.3 : H * 0.42;
      for (const sx of [-1, 1]) {
        const hl = new THREE.Mesh(new THREE.BoxGeometry(W * 0.2, H * 0.08, 0.05), this.headMat); hl.position.set(sx * W * 0.33, hy, L * 0.5 + 0.06); g.add(hl);
        const tl = new THREE.Mesh(new THREE.BoxGeometry(W * 0.22, H * 0.07, 0.05), this.tailMat); tl.position.set(sx * W * 0.34, H * 0.47, -L * 0.5 - 0.06); g.add(tl);
      }
      // halos de phares (nuit)
      glowTex ||= headlightTex();
      const gm = new THREE.SpriteMaterial({ map: glowTex, color: 0xfff3d8, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
      this.glows = [];
      for (const sx of [-1, 1]) { const s = new THREE.Sprite(gm); s.scale.set(1.4, 1.4, 1); s.position.set(sx * W * 0.33, hy, L * 0.5 + 0.2); g.add(s); this.glows.push(s); }
      this.glowMat = gm;
      if (sp.taxi) { const t = new THREE.Mesh(new THREE.BoxGeometry(0.6, 0.18, 0.25), new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xffd040, emissiveIntensity: 0.8 })); t.position.set(0, H + 0.1, (P.cab[1][0] + P.cab[2][0]) / 2 * L); g.add(t); }
      if (sp.police) {
        const bar = new THREE.Group(); bar.position.set(0, H + 0.08, (P.cab[1][0] + P.cab[2][0]) / 2 * L);
        this.sirenR = new THREE.MeshStandardMaterial({ color: 0x400000, emissive: 0xff0000, emissiveIntensity: 0 });
        this.sirenB = new THREE.MeshStandardMaterial({ color: 0x000040, emissive: 0x0040ff, emissiveIntensity: 0 });
        const a = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.14, 0.25), this.sirenR); a.position.x = -0.28; bar.add(a);
        const b = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.14, 0.25), this.sirenB); b.position.x = 0.28; bar.add(b);
        g.add(bar);
        // bande bleue
        const stripe = new THREE.Mesh(new THREE.BoxGeometry(W + 0.02, 0.18, L * 0.7), new THREE.MeshStandardMaterial({ color: 0x14306a })); stripe.position.set(0, H * 0.42, 0); g.add(stripe);
      }
      if (sp.profile === 'truck') { const box = new THREE.Mesh(new THREE.BoxGeometry(W, H * 0.85, L * 0.66), new THREE.MeshStandardMaterial({ color: 0xdedad0, roughness: 0.7 })); box.position.set(0, H * 0.6, -L * 0.15); box.castShadow = true; g.add(box); }
    }
    // roues
    this.wheels = [];
    const wr = sp.bike ? 0.32 : sp.profile === 'truck' ? 0.5 : 0.34, ww = sp.bike ? 0.12 : 0.24;
    const tg = new THREE.CylinderGeometry(wr, wr, ww, 18).rotateZ(Math.PI / 2);
    const rg = new THREE.CylinderGeometry(wr * 0.62, wr * 0.62, ww + 0.02, 10).rotateZ(Math.PI / 2);
    const pos = sp.bike ? [[0, 0.78], [0, -0.78]] : [[-1, 0.33], [1, 0.33], [-1, -0.33], [1, -0.33]];
    for (const [sx, sz] of pos) {
      const pivot = new THREE.Group(); pivot.position.set(sx * (W * 0.5 - ww * 0.35), wr, sp.bike ? sz : sz * L);
      const spin = new THREE.Group(); pivot.add(spin);
      const t = new THREE.Mesh(tg, tireMat); t.castShadow = true; spin.add(t); spin.add(new THREE.Mesh(rg, rimMat));
      g.add(pivot); this.wheels.push({ pivot, spin, front: sz > 0 });
    }
    this.wheelR = wr;
    // copie des positions d'origine pour la déformation
    if (this.body.geometry.attributes.position) this.basePos = this.body.geometry.attributes.position.array.slice();
    g.traverse((o) => { if (o.isMesh) o.castShadow = true; });
    this.updateMesh();
  }
  get fwd() { return new THREE.Vector3(Math.sin(this.heading), 0, Math.cos(this.heading)); }
  get right() { return new THREE.Vector3(-Math.cos(this.heading), 0, Math.sin(this.heading)); }
  get fwdSpeed() { return this.vel.x * Math.sin(this.heading) + this.vel.z * Math.cos(this.heading); }
  get speedAbs() { return Math.hypot(this.vel.x, this.vel.z); }
  get kmh() { return this.speedAbs * 3.6; }
  applyImpulse(x, z, up = 0) {
    if (this.mode === 'kinematic') this.toDynamic();
    const k = 1500 / this.spec.mass; this.vel.x += x * k; this.vel.z += z * k; if (up) { this.vy += up * k; this.airborne = true; }
    this.angVel += frand(-1, 1) * Math.hypot(x, z) * 0.05 * k;
  }
  toDynamic() { if (this.mode === 'kinematic') { this.mode = 'dynamic'; if (this.ai) this.ai.panic = true; } }
  damage(amount, at, by) {
    if (this.dead) return;
    this.hp -= amount;
    if (at) this.deform(at, Math.min(0.35, amount / 300));
    if (by && by === this.G.player && this.driver && this.driver !== this.G.player) this.G.events.emit('vehicleAttacked', { vehicle: this, by });
    if (this.hp <= 0) this.ignite();
  }
  deform(at, amt) {
    if (!this.basePos || amt < 0.01) return;
    // point d'impact en coordonnées locales
    const lx = at.x - this.pos.x, lz = at.z - this.pos.z; const c = Math.cos(-this.heading), s = Math.sin(-this.heading);
    const px = lx * c + lz * s, pz = -lx * s + lz * c; const py = (at.y ?? this.pos.y + 0.6) - this.pos.y;
    const pa = this.body.geometry.attributes.position; const a = pa.array; const R = 1.1;
    for (let i = 0; i < a.length; i += 3) {
      const dx = a[i] - px, dy = a[i + 1] - py, dz = a[i + 2] - pz; const d = Math.hypot(dx, dy * 0.7, dz);
      if (d < R) { const f = (1 - d / R) * amt; a[i] -= Math.sign(a[i]) * f * 0.6 * Math.abs(dx) / (d + 0.01) + (Math.abs(px) > Math.abs(pz) * 0.4 ? 0 : 0); a[i + 2] -= Math.sign(pz) * f * (Math.abs(pz) > this.spec.len * 0.35 ? 1 : 0.3); a[i + 1] -= f * 0.25; }
    }
    pa.needsUpdate = true; this.body.geometry.computeVertexNormals();
    this.dented = true;
  }
  ignite() { if (this.burnT > 0 || this.dead) return; this.burnT = 4.5; this.G.audio.play('fire', { pos: this.pos, vol: 0.5 }); }
  explode() {
    const G = this.G; this.dead = true; this.burnT = 0; this.hp = 0;
    G.fx.explosion(this.pos.clone().setY(this.pos.y + 1)); G.audio.play('explosion', { pos: this.pos, vol: 1 }); G.rig.shake(Math.max(0, 1 - G.player.pos.distanceTo(this.pos) / 60) * 0.8);
    this.bodyMat.color.set(0x1a1612); this.bodyMat.metalness = 0.2; this.bodyMat.roughness = 1; this.bodyMat.clearcoat = 0;
    if (this.headMat) { this.headMat.emissiveIntensity = 0; this.tailMat.emissiveIntensity = 0; this.glowMat.opacity = 0; }
    this.vy = 6; this.airborne = true; this.angVel += frand(-2, 2);
    for (const a of G.actors) { const d = a.pos.distanceTo(this.pos); if (d < 7 && !a.vehicle) a.takeHit({ dmg: (7 - d) * 14, from: this.lastAttacker, kind: 'explosion', knock: a.pos.clone().sub(this.pos).setY(0).normalize().multiplyScalar(10).setY(6), down: true }); }
    for (const v of G.vehicles.list) { if (v === this || v.dead) continue; const d = v.pos.distanceTo(this.pos); if (d < 8) { v.applyImpulse((v.pos.x - this.pos.x) * 2, (v.pos.z - this.pos.z) * 2, 3); v.damage((8 - d) * 60, this.pos); } }
    if (this.driver) { const d = this.driver; G.vehicles.exit(d, true); d.takeHit({ dmg: 999, kind: 'explosion' }); }
    G.events.emit('explosion', { pos: this.pos.clone(), vehicle: this });
  }
  // repousse un personnage hors de la carrosserie (boîte orientée)
  pushActor(a) {
    if (a.vehicle === this) return;
    const dx = a.pos.x - this.pos.x, dz = a.pos.z - this.pos.z;
    if (dx * dx + dz * dz > (this.spec.len * 0.5 + 1) ** 2) return;
    if (a.pos.y > this.pos.y + this.spec.h + 0.1) return;
    const c = Math.cos(this.heading), s = Math.sin(this.heading);
    let lx = dx * c - dz * s, lz = dx * s + dz * c; // repère local (x = droite/gauche, z = avant)
    const hx = this.spec.w * 0.5 + a.radius, hz = this.spec.len * 0.5 + a.radius;
    if (Math.abs(lx) < hx && Math.abs(lz) < hz) {
      // monter sur le toit si on arrive par au-dessus
      if (a.pos.y > this.pos.y + this.spec.h * 0.7 && a.vel.y <= 0) { a.pos.y = this.pos.y + this.spec.h; a.vel.y = 0; a.grounded = true; return; }
      const px = hx - Math.abs(lx), pz = hz - Math.abs(lz);
      if (px < pz) lx = Math.sign(lx) * hx; else lz = Math.sign(lz) * hz;
      a.pos.x = this.pos.x + lx * c + lz * s; a.pos.z = this.pos.z - lx * s + lz * c;
    }
  }
  updateMesh() {
    const m = this.mesh; m.position.set(this.pos.x, this.pos.y + this.susp, this.pos.z);
    m.rotation.set(this.pitch, this.heading, this.roll, 'YXZ');
    for (const w of this.wheels) { if (w.front) w.pivot.rotation.y = this.steerVis * 0.55; w.spin.rotation.x = this.wheelRot; }
  }
  // ---------------- PHYSIQUE ----------------
  physics(dt) {
    const G = this.G, sp = this.spec;
    const f = this.fwd; const r = this.right;
    let vf = this.vel.x * f.x + this.vel.z * f.z; let vr = this.vel.x * r.x + this.vel.z * r.z;
    const onGround = !this.airborne;
    const sunk = this.pos.y < SEA_LEVEL - 0.9;
    const alive = !this.dead && !sunk && this.burnT <= 0 || (this.burnT > 0 && this.burnT > 2.5);
    if (onGround) {
      // moteur / frein
      const thr = alive ? this.throttle : 0;
      if (thr > 0) { if (vf < -0.5) vf += 30 * thr * dt; else vf += sp.accel * thr * (1 - clamp(vf / sp.vmax, 0, 1) ** 2) * dt; }
      else if (thr < 0) { if (vf > 0.5) vf += 32 * thr * dt; else vf += sp.accel * 0.5 * thr * (1 - clamp(-vf / (sp.vmax * 0.35), 0, 1)) * dt; }
      if (this.brake > 0) vf = damp(vf, 0, 4 * this.brake, dt);
      // frottements
      vf -= vf * (0.08 + (thr === 0 ? 0.35 : 0)) * dt + Math.sign(vf) * Math.min(Math.abs(vf), (thr === 0 ? 1.2 : 0) * dt);
      // adhérence latérale (dérive avec frein à main)
      const wet = G.env.wet;
      const grip = sp.grip * (this.handbrake ? 0.18 : 1) * (1 - wet * 0.3) * (this.dead ? 0.6 : 1);
      vr = damp(vr, 0, grip, dt);
      if (this.handbrake) vf = damp(vf, 0, 0.8, dt);
      // direction (modèle bicyclette)
      // vitesse de lacet maximale décroissante avec la vitesse (stabilité à haute vitesse)
      this.steerVis = damp(this.steerVis, this.steer, 8, dt);
      const av = Math.abs(vf);
      const yawRate = this.steerVis * Math.sign(vf) * sp.steer * 3.2 * Math.min(1, av / 5) / (1 + av * 0.045);
      this.angVel = damp(this.angVel, yawRate * (this.handbrake ? 1.5 : 1), this.handbrake ? 4 : 10, dt);
    } else {
      this.angVel *= Math.exp(-0.5 * dt);
    }
    this.heading = wrapAngle(this.heading + this.angVel * dt);
    const nf = this.fwd, nr = this.right;
    this.vel.x = nf.x * vf + nr.x * vr; this.vel.z = nf.z * vf + nr.z * vr;
    this.pos.x += this.vel.x * dt; this.pos.z += this.vel.z * dt;
    // collisions avec le décor (3 cercles le long du châssis)
    const rad = sp.w * 0.5; let hitN = null; const n = sp.bike ? 1 : 3;
    for (let k = 0; k < n; k++) {
      const off = n === 1 ? 0 : (k - 1) * (sp.len * 0.5 - rad);
      const c = new THREE.Vector3(this.pos.x + nf.x * off, 0, this.pos.z + nf.z * off); const before = c.clone();
      const h = G.col.resolveCircle(c, rad, this.pos.y + 0.3, sp.h);
      if (h) { this.pos.x += c.x - before.x; this.pos.z += c.z - before.z; hitN = h; }
    }
    if (hitN) {
      const vn = this.vel.x * hitN.nx + this.vel.z * hitN.nz;
      if (vn < 0) {
        const imp = -vn;
        this.vel.x -= vn * hitN.nx * 1.35; this.vel.z -= vn * hitN.nz * 1.35; this.vel.multiplyScalar(0.8);
        this.angVel += (Math.random() - 0.5) * imp * 0.12;
        if (imp > 4) {
          this.damage(imp * imp * 0.9, { x: this.pos.x - hitN.nx * sp.w * 0.5, y: this.pos.y + 0.6, z: this.pos.z - hitN.nz * sp.w * 0.5 });
          G.fx.spark(new THREE.Vector3(this.pos.x - hitN.nx * rad, this.pos.y + 0.5, this.pos.z - hitN.nz * rad), Math.min(30, imp * 2), [1, 0.8, 0.5], 5);
          G.audio.play('crash', { pos: this.pos, vol: clamp(imp / 20, 0.2, 1) });
          if (this.driver === G.player) { G.rig.shake(clamp(imp / 40, 0.05, 0.5)); if (imp > 18) G.player.takeHit({ dmg: (imp - 18) * 2, kind: 'crash' }); }
        }
      }
    }
    // sol, suspension, tangage/roulis
    const gC = G.col.groundAt(this.pos.x, this.pos.z, this.pos.y + 0.8);
    if (this.airborne) {
      this.vy -= 22 * dt; this.pos.y += this.vy * dt;
      if (this.pos.y <= gC) { if (this.vy < -8) { this.damage(-this.vy * 6); G.audio.play('crash', { pos: this.pos, vol: 0.5 }); G.rig.shake(0.2); } this.pos.y = gC; this.vy = 0; this.airborne = false; this.susp = -0.12; }
    } else {
      if (gC < this.pos.y - 0.6) { this.airborne = true; this.vy = 0; }
      else this.pos.y = damp(this.pos.y, gC, 20, dt);
    }
    this.susp = damp(this.susp, 0, 6, dt);
    if (!sp.bike) {
      const hf = G.col.groundAt(this.pos.x + nf.x * sp.len * 0.4, this.pos.z + nf.z * sp.len * 0.4, this.pos.y + 0.8);
      const hb = G.col.groundAt(this.pos.x - nf.x * sp.len * 0.4, this.pos.z - nf.z * sp.len * 0.4, this.pos.y + 0.8);
      const accelPitch = clamp(-(vf - (this.lastVf || vf)) / dt * 0.004, -0.06, 0.06);
      this.pitch = damp(this.pitch, this.airborne ? this.pitch : -Math.atan2(hf - hb, sp.len * 0.8) + accelPitch, 8, dt);
      this.roll = damp(this.roll, clamp(-this.angVel * vf * 0.004, -0.08, 0.08), 6, dt);
    } else {
      this.roll = damp(this.roll, clamp(-this.steerVis * Math.min(1, Math.abs(vf) / 10) * 0.5, -0.6, 0.6), 6, dt);
    }
    this.lastVf = vf;
    this.wheelRot += vf * dt / this.wheelR;
    // eau
    if (sunk) { this.pos.y = Math.max(this.pos.y - dt * 0.6, SEA_LEVEL - 3); this.vel.multiplyScalar(Math.exp(-2 * dt)); if (!this.sunkT) this.sunkT = 0; this.sunkT += dt; if (this.driver === G.player && this.sunkT > 1) G.vehicles.exit(G.player, true); }
    // feu / explosion
    if (this.burnT > 0) { this.burnT -= dt; if (Math.random() < 0.6) G.fx.fire(this.pos.clone().setY(this.pos.y + sp.h * 0.6).addScaledVector(nf, sp.len * 0.35)); if (Math.random() < 0.3) G.fx.smokePuff(this.pos.clone().setY(this.pos.y + sp.h), 0.15, 1.5); if (this.burnT <= 0) this.explode(); }
    else if (!this.dead && this.hp < this.maxHp * 0.35 && Math.random() < 0.15) G.fx.smokePuff(this.pos.clone().setY(this.pos.y + sp.h * 0.7).addScaledVector(nf, sp.len * 0.4), 0.5, 0.8);
    this.collideActors(dt);
  }
  collideActors() {
    const G = this.G; const sp = this.spec; const v = this.speedAbs; if (v < 3) return;
    const f = this.fwd;
    for (const a of G.actors) {
      if (!a.alive || a.vehicle || a.down > 0.5) continue;
      const dx = a.pos.x - this.pos.x, dz = a.pos.z - this.pos.z; const d2 = dx * dx + dz * dz;
      if (d2 > (sp.len * 0.55 + 0.4) ** 2 || Math.abs(a.pos.y - this.pos.y) > 1.5) continue;
      const c = Math.cos(this.heading), s = Math.sin(this.heading);
      const lx = dx * c - dz * s, lz = dx * s + dz * c;
      if (Math.abs(lx) > sp.w * 0.5 + 0.35 || Math.abs(lz) > sp.len * 0.5 + 0.35) continue;
      const moving = (dx * this.vel.x + dz * this.vel.z) > 0;
      if (!moving) continue;
      const dmg = (a === G.player && G.stand.active) ? v * 0.8 : v * 3.2;
      a.takeHit({ dmg, from: this.driver, kind: 'car', knock: new THREE.Vector3(this.vel.x * 0.7, Math.min(8, v * 0.35), this.vel.z * 0.7), down: true, downTime: 2 });
      G.audio.play('bodyHit', { pos: a.pos, vol: 0.7 });
      this.vel.multiplyScalar(0.85); this.damage(v * 2, a.pos);
      if (this.driver === G.player) G.rig.shake(0.15);
      G.events.emit('runOver', { vehicle: this, actor: a, driver: this.driver });
    }
  }
  update(dt) {
    const G = this.G;
    if (this.mode === 'dynamic') this.physics(dt);
    // lumières
    const night = G.env.nightFactor > 0.4 || G.env.w.fog > 0.5 || G.env.w.rain > 0.5;
    if (this.headMat && !this.dead) {
      this.headMat.emissiveIntensity = night ? 3.5 : 0.35;
      this.tailMat.emissiveIntensity = (this.brake > 0.1 || this.throttle < -0.1) ? 4 : night ? 1.4 : 0.25;
      this.glowMat.opacity = night ? 0.85 : 0;
    }
    if (this.spec.police && this.sirenR) {
      this.sirenT += dt;
      const on = this.siren; const ph = Math.floor(this.sirenT * 6) % 2;
      this.sirenR.emissiveIntensity = on && ph ? 6 : 0; this.sirenB.emissiveIntensity = on && !ph ? 6 : 0;
    }
    if (this.dead) { this.wreckT += dt; if (this.wreckT < 20 && Math.random() < 0.2) G.fx.smokePuff(this.pos.clone().setY(this.pos.y + 1), 0.12, 2); }
    this.updateMesh();
  }
  dispose() {
    this.G.scene.remove(this.mesh);
    const shared = new Set([glassMat, tireMat, rimMat, chromeMat, darkMat, seatMat, wreckMat]);
    this.mesh.traverse((o) => {
      if (o.geometry) o.geometry.dispose();
      const m = o.material; if (m && !shared.has(m)) m.dispose();
    });
    this.disposed = true;
  }
}
