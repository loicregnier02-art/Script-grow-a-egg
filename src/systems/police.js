// Recherche policière (étoiles) : témoins, signalements, patrouilles, poursuites en voiture, renforts, évasion.
import * as THREE from 'three';
import { frand, fpick, clamp } from '../core/util.js';
import { randomLook } from '../actors/npcs.js';

export class Police {
  constructor(G) {
    this.G = G; this.heat = 0; this.lastSeen = new THREE.Vector3(); this.evadeT = 0; this.searching = false;
    this.cops = []; this.cars = []; this.spawnT = 0; this.suppressed = false;
    G.events.on('hit', (e) => this.onHit(e));
    G.events.on('death', (e) => this.onDeath(e));
    G.events.on('carjack', (e) => { if (e.by === G.player && this.copSees(G.player.pos, 40)) this.report(1, G.player.pos); });
    G.events.on('runOver', (e) => { if (e.driver === G.player && e.actor.team === 'police') this.report(2, e.actor.pos); else if (e.driver === G.player && this.copSees(e.actor.pos, 40)) this.report(1, e.actor.pos); });
    G.events.on('vehicleAttacked', (e) => { if (e.vehicle.spec.police) this.report(2, e.vehicle.pos); });
  }
  copSees(pos, range = 35) {
    const G = this.G;
    for (const a of G.actors) { if (a.team !== 'police' || !a.alive || a.vehicle) continue; if (a.pos.distanceTo(pos) < range && G.col.lineOfSight(a.eye, pos.clone().setY(pos.y + 1.2))) return true; }
    for (const v of G.vehicles.list) { if (v.spec.police && !v.dead && (v.driver || v.npcDriver) && v.pos.distanceTo(pos) < range * 1.2) return true; }
    return false;
  }
  onHit(e) {
    const G = this.G; if (e.from !== G.player || this.suppressed) return;
    const t = e.target;
    if (t.team === 'police') this.report(Math.max(2, this.heat), t.pos);
    else if (t.team === 'civ') {
      if (G.time - (this.lastAssault || -99) > 4) { this.lastAssault = G.time; G.rep.addKarma(-2, 'Agression d\'un passant'); }
      if (this.copSees(t.pos)) this.report(1, t.pos);
    }
  }
  onDeath(e) {
    const G = this.G; if (e.from !== G.player || this.suppressed) return;
    const a = e.actor;
    if (a.team === 'police') { this.report(Math.min(5, Math.max(3, this.heat + 1)), a.pos); G.rep.stats.copKills++; G.rep.addKarma(-12, 'Policier abattu'); }
    else if (a.team === 'civ') { G.rep.stats.civKills++; G.rep.addKarma(-8, 'Innocent tué'); if (this.copSees(a.pos, 45)) this.report(2, a.pos); }
  }
  report(level, pos) {
    const G = this.G; if (this.suppressed || !G.player.alive) return;
    level = clamp(level, 1, 5);
    if (level > this.heat) { this.heat = level; G.hud.toast(level >= 3 ? 'La police lance une traque !' : 'Vous êtes recherché !', 'warn'); G.audio.play('alert', { vol: 0.5 }); }
    this.lastSeen.copy(G.player.pos); this.evadeT = 0; this.searching = false;
  }
  clear(silent = false) {
    if (this.heat > 0 && !silent) this.G.hud.toast('Vous avez semé la police.', 'good');
    this.heat = 0; this.searching = false;
    for (const c of this.cops) if (c.alive) { c.brain = 'civ'; c.state = 'walk'; c.target = null; c.persistent = false; }
    for (const v of this.cars) { v.controller = null; v.siren = false; v.storyRef = false; v.throttle = 0; v.brake = 1; }
    this.cops = []; this.cars = [];
  }
  update(dt) {
    const G = this.G; const P = G.player;
    if (this.heat <= 0) return;
    if (!P.alive) { this.clear(true); return; }
    const pp = P.vehicle ? P.vehicle.pos : P.pos;
    // vue directe ?
    const seen = this.copSees(pp, 70 + this.heat * 10);
    if (seen) { this.lastSeen.copy(pp); this.evadeT = 0; this.searching = false; }
    else {
      this.evadeT += dt * (G.flags.garnierPuppet ? 2 : 1); this.searching = this.evadeT > 2;
      if (this.evadeT > 8 + this.heat * 4) { this.clear(); return; }
    }
    // renforts
    this.cops = this.cops.filter((c) => !c.disposed && c.alive);
    this.cars = this.cars.filter((v) => !v.disposed && !v.dead);
    this.spawnT -= dt;
    const wantCops = Math.min(8, this.heat * 2), wantCars = this.heat >= 2 ? Math.min(4, this.heat - 1) : 0;
    if (this.spawnT <= 0 && !G.interiorActive) {
      this.spawnT = 3.5;
      if (this.cars.length < wantCars) this.spawnCar(pp);
      else if (this.cops.length < wantCops) this.spawnCop(pp);
    }
  }
  spawnCop(near, at) {
    const G = this.G;
    for (let k = 0; k < 8; k++) {
      const a = Math.random() * Math.PI * 2, r = frand(35, 60);
      const p = at || new THREE.Vector3(near.x + Math.cos(a) * r, 0, near.z + Math.sin(a) * r);
      p.y = G.col.groundAt(p.x, p.z);
      if (!at && G.col.groundAt(p.x, p.z, 1) > 0.5) continue; // pas dans un bâtiment
      const swat = this.heat >= 4;
      const look = randomLook('police'); if (swat) { look.shirt = '#1a1a1a'; look.pants = '#1a1a1a'; look.hat = 'cap'; look.hatColor = '#111'; }
      const c = G.npcs.spawn({ profile: 'police', look, x: p.x, y: p.y, z: p.z, brain: 'police', team: 'police', weapon: this.heat >= 2 ? 'gun' : null, hp: swat ? 160 : 100, dmg: swat ? 11 : 8, persistent: true });
      c.runSpeed = 6.6; this.cops.push(c); return c;
    }
  }
  spawnCar(near) {
    const G = this.G;
    // apparition sur une route derrière le joueur
    const { XS, ZS } = G.layout;
    let best = null, bd = 1e9;
    for (let t = 0; t < 30; t++) {
      const x = XS[Math.floor(Math.random() * XS.length)], z = ZS[Math.floor(Math.random() * ZS.length)];
      const d = Math.hypot(x - near.x, z - near.z); if (d < 70 || d > 160) continue;
      if (Math.abs(d - 100) < bd) { bd = Math.abs(d - 100); best = new THREE.Vector3(x, 0, z); }
    }
    if (!best) return;
    const v = G.vehicles.spawn(this.heat >= 4 ? 'van' : 'police', { x: best.x, z: best.z, heading: Math.atan2(near.x - best.x, near.z - best.z) });
    if (this.heat >= 4) { v.bodyMat.color.set(0x15181e); v.spec = { ...v.spec, police: true }; }
    v.siren = true; v.storyRef = true; v.copCrew = 2;
    v.controller = (veh, dt) => {
      const P = G.player; const tp = P.vehicle ? P.vehicle.pos : P.pos;
      const d = veh.pos.distanceTo(tp);
      if (!P.vehicle && d < 14 && veh.copCrew > 0) {
        veh.throttle = 0; veh.brake = 1;
        if (veh.speedAbs < 2) { // les agents sortent
          for (let k = 0; k < veh.copCrew; k++) this.spawnCop(tp, veh.pos.clone().addScaledVector(veh.right, k ? 1.6 : -1.6));
          veh.copCrew = 0; veh.controller = null; veh.siren = true;
        }
        return;
      }
      G.vehicles.driveTo(veh, P.vehicle ? tp.clone().addScaledVector(P.vehicle.vel, 0.4) : tp, dt, { speed: veh.spec.vmax * 0.9 });
    };
    this.cars.push(v);
    G.audio.play('siren', { pos: v.pos, vol: 0.4 });
  }
}
