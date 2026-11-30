// Gestionnaire de véhicules : circulation IA sur la grille (voies, feux, intersections, distances de sécurité),
// voitures garées, poursuites de police, pilotes scénarisés, montée/descente et car-jacking.
import * as THREE from 'three';
import { Vehicle, SPECS } from './vehicle.js';
import { XS, ZS, isHighwayX, isHighwayZ, roadWidthX, roadWidthZ } from '../world/layout.js';
import { clamp, damp, dampAngle, angleDiff, frand, fpick, wrapAngle } from '../core/util.js';

const NI = XS.length, NJ = ZS.length;
const LANE = 3.4;
export function nodePos(i, j) { return new THREE.Vector3(XS[i], 0, ZS[j]); }
export function nearestNode(x, z) {
  let bi = 0, bj = 0, bd = 1e9;
  for (let i = 0; i < NI; i++) for (let j = 0; j < NJ; j++) { const d = (XS[i] - x) ** 2 + (ZS[j] - z) ** 2; if (d < bd) { bd = d; bi = i; bj = j; } }
  return [bi, bj];
}
// A* sur la grille des intersections
export function gridPath(from, to) {
  const [si, sj] = nearestNode(from.x, from.z), [ti, tj] = nearestNode(to.x, to.z);
  const key = (i, j) => i * 100 + j; const open = [[si, sj]]; const g = new Map([[key(si, sj), 0]]); const came = new Map();
  const h = (i, j) => Math.hypot(XS[i] - XS[ti], ZS[j] - ZS[tj]);
  const f = new Map([[key(si, sj), h(si, sj)]]);
  while (open.length) {
    open.sort((a, b) => f.get(key(...a)) - f.get(key(...b)));
    const [ci, cj] = open.shift();
    if (ci === ti && cj === tj) break;
    for (const [di, dj] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const ni = ci + di, nj = cj + dj; if (ni < 0 || nj < 0 || ni >= NI || nj >= NJ) continue;
      const cost = Math.hypot(XS[ni] - XS[ci], ZS[nj] - ZS[cj]) * ((di ? isHighwayZ(cj) : isHighwayX(ci)) ? 0.7 : 1);
      const ng = g.get(key(ci, cj)) + cost;
      if (ng < (g.get(key(ni, nj)) ?? 1e18)) { g.set(key(ni, nj), ng); f.set(key(ni, nj), ng + h(ni, nj)); came.set(key(ni, nj), [ci, cj]); if (!open.some((o) => o[0] === ni && o[1] === nj)) open.push([ni, nj]); }
    }
  }
  const path = [[ti, tj]]; let c = [ti, tj];
  while (came.has(key(...c))) { c = came.get(key(...c)); path.unshift(c); }
  return path.map(([i, j]) => nodePos(i, j));
}

export class Vehicles {
  constructor(G) {
    this.G = G; this.list = []; this.phase = 0; this.phaseT = 0; this.lightAxis = 0; this.lightState = [2, 0];
    this.spawnT = 0; this.maxTraffic = [14, 22, 30, 38][G.settings.quality];
    this.parkedSpawned = new Set();
  }
  spawn(type, o) { return new Vehicle(this.G, type, o); }
  remove(v) { const i = this.list.indexOf(v); if (i >= 0) this.list.splice(i, 1); if (v.driver && v.driver !== this.G.player) { v.driver.dispose?.(); } v.dispose(); }
  // ----- feux : cycle de 22 s -----
  updateLights(dt) {
    this.phaseT += dt; const T = this.phaseT % 22;
    const s0 = T < 9 ? 2 : T < 11 ? 1 : 0; const s1 = T >= 11 && T < 20 ? 2 : T >= 20 ? 1 : 0;
    if (s0 !== this.lightState[0] || s1 !== this.lightState[1] || !this.lampInit) {
      this.lightState = [s0, s1]; this.lampInit = true;
      const W = this.G.world; const lm = W.trafficLampMesh; const c = new THREE.Color();
      W.trafficLights.forEach((t, k) => {
        const st = this.lightState[t.axis];
        for (let q = 0; q < 3; q++) {
          const on = (q === 0 && st === 0) || (q === 1 && st === 1) || (q === 2 && st === 2);
          if (q === 0) c.setRGB(on ? 6 : 0.12, on ? 0.3 : 0.02, on ? 0.2 : 0.02);
          if (q === 1) c.setRGB(on ? 6 : 0.12, on ? 3.5 : 0.08, on ? 0.2 : 0.02);
          if (q === 2) c.setRGB(on ? 0.3 : 0.02, on ? 6 : 0.1, on ? 1.5 : 0.04);
          lm.setColorAt(k * 3 + q, c);
        }
      });
      lm.instanceColor.needsUpdate = true;
    }
  }
  // axe 0 : déplacement suivant z (route verticale x = const) ; vert si lightState[0] == 2
  canGo(axis) { return this.lightState[axis] === 2; }

  // ----- circulation -----
  newTrafficCar(near) {
    const G = this.G;
    for (let tries = 0; tries < 12; tries++) {
      const i = Math.floor(Math.random() * NI), j = Math.floor(Math.random() * NJ);
      const p = nodePos(i, j); const d = Math.hypot(p.x - near.x, p.z - near.z);
      if (d < 70 || d > 230) continue;
      const dirs = [[1, 0], [-1, 0], [0, 1], [0, -1]].filter(([di, dj]) => i + di >= 0 && i + di < NI && j + dj >= 0 && j + dj < NJ);
      const [di, dj] = fpick(dirs);
      // pas trop près d'une autre voiture
      if (this.list.some((v) => v.pos.distanceToSquared(p) < 400)) continue;
      const highway = di ? isHighwayZ(j) : isHighwayX(i);
      const r = Math.random();
      let type = highway ? (r < 0.25 ? 'truck' : r < 0.55 ? 'sedan' : r < 0.75 ? 'sports' : 'van') : (r < 0.3 ? 'compact' : r < 0.58 ? 'sedan' : r < 0.68 ? 'taxi' : r < 0.78 ? 'van' : r < 0.86 ? 'moto' : r < 0.93 ? 'sports' : r < 0.97 ? 'muscle' : 'truck');
      if (G.police && G.police.heat === 0 && Math.random() < 0.06) type = 'police';
      const v = new Vehicle(G, type, { x: p.x, z: p.z, mode: 'kinematic' });
      v.ai = { kind: 'traffic', i, j, di, dj, path: [], s: 0, speed: 0, limit: highway ? 21 : 12.5, honkT: 0, waitT: 0, panic: false };
      this.planNext(v, true);
      v.npcDriver = G.npcs.makeDriverProfile(type);
      if (type === 'police') v.patrol = true;
      return v;
    }
    return null;
  }
  lanePoint(i, j, di, dj, edge) {
    // point sur la voie de droite près de l'intersection (i,j), en sortie (edge=+1) ou en entrée (edge=-1)
    const hx = roadWidthX(i) / 2, hz = roadWidthZ(j) / 2;
    const right = new THREE.Vector3(-dj, 0, di); // droite de la direction (di,dj)
    const lane = (di ? isHighwayZ(j) : isHighwayX(i)) ? LANE + 1.6 : LANE;
    const p = nodePos(i, j);
    p.x += di * (edge * (hx + 0.5)) + right.x * lane; p.z += dj * (edge * (hz + 0.5)) + right.z * lane;
    // correction : "right" pour (di,dj) en repère monde = (-dj, di) ⇒ conduite à droite
    return p;
  }
  planNext(v, first = false) {
    const a = v.ai; const { i, j, di, dj } = a;
    const ni = i + di, nj = j + dj;
    // segment : de (i,j) vers (ni,nj)
    const start = this.lanePoint(i, j, di, dj, +1);
    const end = this.lanePoint(ni, nj, di, dj, -1);
    const pts = first ? [v.pos.clone().copy(start), end] : [start, end];
    // choix de la direction suivante
    const opts = [];
    for (const [ei, ej] of [[di, dj], [dj, -di], [-dj, di]]) { const xi = ni + ei, xj = nj + ej; if (xi >= 0 && xi < NI && xj >= 0 && xj < NJ) opts.push([ei, ej]); }
    let nd = opts.length ? (Math.random() < 0.55 && opts.some((o) => o[0] === di && o[1] === dj) ? [di, dj] : fpick(opts)) : [-di, -dj];
    // virage dans l'intersection (courbe de Bézier)
    const out = this.lanePoint(ni, nj, nd[0], nd[1], +1);
    const c = nodePos(ni, nj); const turning = nd[0] !== di || nd[1] !== dj;
    if (turning) {
      const ctrl = new THREE.Vector3(end.x + (out.x - end.x) * (Math.abs(di) ? 1 : 0), 0, end.z + (out.z - end.z) * (Math.abs(dj) ? 1 : 0));
      for (let k = 1; k <= 6; k++) { const t = k / 6; const u = 1 - t; pts.push(new THREE.Vector3(u * u * end.x + 2 * u * t * ctrl.x + t * t * out.x, 0, u * u * end.z + 2 * u * t * ctrl.z + t * t * out.z)); }
    } else pts.push(out);
    void c;
    a.path = pts; a.seg = 0; a.next = { i: ni, j: nj, di: nd[0], dj: nd[1] };
    a.stopLine = end; a.axis = di ? 1 : 0; a.interInner = ni > 0 && ni < NI - 1 && nj > 0 && nj < NJ - 1; a.turning = turning;
    if (first) { v.pos.copy(start); v.heading = Math.atan2(di, dj); }
  }
  driveTraffic(v, dt) {
    const G = this.G, a = v.ai;
    if (a.panic || !v.driver && !v.npcDriver) return;
    let tgt = a.path[a.seg + 1];
    if (!tgt) { Object.assign(a, a.next); this.planNext(v); tgt = a.path[1]; }
    const to = new THREE.Vector3(tgt.x - v.pos.x, 0, tgt.z - v.pos.z); const dist = to.length();
    if (dist < 1.2) { a.seg++; return; }
    // vitesse désirée
    let want = a.limit * (a.turning && a.seg >= 1 ? 0.55 : 1);
    // feu rouge
    if (a.seg === 0 && a.interInner && !this.canGo(a.axis)) {
      const ds = Math.hypot(a.stopLine.x - v.pos.x, a.stopLine.z - v.pos.z);
      if (ds < 22) want = Math.min(want, Math.max(0, (ds - 1.5) * 0.9));
    }
    // obstacles devant (véhicules, piétons, joueur)
    const f = v.fwd; let blocked = 99;
    for (const o of this.list) {
      if (o === v) continue; const dx = o.pos.x - v.pos.x, dz = o.pos.z - v.pos.z; const fd = dx * f.x + dz * f.z; if (fd < 0 || fd > 22) continue;
      const lat = Math.abs(dx * f.z - dz * f.x); if (lat < 2.3) blocked = Math.min(blocked, fd - (o.spec.len + v.spec.len) * 0.5);
    }
    for (const p of G.actors) {
      if (!p.alive || p.vehicle) continue; const dx = p.pos.x - v.pos.x, dz = p.pos.z - v.pos.z; const fd = dx * f.x + dz * f.z; if (fd < 0 || fd > 14) continue;
      const lat = Math.abs(dx * f.z - dz * f.x); if (lat < 1.8) { blocked = Math.min(blocked, fd - v.spec.len * 0.5); if (p === G.player) a.playerBlock = true; }
    }
    if (blocked < 99) want = Math.min(want, Math.max(0, (blocked - 2.5) * 1.1));
    a.speed = damp(a.speed, want, want < a.speed ? 4 : 1.2, dt);
    if (a.speed < 0.3 && blocked < 6) { a.waitT += dt; if (a.waitT > 2.5 && a.honkT <= 0) { a.honkT = frand(3, 6); G.audio.play('horn', { pos: v.pos, vol: 0.35 }); if (a.playerBlock) G.npcs.bark(v.pos, fpick(['Bouge de là !', 'Eh oh, la route !', 'Allez, avance !'])); } }
    else a.waitT = 0;
    a.honkT -= dt; a.playerBlock = false;
    const dir = to.normalize(); const hd = Math.atan2(dir.x, dir.z);
    v.heading = dampAngle(v.heading, hd, 6, dt);
    const step = Math.min(dist, a.speed * dt);
    v.pos.x += Math.sin(v.heading) * step; v.pos.z += Math.cos(v.heading) * step;
    v.vel.set(Math.sin(v.heading) * a.speed, 0, Math.cos(v.heading) * a.speed);
    v.pos.y = G.col.groundAt(v.pos.x, v.pos.z, v.pos.y + 0.8);
    v.wheelRot += a.speed * dt / v.wheelR; v.steerVis = clamp(angleDiff(v.heading, hd) * 2, -1, 1);
    v.brake = want < a.speed - 0.5 ? 1 : 0; v.throttle = 0;
    v.collideActors(dt);
  }
  // pilote "poursuite/fuite" sur grille (police, cibles scénarisées)
  driveTo(v, target, dt, o = {}) {
    const G = this.G; const sp = v.spec;
    const to = new THREE.Vector3(target.x - v.pos.x, 0, target.z - v.pos.z); const dist = to.length();
    let ang = angleDiff(v.heading, Math.atan2(to.x, to.z));
    // évitement : sondes avant
    const probe = (a, L) => { const h = v.heading + a; return G.col.raycast(v.pos.x, v.pos.y + 0.8, v.pos.z, v.pos.x + Math.sin(h) * L, v.pos.y + 0.8, v.pos.z + Math.cos(h) * L); };
    const L = clamp(v.speedAbs * 0.9, 8, 26);
    const c = probe(0, L), l = probe(0.45, L * 0.8), r = probe(-0.45, L * 0.8);
    if (c < 1) ang += (l > r ? 1 : -1) * (1 - c) * 1.6;
    v.steer = clamp(ang * 2.2, -1, 1);
    const want = o.speed ?? sp.vmax * 0.85;
    const slow = dist < (o.stopDist || 0) ? 0 : 1;
    v.throttle = slow && Math.abs(ang) < 1.6 ? (v.fwdSpeed < want ? 1 : 0) : 0;
    if (Math.abs(ang) > 2.2 && v.speedAbs < 6) v.throttle = -1, v.steer = -v.steer; // marche arrière pour se dégager
    v.brake = slow ? (Math.abs(ang) > 1 && v.speedAbs > 14 ? 0.6 : 0) : 1;
    v.handbrake = Math.abs(ang) > 1.1 && v.speedAbs > 12;
    // détection de blocage
    v.stuckT = (v.speedAbs < 1.5 && v.throttle !== 0) ? (v.stuckT || 0) + dt : 0;
    if (v.stuckT > 2) { v.reverseT = 1.2; v.stuckT = 0; }
    if (v.reverseT > 0) { v.reverseT -= dt; v.throttle = -1; v.steer = -v.steer; v.brake = 0; }
  }
  // ----- monter/descendre -----
  tryEnter(actor) {
    const G = this.G; let best = null, bd = 4.2;
    for (const v of this.list) { if (v.dead || v.locked) continue; const d = v.pos.distanceTo(actor.pos); if (d < bd && Math.abs(v.pos.y - actor.pos.y) < 2) { bd = d; best = v; } }
    if (!best) return false;
    this.enter(actor, best); return true;
  }
  enter(actor, v) {
    const G = this.G;
    if (v.driver && v.driver !== actor) {
      // car-jacking
      const d = v.driver; G.vehicles.exit(d, false);
      if (d.onCarjacked) d.onCarjacked(actor);
    } else if (v.npcDriver && actor === G.player) {
      // le conducteur invisible devient un PNJ éjecté
      const r = v.right; const n = G.npcs.spawnFromDriver(v, v.pos.clone().addScaledVector(r, -(v.spec.w * 0.5 + 0.6)));
      v.npcDriver = null; if (n) n.onCarjacked(actor);
      G.events.emit('carjack', { vehicle: v, by: actor, victim: n });
    }
    if (v.mode === 'kinematic') v.mode = 'dynamic';
    v.ai = null; v.patrol = false;
    v.driver = actor; actor.vehicle = v; actor.hidden = true; actor.root.visible = false; actor.vel.set(0, 0, 0);
    if (actor === G.player) { G.audio.play('door', { vol: 0.5 }); G.audio.engine(v); G.events.emit('enterVehicle', { vehicle: v }); if (v.spec.police) G.hud.toast('Voiture de police volée !'); }
  }
  exit(actor, force = false) {
    const v = actor.vehicle; if (!v) return;
    if (!force && v.speedAbs > 8) return;
    const r = v.right; const side = actor === this.G.player ? -1 : 1;
    let p = v.pos.clone().addScaledVector(r, side * (v.spec.w * 0.5 + 0.7));
    const h = this.G.col.groundAt(p.x, p.z, v.pos.y + 1.5); p.y = Math.max(h, v.pos.y);
    actor.pos.copy(p); actor.vehicle = null; actor.hidden = false; actor.root.visible = true; actor.yaw = v.heading;
    actor.vel.set(v.vel.x * 0.5, 0, v.vel.z * 0.5);
    v.driver = null; v.throttle = 0; v.steer = 0; v.brake = 0.4; v.handbrake = false;
    if (actor === this.G.player) { this.G.audio.play('door', { vol: 0.5 }); this.G.audio.engine(null); this.G.events.emit('exitVehicle', { vehicle: v }); }
  }
  playerDrive(dt) {
    const G = this.G, I = G.input, P = G.player, v = P.vehicle; if (!v) return;
    const can = G.state === 'play' && P.controlsEnabled;
    v.throttle = can ? (I.key('KeyW') || I.key('ArrowUp') ? 1 : 0) - (I.key('KeyS') || I.key('ArrowDown') ? 1 : 0) : 0;
    v.steer = can ? (I.key('KeyA') || I.key('ArrowLeft') ? 1 : 0) - (I.key('KeyD') || I.key('ArrowRight') ? 1 : 0) : 0;
    if (can && I.joy && I.joy.active) { v.throttle = Math.abs(I.joy.y) > 0.25 ? Math.sign(I.joy.y) * Math.min(1, Math.abs(I.joy.y) * 1.3) : 0; v.steer = -I.joy.x; }
    v.handbrake = can && I.key('Space'); v.brake = 0;
    if (v.throttle < 0 && v.fwdSpeed > 1) { v.brake = 1; }
    if (can && I.hit('KeyH')) { G.audio.play('horn', { vol: 0.6 }); G.events.emit('horn', { pos: v.pos.clone() }); }
    if (can && v.spec.police && I.hit('KeyQ')) v.siren = !v.siren;
    // l'Écho peut frapper depuis la portière
    if (can && I.click(0) && G.flags.standAwakened && (P.carPunchCD || 0) <= 0) {
      P.carPunchCD = 0.35; let hit = false;
      for (const o of this.list) { if (o === v || o.dead) continue; const d = o.pos.distanceTo(v.pos); if (d < v.spec.len * 0.5 + o.spec.len * 0.5 + 2.5) { o.damage(70 * G.stand.dmgMul, v.pos.clone().lerp(o.pos, 0.6), P); o.applyImpulse((o.pos.x - v.pos.x) * 0.6, (o.pos.z - v.pos.z) * 0.6, 0); o.lastAttacker = P; G.fx.spark(v.pos.clone().lerp(o.pos, 0.6).setY(v.pos.y + 1), 14); hit = true; } }
      G.fx.pop(hit ? 'VAI!' : 'VAI?', v.pos.clone().setY(v.pos.y + 2.2), 'pop vai', 0.6); if (hit) { G.audio.play('heavy', { vol: 0.6 }); G.rig.shake(0.15); }
    }
    P.carPunchCD = (P.carPunchCD || 0) - dt;
    if (can && I.hit('KeyF')) this.exit(P);
  }
  update(dt) {
    const G = this.G;
    this.updateLights(dt);
    // apparition/disparition de la circulation
    this.spawnT -= dt;
    const focus = G.player.vehicle ? G.player.vehicle.pos : G.player.pos;
    const inCity = Math.abs(focus.x) < 620 && focus.z > -620 && focus.z < 460 && !G.interiorActive;
    const traffic = this.list.filter((v) => v.ai && v.ai.kind === 'traffic').length;
    if (this.spawnT <= 0 && inCity && traffic < this.maxTraffic * (G.trafficDensity ?? 1) * (G.env.isNight ? 0.6 : 1)) { this.spawnT = 0.25; this.newTrafficCar(focus); }
    // voitures garées
    for (let k = 0; k < G.world.parkSpots.length; k++) {
      const s = G.world.parkSpots[k]; const d = Math.hypot(s.x - focus.x, s.z - focus.z);
      if (d < 140 && !this.parkedSpawned.has(k)) {
        this.parkedSpawned.add(k);
        const type = s.police ? 'police' : s.sports ? fpick(['sports', 'muscle', 'sports']) : fpick(['compact', 'sedan', 'sedan', 'van', 'muscle', 'compact']);
        const v = new Vehicle(G, type, { x: s.x, z: s.z, heading: s.yaw }); v.parkedIdx = k;
      }
    }
    for (let i = this.list.length - 1; i >= 0; i--) {
      const v = this.list[i];
      const d = Math.hypot(v.pos.x - focus.x, v.pos.z - focus.z);
      if (!v.persistent && v !== G.player.vehicle && !v.storyRef && (d > 270 || (v.dead && v.wreckT > 30 && d > 60))) {
        if (v.parkedIdx !== undefined) this.parkedSpawned.delete(v.parkedIdx);
        this.remove(v); continue;
      }
      if (v.ai && v.ai.kind === 'traffic' && v.mode === 'kinematic') this.driveTraffic(v, dt);
      else if (v.ai && v.ai.kind === 'traffic' && v.mode === 'dynamic') { v.throttle = 0; v.brake = 0.5; }
      if (v.controller) v.controller(v, dt);
      v.update(dt);
    }
    // collisions véhicule-véhicule
    for (let a = 0; a < this.list.length; a++) for (let b = a + 1; b < this.list.length; b++) {
      const A = this.list[a], B = this.list[b];
      const dx = B.pos.x - A.pos.x, dz = B.pos.z - A.pos.z; const R = (A.spec.len + B.spec.len) * 0.5;
      if (dx * dx + dz * dz > R * R || Math.abs(A.pos.y - B.pos.y) > 2) continue;
      this.collidePair(A, B);
    }
    this.playerDrive(dt);
  }
  collidePair(A, B) {
    // approximation : 2 cercles par véhicule
    const circles = (v) => { const f = v.fwd; const r = v.spec.w * 0.55; const o = Math.max(0, v.spec.len * 0.5 - r); return [[v.pos.x + f.x * o, v.pos.z + f.z * o, r], [v.pos.x - f.x * o, v.pos.z - f.z * o, r]]; };
    for (const [ax, az, ar] of circles(A)) for (const [bx, bz, br] of circles(B)) {
      let dx = bx - ax, dz = bz - az; const d = Math.hypot(dx, dz); const R = ar + br;
      if (d >= R || d < 1e-4) continue;
      dx /= d; dz /= d; const pen = R - d;
      const mA = A.mode === 'kinematic' ? 1e9 : A.spec.mass, mB = B.mode === 'kinematic' ? 1e9 : B.spec.mass;
      const rv = (B.vel.x - A.vel.x) * dx + (B.vel.z - A.vel.z) * dz;
      const impact = Math.abs(rv);
      if (impact > 3) { A.toDynamic(); B.toDynamic(); }
      const iA = A.mode === 'kinematic' ? 0 : 1 / mA, iB = B.mode === 'kinematic' ? 0 : 1 / mB; const sum = iA + iB || 1;
      A.pos.x -= dx * pen * iA / sum; A.pos.z -= dz * pen * iA / sum; B.pos.x += dx * pen * iB / sum; B.pos.z += dz * pen * iB / sum;
      if (rv < 0) {
        const j = -(1.3) * rv / sum;
        A.vel.x -= dx * j * iA; A.vel.z -= dz * j * iA; B.vel.x += dx * j * iB; B.vel.z += dz * j * iB;
        A.angVel += (Math.random() - 0.5) * impact * 0.1; B.angVel += (Math.random() - 0.5) * impact * 0.1;
        if (impact > 4) {
          const at = { x: (ax + bx) / 2, y: A.pos.y + 0.6, z: (az + bz) / 2 };
          A.damage(impact * impact * 0.7 * (mB === 1e9 ? 1 : mB / 1400), at, B.driver); B.damage(impact * impact * 0.7 * (mA === 1e9 ? 1 : mA / 1400), at, A.driver);
          this.G.fx.spark(new THREE.Vector3(at.x, at.y, at.z), Math.min(25, impact * 2));
          this.G.audio.play('crash', { pos: A.pos, vol: clamp(impact / 25, 0.2, 1) });
          if (A.driver === this.G.player || B.driver === this.G.player) { this.G.rig.shake(clamp(impact / 40, 0.05, 0.4)); this.G.events.emit('carCrash', { a: A, b: B, impact, byPlayer: true }); }
        }
      }
      return;
    }
  }
  clearTraffic() { for (const v of [...this.list]) if (!v.persistent && !v.storyRef && v !== this.G.player.vehicle) this.remove(v); this.parkedSpawned.clear(); }
}
