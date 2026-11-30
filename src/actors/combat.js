// Système de combat : frappes en cône (coups, Stand), impacts sur véhicules, projectiles (balles, rouille,
// papier, plumes, couteaux, orbes), relations d'hostilité entre équipes.
import * as THREE from 'three';
import { frand, clamp } from '../core/util.js';

export function friendly(a, b) {
  if (a === b) return true;
  const A = a.team, B = b.team;
  if ((A === 'player' || A === 'ally') && (B === 'player' || B === 'ally')) return true;
  if (A === 'enemy' && B === 'enemy') return true;
  if (A === 'police' && B === 'police') return true;
  if (A === 'gang' && B === 'gang') return true;
  return false;
}

// o : { range, arc (cos), dmg, knock, up, stun, kind, origin, dir, maxHits, down, onHit }
export function strike(G, attacker, o) {
  const origin = o.origin || attacker.pos; const dir = o.dir || attacker.fwd;
  let hits = 0; const range = o.range || 1.6; const arc = o.arc ?? 0.35;
  const list = G.actors.slice().sort((a, b) => a.pos.distanceToSquared(origin) - b.pos.distanceToSquared(origin));
  for (const t of list) {
    if (t === attacker || !t.alive || t.vehicle || t.hidden) continue;
    if (o.noFriendly !== false && friendly(attacker, t)) continue;
    const dx = t.pos.x - origin.x, dz = t.pos.z - origin.z; const d = Math.hypot(dx, dz);
    if (d > range + t.radius) continue;
    if (Math.abs(t.pos.y - origin.y) > 2.2) continue;
    if (d > 0.4 && (dx * dir.x + dz * dir.z) / d < arc) continue;
    const nx = d > 0.01 ? dx / d : dir.x, nz = d > 0.01 ? dz / d : dir.z;
    const kn = new THREE.Vector3(nx * (o.knock || 2), o.up || 0, nz * (o.knock || 2));
    const ok = t.takeHit({ dmg: o.dmg, from: attacker, knock: kn, stun: o.stun ?? 0.25, kind: o.kind || 'melee', down: o.down, downTime: o.downTime });
    if (ok) {
      hits++;
      const hp = t.chestPos; G.fx.spark(hp, o.heavy ? 22 : 8, o.kind === 'stand' ? [1, 0.82, 0.3] : [1, 0.95, 0.85], o.heavy ? 9 : 5);
      if (o.onHit) o.onHit(t, hp);
    }
    if (o.maxHits && hits >= o.maxHits) break;
  }
  // véhicules
  if (o.vehicles !== false) for (const v of G.vehicles.list) {
    if (v.dead && !v.mesh.visible) continue;
    const dx = v.pos.x - origin.x, dz = v.pos.z - origin.z; const d = Math.hypot(dx, dz);
    if (d > range + v.spec.len * 0.5) continue;
    if (d > 0.5 && (dx * dir.x + dz * dir.z) / d < arc - 0.2) continue;
    if (v === attacker.vehicle) continue;
    const f = (o.knock || 2) * (o.heavy ? 1.6 : 0.4);
    v.applyImpulse(dir.x * f * 2.2, dir.z * f * 2.2, o.heavy ? f * 0.5 : 0);
    v.damage(o.dmg * (o.kind === 'stand' ? 1.2 : 0.4), { x: origin.x + dir.x * range, z: origin.z + dir.z * range, y: origin.y + 0.8 }, attacker);
    if (o.onVehicle) o.onVehicle(v);
    hits++;
  }
  return hits;
}

// ---------- PROJECTILES ----------
const PGEO = {};
function geoFor(kind) {
  if (PGEO[kind]) return PGEO[kind];
  let g;
  if (kind === 'bullet') { g = new THREE.CylinderGeometry(0.02, 0.02, 0.9, 4); g.rotateX(Math.PI / 2); }
  else if (kind === 'paper') { const s = new THREE.Shape(); s.moveTo(0, 0.35); s.lineTo(0.22, -0.2); s.lineTo(0, -0.1); s.lineTo(-0.22, -0.2); s.lineTo(0, 0.35); g = new THREE.ShapeGeometry(s); g.rotateX(-Math.PI / 2); g.rotateY(Math.PI); }
  else if (kind === 'feather') { g = new THREE.SphereGeometry(0.12, 6, 4); g.scale(0.4, 0.15, 2.2); }
  else if (kind === 'knife') { g = new THREE.ConeGeometry(0.05, 0.5, 4); g.rotateX(Math.PI / 2); }
  else if (kind === 'rust') { g = new THREE.IcosahedronGeometry(0.35, 1); }
  else if (kind === 'mirror') { g = new THREE.OctahedronGeometry(0.3, 0); }
  else { g = new THREE.SphereGeometry(0.3, 12, 8); }
  return (PGEO[kind] = g);
}
const PMAT = {
  bullet: new THREE.MeshBasicMaterial({ color: 0xfff1a0 }),
  paper: new THREE.MeshStandardMaterial({ color: 0xf4f1ea, side: THREE.DoubleSide, emissive: 0x444038 }),
  feather: new THREE.MeshStandardMaterial({ color: 0x111118, roughness: 0.3, metalness: 0.4, emissive: 0x220033 }),
  knife: new THREE.MeshStandardMaterial({ color: 0xdfe6ee, metalness: 1, roughness: 0.15, emissive: 0x332255 }),
  rust: new THREE.MeshStandardMaterial({ color: 0x9a4a1c, roughness: 0.9, emissive: 0x3a1200 }),
  mirror: new THREE.MeshStandardMaterial({ color: 0xe8f4ff, metalness: 1, roughness: 0.02, emissive: 0x6070a0 }),
  orb: new THREE.MeshStandardMaterial({ color: 0xff5a2a, emissive: 0xff3a10, emissiveIntensity: 2.5 }),
  dark: new THREE.MeshStandardMaterial({ color: 0x2a0a3a, emissive: 0x7a1aff, emissiveIntensity: 2.0 }),
};

export class Projectiles {
  constructor(G) { this.G = G; this.list = []; }
  spawn(o) {
    const m = new THREE.Mesh(geoFor(o.kind || 'orb'), PMAT[o.mat || o.kind] || PMAT.orb);
    m.position.copy(o.pos); if (o.scale) m.scale.setScalar(o.scale); this.G.scene.add(m);
    const p = { mesh: m, pos: o.pos.clone(), vel: o.vel.clone(), dmg: o.dmg || 10, owner: o.owner, kind: o.kind || 'orb', life: o.life || 3, radius: o.radius || 0.3, homing: o.homing || 0, target: o.target || null, speed: o.vel.length(), knock: o.knock ?? 3, gravity: o.gravity || 0, slow: o.slow || 0, delay: o.delay || 0, spin: o.spin || 0, onHit: o.onHit, unblockable: o.unblockable };
    this.list.push(p); return p;
  }
  clear() { for (const p of this.list) this.G.scene.remove(p.mesh); this.list.length = 0; }
  update(dt) {
    const G = this.G;
    for (let i = this.list.length - 1; i >= 0; i--) {
      const p = this.list[i];
      if (p.delay > 0) { p.delay -= dt; p.mesh.rotation.y += dt * 6; continue; }
      p.life -= dt;
      if (p.homing && p.target && p.target.alive) {
        const to = p.target.chestPos.sub(p.pos).normalize().multiplyScalar(p.speed);
        p.vel.lerp(to, 1 - Math.exp(-p.homing * dt));
        p.vel.setLength(p.speed);
      }
      p.vel.y -= p.gravity * dt;
      const prev = p.pos.clone();
      p.pos.addScaledVector(p.vel, dt);
      p.mesh.position.copy(p.pos);
      if (p.kind !== 'rust' && p.kind !== 'orb') p.mesh.lookAt(p.pos.clone().add(p.vel));
      if (p.spin) p.mesh.rotation.z += p.spin * dt;
      let dead = p.life <= 0;
      // collision avec le décor
      if (!dead) {
        const t = G.col.raycast(prev.x, prev.y, prev.z, p.pos.x, p.pos.y, p.pos.z);
        if (t < 1) { dead = true; G.fx.spark(prev.clone().lerp(p.pos, t), 5, [1, 0.8, 0.5], 3); if (p.kind === 'bullet') G.audio.play('ricochet', { pos: p.pos, vol: 0.3 }); }
      }
      // collision avec les personnages
      if (!dead) for (const a of G.actors) {
        if (!a.alive || a === p.owner || a.hidden || (p.owner && friendly(p.owner, a))) continue;
        if (a.vehicle) continue;
        const c = a.pos; const dy = p.pos.y - (c.y + a.height * 0.5);
        if (Math.abs(dy) > a.height * 0.6) continue;
        if ((p.pos.x - c.x) ** 2 + (p.pos.z - c.z) ** 2 < (a.radius + p.radius) ** 2) {
          const kn = p.vel.clone().setY(0).normalize().multiplyScalar(p.knock);
          // le Stand du joueur peut parer les projectiles pendant le barrage
          if (a === G.player && G.stand && G.stand.blocking && !p.unblockable) { G.fx.spark(p.pos, 10, [1, 0.9, 0.5], 6); G.audio.play('clang', { pos: p.pos, vol: 0.4 }); G.stand.onDeflect(); dead = true; break; }
          a.takeHit({ dmg: p.dmg, from: p.owner, knock: kn, stun: 0.2, kind: p.kind });
          if (p.slow && a === G.player) G.player.slowT = Math.max(G.player.slowT || 0, p.slow);
          G.fx.spark(p.pos, 8, p.kind === 'rust' ? [0.8, 0.4, 0.15] : [1, 0.9, 0.7], 4);
          if (p.onHit) p.onHit(a);
          dead = true; break;
        }
      }
      // véhicules du joueur
      if (!dead && G.player.vehicle) {
        const v = G.player.vehicle;
        if (Math.hypot(p.pos.x - v.pos.x, p.pos.z - v.pos.z) < v.spec.len * 0.5 && p.pos.y < v.pos.y + v.spec.h + 0.5 && p.owner !== G.player) {
          v.damage(p.dmg * 0.6, p.pos, p.owner); G.fx.spark(p.pos, 6); dead = true;
          if (Math.random() < 0.15) G.player.takeHit({ dmg: p.dmg * 0.35, from: p.owner, kind: 'bullet' });
        }
      }
      if (dead) { G.scene.remove(p.mesh); this.list.splice(i, 1); }
    }
  }
}

// tir d'arme à feu par un PNJ (balle visible + dispersion)
export function shoot(G, shooter, target, o = {}) {
  const from = shooter.pos.clone(); from.y += shooter.height * 0.75;
  const f = shooter.fwd; from.addScaledVector(f, 0.5);
  const to = target.chestPos ? target.chestPos : target.clone();
  const spread = o.spread ?? 0.06;
  const dir = to.sub(from).normalize(); dir.x += frand(-spread, spread); dir.y += frand(-spread, spread) * 0.5; dir.z += frand(-spread, spread); dir.normalize();
  G.projectiles.spawn({ kind: 'bullet', pos: from, vel: dir.multiplyScalar(o.speed || 70), dmg: o.dmg || 8, owner: shooter, life: 1.2, radius: 0.25, knock: 1.2 });
  G.fx.add.spawn({ x: from.x, y: from.y, z: from.z, life: 0.06, s0: 0.6, s1: 0.3, r: 1, gg: 0.8, b: 0.4 });
  G.audio.play('gunshot', { pos: from, vol: 0.6 });
  G.events.emit('gunshot', { pos: from, by: shooter });
}
export { clamp };
