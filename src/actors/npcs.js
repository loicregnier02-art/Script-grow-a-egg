// PNJ : population dynamique, profils (citadin, touriste, joggeur, ouvrier, voyou, policier...), comportements
// selon l'heure, le lieu et les événements (fuite, appel police, curiosité, bagarre), mémoire de la réputation
// du joueur, dialogues d'ambiance et interactions directes.
import * as THREE from 'three';
import { Actor } from './actor.js';
import { SKINS, HAIRS, CLOTHES } from './humanoid.js';
import { strike, shoot, friendly } from './combat.js';
import { clamp, damp, dampAngle, angleDiff, frand, fpick, dist2 } from '../core/util.js';
import { districtAt, XS, ZS, terrainHeight } from '../world/layout.js';

const GUN_GEO = new THREE.BoxGeometry(0.05, 0.12, 0.22), GUN_MAT = new THREE.MeshStandardMaterial({ color: 0x111111, metalness: 0.8, roughness: 0.3 });
const FEM_NAMES = ['Giulia', 'Chiara', 'Sofia', 'Élodie', 'Camille', 'Francesca', 'Inès', 'Lucie', 'Aurora', 'Nadia', 'Bianca', 'Léa'];
const MAL_NAMES = ['Marco', 'Luca', 'Théo', 'Antoine', 'Paolo', 'Karim', 'Enzo', 'Hugo', 'Matteo', 'Samir', 'Rocco', 'Julien'];

export function randomLook(profile, female = Math.random() < 0.5) {
  const skin = fpick(SKINS), hair = fpick(HAIRS);
  const L = { skin, hair, female, shirt: fpick(CLOTHES), pants: fpick(['#2b2f3a', '#3a3328', '#1d1d22', '#4a5a6a', '#6b5a43', '#20304a']), shoes: fpick(['#1a1a1a', '#3a2412', '#e8e8e8', '#5a3a22']), height: frand(0.92, 1.06) * (female ? 0.95 : 1), build: frand(0.9, 1.18) };
  L.hairStyle = female ? fpick(['long', 'long', 'bun', 'braid', 'short']) : fpick(['short', 'short', 'slick', 'spiky', 'bald', 'short']);
  if (female && Math.random() < 0.35) L.skirt = fpick(['#7a2d4a', '#2d3a6a', '#1d1d22', '#c0503a']);
  switch (profile) {
    case 'business': L.shirt = fpick(['#1d2230', '#2a2a2e', '#3a3f4a']); L.pants = L.shirt; L.longSleeves = true; L.hairStyle = female ? 'bun' : 'slick'; if (!female && Math.random() < 0.3) L.hat = 'fedora'; break;
    case 'tourist': L.shirt = fpick(['#ff7a59', '#4fc3f7', '#ffd54f', '#81c784', '#f06292']); L.hat = Math.random() < 0.5 ? 'cap' : null; L.hatColor = fpick(['#e8e8e8', '#ff5a5a', '#2a6aff']); L.sleeves = false; break;
    case 'jogger': L.shirt = fpick(['#ff3d6a', '#1de9b6', '#ffea00', '#2979ff']); L.pants = '#1a1a1a'; L.sleeves = false; L.shoes = '#f4f4f4'; break;
    case 'worker': L.shirt = fpick(['#ff8f00', '#ffd600', '#ff6d00']); L.pants = '#2a3a5a'; L.hat = 'cap'; L.hatColor = '#ffd600'; L.longSleeves = true; break;
    case 'elder': L.hair = fpick(['#c9c9c9', '#e0e0e0', '#9a9a9a']); L.height *= 0.95; L.hairStyle = female ? 'bun' : fpick(['bald', 'short']); L.longSleeves = true; break;
    case 'thug': L.shirt = fpick(['#1b3a26', '#14281c', '#2a2a2a', '#0f2a18']); L.pants = '#151515'; L.hairStyle = fpick(['spiky', 'bald', 'short', 'slick']); L.accessory = Math.random() < 0.4 ? 'gold' : null; L.build = frand(1.05, 1.3); L.longSleeves = true; break;
    case 'enemy': L.shirt = fpick(['#2a1030', '#1a1a24', '#3a0f1a']); L.pants = '#101014'; L.longSleeves = true; L.hairStyle = fpick(['slick', 'bald', 'short']); L.build = frand(1.05, 1.3); L.accessory = 'gold'; break;
    case 'police': L.shirt = '#1a2a4f'; L.pants = '#121a30'; L.hat = 'police'; L.longSleeves = true; L.skirt = null; L.hairStyle = female ? 'bun' : 'short'; break;
    case 'beach': L.sleeves = false; L.shirt = fpick(['#ffffff', '#ff5a7a', '#5ad0ff', skin]); L.pants = fpick(['#ff5a5a', '#2a6aff', '#ffd54f']); L.skirt = null; break;
  }
  return L;
}

const LINES = {
  greetGood: ['Salut JoJo !', "C'est le héros de la Piazza !", 'Merci pour ce que tu fais, petit.', 'Tu as du style, toi.', 'Grazie, Jonas !', 'Respect, JoJo.'],
  greetNeutral: ['Bonjour.', 'Belle journée, non ?', 'Hmm ?', 'Ciao.', 'Pardon...', 'Il fait chaud aujourd\'hui.'],
  greetBad: ['C\'est lui... le fou de la ville.', 'Ne me fais pas de mal...', 'Dégage de mon chemin.', 'La police devrait t\'enfermer.', 'Ne le regarde pas dans les yeux...'],
  flee: ['Au secours !', 'Il est complètement fou !', 'Appelez la police !', 'Sauve qui peut !', 'Aaaah !', 'Mamma mia !'],
  pose: ['Quelle pose !', 'Je filme, je filme !', 'C\'est quoi ce style ?!', 'Trop classe !', 'Il se prend pour une statue ?', 'Bizarre... mais génial.'],
  bump: ['Eh, fais attention !', 'Ça va pas, non ?', 'Regarde où tu marches !', 'Oh ! Poli, s\'il te plaît.'],
  call: ['Allô, la police ? Vite !', 'Oui, il y a un fou ici !', 'Envoyez quelqu\'un, vite !'],
  thugTaunt: ['T\'es sur notre territoire.', 'Tu cherches les ennuis ?', 'Serpente règne ici.', 'Fais demi-tour, beau gosse.'],
  police: ['Police ! Arrêtez-vous !', 'Les mains en l\'air !', 'Plus un geste !', 'À terre !'],
  rain: ['Quelle pluie...', 'J\'ai oublié mon parapluie.', 'Vite, à l\'abri !'],
  night: ['Il est tard...', 'Fais attention la nuit, petit.', 'Rentre chez toi, JoJo.'],
  tips: ['On dit que la Galleria Specchio cache des choses étranges.', "Le vieux Jourdain ? Un homme bien. Dommage pour lui.", "Valcourt possède la moitié de la ville, et l'autre moitié a peur de lui.", 'Le café Bizzarro fait le meilleur espresso de Porto Fiamma.', "Les Docks Morriconi ? N'y va pas la nuit.", 'Des gens disent avoir vu des "fantômes" se battre sur les toits.', 'La Grande Roue offre la plus belle vue au coucher du soleil.', 'Le garage Tonino répare tout, même les miracles.'],
  ally: ['Je suis avec toi, JoJo !', 'On les aura !', 'Couvre-moi !'],
};

export class NPC extends Actor {
  constructor(G, o) {
    super(G, o);
    this.profile = o.profile || 'citizen'; this.brain = o.brain || 'civ';
    this.state = o.state || 'walk'; this.stateT = 0; this.thinkT = frand(0, 0.5);
    this.walkSpeed = o.walkSpeed || ({ jogger: 4.2, elder: 1.0, business: 1.6 }[this.profile] || frand(1.2, 1.6));
    this.runSpeed = o.runSpeed || 6.2;
    this.bravery = o.bravery ?? ({ thug: 0.9, police: 1, enemy: 1, worker: 0.5, elder: 0.1 }[this.profile] ?? frand(0.05, 0.5));
    this.curiosity = frand(0.1, 0.8); this.target = null; this.threat = null; this.goal = null;
    this.atkCD = frand(0.5, 1.5); this.weapon = o.weapon || null; this.range = this.weapon === 'gun' ? 13 : 1.4;
    this.dmg = o.dmg || (this.profile === 'thug' ? 8 : 7); this.slot = Math.random() * Math.PI * 2;
    this.displayName = o.displayName || (o.look?.female ? fpick(FEM_NAMES) : fpick(MAL_NAMES));
    this.talkable = o.talkable ?? (this.brain === 'civ'); this.story = !!o.story; this.persistent = !!o.persistent || this.story;
    this.barkT = frand(3, 10); this.loop = null; this.aggro = 0; this.calledPolice = false; this.dog = null;
    this.guardT = 0; this.blockChance = o.blockChance ?? (this.brain === 'hostile' ? 0.15 : 0);
    if (this.weapon === 'gun') { const g = new THREE.Mesh(GUN_GEO, GUN_MAT); g.position.set(0, -0.32, 0.08); this.model.rEl.add(g); }
    if (this.profile === 'tourist' || Math.random() < 0.15) this.hasPhone = true;
  }
  // ----------------- IA -----------------
  think(dt) {
    const G = this.G; const P = G.player;
    if (!this.alive) return;
    if (this.down > 0) return;
    this.stateT += dt; this.barkT -= dt;
    switch (this.brain) {
      case 'civ': return this.thinkCiv(dt);
      case 'hostile': return this.thinkHostile(dt);
      case 'police': return this.thinkPolice(dt);
      case 'ally': return this.thinkAlly(dt);
      case 'idle': return this.thinkIdle(dt);
      case 'follow': return this.thinkFollow(dt);
      case 'flee': this.state = 'flee'; this.threat ||= P; return this.thinkCiv(dt);
      default: if (this.customThink) return this.customThink(dt);
    }
  }
  move(dt, tx, tz, speed, stopDist = 0.4) {
    const dx = tx - this.pos.x, dz = tz - this.pos.z; const d = Math.hypot(dx, dz);
    if (d < stopDist) { this.physics(dt, 0, 0); return true; }
    let vx = dx / d * speed, vz = dz / d * speed;
    // séparation entre PNJ
    for (const o of this.G.actors) {
      if (o === this || !o.alive || o.vehicle) continue;
      const ox = this.pos.x - o.pos.x, oz = this.pos.z - o.pos.z; const od = ox * ox + oz * oz;
      if (od < 0.8 && od > 1e-4) { const k = (0.8 - od) * 3; vx += ox * k; vz += oz * k; }
    }
    this.yaw = dampAngle(this.yaw, Math.atan2(vx, vz), 8, dt);
    const before = this.pos.clone();
    this.physics(dt, vx, vz);
    // si bloqué contre un mur : contournement
    const moved = this.pos.distanceTo(before);
    if (moved < speed * dt * 0.25 && speed > 0.5) { this.blockedT = (this.blockedT || 0) + dt; if (this.blockedT > 0.6) { this.slideDir = this.slideDir || (Math.random() < 0.5 ? 1 : -1); const a = Math.atan2(dx, dz) + this.slideDir * 1.4; this.physics(dt, Math.sin(a) * speed, Math.cos(a) * speed); if (this.blockedT > 2.5) { this.blockedT = 0; this.slideDir = -this.slideDir; } } }
    else this.blockedT = 0;
    return false;
  }
  // circuit de trottoir autour d'un bloc
  initLoop() {
    const W = this.G.world; let best = null, bd = 1e9;
    for (const c of W.cellInfo) { const cx = Math.max(c.x0, Math.min(this.pos.x, c.x1)), cz = Math.max(c.z0, Math.min(this.pos.z, c.z1)); const d = dist2(cx, cz, this.pos.x, this.pos.z); if (d < bd) { bd = d; best = c; } }
    if (!best || bd > 900) { this.loop = null; return; }
    const m = 2.0; const c = best;
    this.loop = { c, pts: [[c.x0 + m, c.z0 + m], [c.x1 - m, c.z0 + m], [c.x1 - m, c.z1 - m], [c.x0 + m, c.z1 - m]], k: 0, dir: Math.random() < 0.5 ? 1 : -1 };
    let kb = 0, kd = 1e9; this.loop.pts.forEach((p, k) => { const d = dist2(p[0], p[1], this.pos.x, this.pos.z); if (d < kd) { kd = d; kb = k; } });
    this.loop.k = kb;
  }
  wanderTarget() {
    const d = districtAt(this.pos.x, this.pos.z);
    if (d === 'beach' || d === 'port' || d === 'forest' || d === 'mountain' || this.G.interiorActive) {
      for (let t = 0; t < 8; t++) { const x = this.pos.x + frand(-25, 25), z = this.pos.z + frand(-25, 25); if (terrainHeight(x, z) > -0.5 && districtAt(x, z) === d) return [x, z]; }
      return [this.pos.x, this.pos.z];
    }
    if (!this.loop) this.initLoop();
    if (!this.loop) return [this.pos.x + frand(-10, 10), this.pos.z + frand(-10, 10)];
    const L = this.loop; return L.pts[L.k];
  }
  thinkCiv(dt) {
    const G = this.G, P = G.player;
    const dP = this.dist(P);
    // réactions aux menaces
    if (this.state === 'flee') {
      const th = this.threat || P; const ax = this.pos.x - th.pos.x, az = this.pos.z - th.pos.z; const d = Math.hypot(ax, az) || 1;
      if (this.barkT < 0) { this.barkT = frand(3, 6); G.npcs.bark(this, fpick(LINES.flee)); }
      this.move(dt, this.pos.x + ax / d * 10, this.pos.z + az / d * 10, this.runSpeed);
      if (this.stateT > 9 && d > 35) { this.state = 'walk'; this.stateT = 0; this.loop = null; }
      return;
    }
    if (this.state === 'cower') { this.model.setPose('cower'); this.physics(dt, 0, 0); if (this.stateT > 5) { this.model.setPose(null); this.state = 'flee'; this.stateT = 0; } return; }
    if (this.state === 'call') {
      this.model.setPose('call'); this.physics(dt, 0, 0); this.faceTo(P.pos, dt, 4);
      if (this.stateT > 0.5 && this.barkT < 0) { this.barkT = 10; G.npcs.bark(this, fpick(LINES.call)); }
      if (this.stateT > 5) { this.model.setPose(null); G.police.report(this.crime || 1, this.pos); this.calledPolice = true; this.state = 'flee'; this.stateT = 0; }
      return;
    }
    if (this.state === 'watch') {
      this.model.setPose(this.hasPhone ? 'phone' : null); this.faceTo(P.pos, dt, 5); this.physics(dt, 0, 0);
      if (this.stateT > 0.6 && this.barkT < 0) { this.barkT = 99; if (Math.random() < 0.6) G.npcs.bark(this, fpick(LINES.pose)); }
      if (this.stateT > frand(3, 6)) { this.model.setPose(null); this.state = 'walk'; this.stateT = 0; if (Math.random() < 0.5) this.model.play('cheer', 1.2); }
      return;
    }
    if (this.state === 'fight') return this.thinkHostile(dt, true);
    if (this.state === 'sit') {
      this.model.setPose('sit'); this.physics(dt, 0, 0);
      if (this.bench) { this.pos.x = damp(this.pos.x, this.bench.x - Math.sin(this.bench.yaw) * 0.1, 8, dt); this.pos.z = damp(this.pos.z, this.bench.z - Math.cos(this.bench.yaw) * 0.1, 8, dt); this.yaw = this.bench.yaw; }
      if (this.stateT > this.sitDur) { this.model.setPose(null); if (this.bench) this.bench.taken = false; this.bench = null; this.state = 'walk'; this.stateT = 0; }
      return;
    }
    if (this.state === 'chat') {
      this.physics(dt, 0, 0); this.anim.talk = Math.sin(this.stateT * 0.8) > 0;
      if (this.partner) this.faceTo(this.partner.pos, dt, 4);
      if (this.stateT > this.chatDur || !this.partner || !this.partner.alive) { this.anim.talk = false; this.state = 'walk'; this.stateT = 0; this.partner = null; }
      return;
    }
    if (this.state === 'idle') {
      this.physics(dt, 0, 0); if (this.hasPhone && this.stateT < 3) this.model.setPose('phone'); else this.model.setPose(null);
      if (this.stateT > (this.idleDur || 4)) { this.model.setPose(null); this.state = 'walk'; this.stateT = 0; }
      return;
    }
    if (this.state === 'work') { this.model.setPose('work'); this.physics(dt, 0, 0); if (this.stateT > 12) { this.model.setPose(null); this.state = 'walk'; this.stateT = 0; } return; }
    // marche normale
    this.thinkT -= dt;
    if (this.thinkT <= 0) {
      this.thinkT = frand(0.6, 1.2);
      const r = Math.random();
      const rain = G.env.w.rain > 0.4;
      if (!rain && r < 0.04) {
        const bench = G.world.benchSpots.find((b) => !b.taken && dist2(b.x, b.z, this.pos.x, this.pos.z) < 100);
        if (bench) { this.goal = bench; }
      } else if (!rain && r < 0.07) {
        const o = G.npcs.list.find((n) => n !== this && n.alive && n.brain === 'civ' && n.state === 'walk' && this.dist(n) < 4);
        if (o) { this.state = o.state = 'chat'; this.stateT = o.stateT = 0; this.partner = o; o.partner = this; this.chatDur = o.chatDur = frand(6, 14); return; }
      } else if (r < 0.09) { this.state = 'idle'; this.stateT = 0; this.idleDur = frand(2, 6); return; }
      else if (this.profile === 'worker' && r < 0.15) { this.state = 'work'; this.stateT = 0; return; }
      // salut ou commentaire selon la réputation
      if (dP < 4 && this.barkT < 0 && P.alive && !P.vehicle) {
        this.barkT = frand(10, 20);
        const k = G.rep.karma; const fame = G.rep.fame;
        if (k < -30 && Math.random() < 0.6) { G.npcs.bark(this, fpick(LINES.greetBad)); if (this.bravery < 0.3 && k < -50) { this.state = 'flee'; this.threat = P; this.stateT = 0; } }
        else if (k > 25 && fame > 10) { G.npcs.bark(this, fpick(LINES.greetGood)); this.model.play('wave', 1.0); }
        else if (Math.random() < 0.4) G.npcs.bark(this, fpick(G.env.w.rain > 0.4 ? LINES.rain : G.env.isNight ? LINES.night : LINES.greetNeutral));
        if (this.brain === 'civ' && this.profile === 'thug' && G.rep.gangRel < 0 && Math.random() < 0.5) { G.npcs.bark(this, fpick(LINES.thugTaunt)); if (G.rep.gangRel < -30) this.provoke(P); }
      }
    }
    if (this.goal) {
      const b = this.goal; const arrived = this.move(dt, b.x + Math.sin(b.yaw) * 0.6, b.z + Math.cos(b.yaw) * 0.6, this.walkSpeed, 0.5);
      if (arrived) { if (!b.taken) { b.taken = true; this.bench = b; this.state = 'sit'; this.stateT = 0; this.sitDur = frand(10, 30); } this.goal = null; }
      return;
    }
    const [tx, tz] = this.wanderTarget();
    const sp = this.walkSpeed * (G.env.w.rain > 0.4 && !this.o.look?.umbrella ? 1.6 : 1);
    if (this.move(dt, tx, tz, sp, 1.0)) {
      if (this.loop) {
        const L = this.loop;
        // traverser vers un bloc voisin de temps en temps
        if (Math.random() < 0.25) { const p = L.pts[L.k]; const cx = (L.c.x0 + L.c.x1) / 2, cz = (L.c.z0 + L.c.z1) / 2; const ox = Math.sign(p[0] - cx), oz = Math.sign(p[1] - cz); const dx = Math.random() < 0.5 ? ox * 22 : 0, dz = dx ? 0 : oz * 22; this.pos.x += 0; this.crossTo = [p[0] + dx, p[1] + dz]; }
        L.k = (L.k + L.dir + 4) % 4;
      } else this.thinkT = 0;
    }
    if (this.crossTo) {
      // attendre que la voie soit libre
      const safe = !G.vehicles.list.some((v) => v.speedAbs > 2 && dist2(v.pos.x, v.pos.z, this.pos.x, this.pos.z) < 300);
      if (safe) { const [cx, cz] = this.crossTo; if (this.move(dt, cx, cz, this.walkSpeed * 1.2, 1.0)) { this.crossTo = null; this.loop = null; } }
      else this.physics(dt, 0, 0);
    }
  }
  provoke(by) {
    if (this.brain !== 'civ' && this.brain !== 'flee') return;
    if (this.bravery > 0.6 || this.profile === 'thug') { this.state = 'fight'; this.target = by; this.stateT = 0; this.model.setPose(null); }
    else if (this.bravery > 0.35 && Math.random() < 0.5) { this.state = 'fight'; this.target = by; this.stateT = 0; }
    else { this.state = Math.random() < 0.3 ? 'cower' : 'flee'; this.threat = by; this.stateT = 0; }
  }
  // perception des événements
  perceive(ev, data) {
    if (!this.alive || this.story && this.brain !== 'civ') return;
    const G = this.G; const P = G.player;
    if (this.brain !== 'civ') return;
    const d = Math.hypot(this.pos.x - data.pos.x, this.pos.z - data.pos.z);
    if (ev === 'violence' || ev === 'gunshot' || ev === 'explosion') {
      if (d > (ev === 'violence' ? 22 : 45)) return;
      if (this.state === 'fight' || this.state === 'call') return;
      const culprit = data.culprit;
      if (culprit === P && data.crime && !this.calledPolice && this.bravery > 0.2 && d > 6 && Math.random() < 0.5) { this.state = 'call'; this.stateT = 0; this.crime = data.crime; return; }
      if (d < 4 && this.bravery < 0.2) { this.state = 'cower'; this.stateT = 0; this.threat = culprit; return; }
      this.state = 'flee'; this.stateT = 0; this.threat = culprit || { pos: data.pos };
      if (this.bench) { this.bench.taken = false; this.bench = null; this.model.setPose(null); }
    } else if (ev === 'pose') {
      if (d < 18 && this.state === 'walk' && Math.random() < this.curiosity) { this.state = 'watch'; this.stateT = 0; this.barkT = frand(0, 1); }
    } else if (ev === 'horn') {
      if (d < 8 && this.state === 'walk' && Math.random() < 0.5) { this.state = 'flee'; this.threat = { pos: data.pos }; this.stateT = 6; }
    }
  }
  thinkHostile(dt, civFight = false) {
    const G = this.G; const P = G.player;
    let t = this.target;
    if (!t || !t.alive || t.disposed) {
      // cible la plus proche hostile
      let best = null, bd = this.aggroRange || 40;
      for (const a of G.actors) { if (a === this || !a.alive || friendly(this, a) || a.team === 'civ' || a.hidden) continue; const d = this.dist(a); if (d < bd) { bd = d; best = a; } }
      t = this.target = best || (civFight ? null : P.alive ? P : null);
      if (!t) { if (civFight) { this.state = 'walk'; } this.physics(dt, 0, 0); return; }
    }
    const tp = t.vehicle ? t.vehicle.pos : t.pos;
    const d = Math.hypot(tp.x - this.pos.x, tp.z - this.pos.z);
    this.atkCD -= dt; this.guardT -= dt;
    if (civFight && (d > 30 || this.stateT > 25)) { this.state = 'walk'; this.target = null; return; }
    if (this.guardT > 0) { this.model.setPose('guard'); this.faceTo(tp, dt, 10); this.physics(dt, 0, 0); return; }
    this.model.setPose(this.weapon === 'gun' && d < 18 ? 'aim' : null);
    if (this.weapon === 'gun') {
      // garder la distance, se décaler, tirer
      const want = 9; let mx = 0, mz = 0;
      const ax = (tp.x - this.pos.x) / (d || 1), az = (tp.z - this.pos.z) / (d || 1);
      if (d > want + 4) { mx = ax; mz = az; } else if (d < want - 3) { mx = -ax; mz = -az; }
      const s = Math.sin(this.stateT * 0.7 + this.slot) > 0 ? 1 : -1; mx += -az * s * 0.6; mz += ax * s * 0.6;
      this.yaw = dampAngle(this.yaw, Math.atan2(ax, az), 10, dt);
      this.physics(dt, mx * 3.6, mz * 3.6);
      if (this.atkCD <= 0 && d < 28 && G.col.lineOfSight(this.eye, t.vehicle ? t.vehicle.pos.clone().setY(t.vehicle.pos.y + 1) : t.eye)) {
        this.atkCD = frand(0.9, 1.8) * (this.fireRateMul || 1);
        this.model.play('shoot', 0.25);
        shoot(G, this, t.vehicle ? t.vehicle.pos.clone().setY(t.vehicle.pos.y + 1) : t, { dmg: this.dmg, spread: 0.05 + d * 0.004 });
      }
      return;
    }
    // corps à corps avec placement en cercle autour de la cible
    const ring = 1.35; const sa = this.slot + G.time * 0.15;
    const gx = tp.x + Math.sin(sa) * ring, gz = tp.z + Math.cos(sa) * ring;
    if (d > 2.2) this.move(dt, d > 5 ? tp.x : gx, d > 5 ? tp.z : gz, this.runSpeed * (this.speedMul || 1), 0.3);
    else {
      this.faceTo(tp, dt, 12); this.physics(dt, 0, 0);
      if (this.atkCD <= 0 && !t.vehicle) {
        this.atkCD = frand(0.9, 1.6) * (this.atkRateMul || 1);
        const name = fpick(['punchR', 'punchL', 'punchR', 'kick']);
        this.model.play(name, 0.35);
        setTimeout(() => { if (!this.alive || this.down > 0) return; const n = strike(G, this, { range: 1.7, arc: 0.4, dmg: this.dmg * (name === 'kick' ? 1.4 : 1), knock: name === 'kick' ? 5 : 2, stun: 0.25, kind: 'melee', vehicles: false }); if (n) G.audio.play('punch', { pos: this.pos, vol: 0.4 }); }, 160);
      }
    }
  }
  thinkPolice(dt) {
    const G = this.G; const P = G.player;
    if (G.police.heat > 0 && P.alive) {
      if (this.barkT < 0) { this.barkT = frand(4, 8); G.npcs.bark(this, fpick(LINES.police)); }
      this.weapon = G.police.heat >= 2 ? 'gun' : null; this.target = P;
      return this.thinkHostile(dt);
    }
    this.model.setPose(null); this.target = null;
    if (this.patrolCar) { this.physics(dt, 0, 0); return; }
    return this.thinkCiv(dt);
  }
  thinkAlly(dt) {
    const G = this.G; const P = G.player;
    // ennemi proche ?
    let best = null, bd = 18;
    for (const a of G.actors) { if (!a.alive || a.hidden || friendly(this, a) || a.team === 'civ' || (a.team === 'police' && G.police.heat === 0)) continue; const d = this.dist(a); if (d < bd) { bd = d; best = a; } }
    if (best) { this.target = best; if (this.barkT < 0) { this.barkT = frand(6, 12); G.npcs.bark(this, fpick(this.allyLines || LINES.ally)); } return this.thinkHostile(dt); }
    this.model.setPose(null);
    const fp = P.vehicle ? P.vehicle.pos : P.pos; const d = this.dist({ pos: fp });
    if (d > 60 && !P.vehicle) { this.pos.set(fp.x - 2, fp.y, fp.z - 2); }
    const side = this.slot;
    if (d > 3.2) this.move(dt, fp.x + Math.sin(side) * 2, fp.z + Math.cos(side) * 2, d > 8 ? this.runSpeed : 4.2, 0.6);
    else { this.physics(dt, 0, 0); this.faceTo(fp, dt, 3); }
  }
  thinkIdle(dt) { this.physics(dt, 0, 0); if (this.lookAtPlayer && this.dist(this.G.player) < 8) this.faceTo(this.G.player.pos, dt, 3); }
  thinkFollow(dt) {
    const tgt = this.followTarget || this.G.player; const p = tgt.pos; const d = this.dist(tgt);
    if (d > (this.followDist || 2.5)) this.move(dt, p.x, p.z, d > 7 ? this.runSpeed : 3.6, 0.6); else { this.physics(dt, 0, 0); this.faceTo(p, dt, 4); }
  }
  goTo(x, z, speed) { this.brain = 'goto'; this.goal = { x, z }; this.gotoSpeed = speed || this.walkSpeed; this.arrived = false;
    this.customThink = (dt) => { if (this.move(dt, this.goal.x, this.goal.z, this.gotoSpeed, 0.6)) this.arrived = true; }; this.brain = 'custom'; }
  onCarjacked(by) {
    const G = this.G; this.brain = 'civ';
    if ((this.bravery > 0.7 || this.profile === 'thug') && Math.random() < 0.7) { this.state = 'fight'; this.target = by; G.npcs.bark(this, fpick(['Hé ! Ma voiture !', 'Rends-moi ça, voleur !', 'Tu vas le regretter !'])); }
    else { this.state = 'flee'; this.threat = by; G.npcs.bark(this, fpick(['Prends-la, prends-la !', 'Ne me fais pas de mal !', 'Au voleur !'])); }
    this.stateT = 0;
  }
  update(dt) {
    if (this.vehicle) return;
    this.think(dt);
    this.sync(dt);
  }
}

export class NPCs {
  constructor(G) {
    this.G = G; this.list = []; this.spawnT = 0; this.enabled = true;
    this.maxPop = [14, 22, 30, 38][G.settings.quality];
    G.events.on('hit', (e) => this.onHit(e));
    G.events.on('death', (e) => this.onDeath(e));
    G.events.on('gunshot', (e) => this.broadcast('gunshot', { pos: e.pos, culprit: e.by }));
    G.events.on('explosion', (e) => this.broadcast('explosion', { pos: e.pos }));
    G.events.on('pose', (e) => this.broadcast('pose', e));
    G.events.on('horn', (e) => this.broadcast('horn', e));
    G.events.on('runOver', (e) => this.broadcast('violence', { pos: e.actor.pos, culprit: e.driver, crime: e.driver === G.player ? 1 : 0 }));
  }
  broadcast(ev, data) { for (const n of this.list) n.perceive(ev, data); }
  onHit(e) {
    const G = this.G; const t = e.target;
    if (e.from === G.player && t instanceof NPC) {
      if (t.brain === 'civ') { t.provoke(G.player); this.broadcast('violence', { pos: t.pos, culprit: G.player, crime: 1 }); }
    }
    if (t instanceof NPC && e.from && t.brain === 'civ' && e.from !== G.player && t.state !== 'fight') { t.provoke(e.from); }
  }
  onDeath(e) { const a = e.actor; this.broadcast('violence', { pos: a.pos, culprit: e.from, crime: e.from === this.G.player ? 2 : 0 }); }
  spawn(o) {
    const look = o.look || randomLook(o.profile || 'citizen', o.female);
    const n = new NPC(this.G, { ...o, look });
    this.list.push(n); return n;
  }
  remove(n) { const i = this.list.indexOf(n); if (i >= 0) this.list.splice(i, 1); n.dispose(); }
  makeDriverProfile(type) { return { profile: type === 'police' ? 'police' : type === 'taxi' ? 'citizen' : Math.random() < 0.15 ? 'thug' : fpick(['citizen', 'business', 'citizen', 'worker', 'elder']), female: Math.random() < 0.45 }; }
  spawnFromDriver(v, pos) {
    const p = v.npcDriver; if (!p) return null;
    const n = this.spawn({ profile: p.profile, female: p.female, x: pos.x, y: v.pos.y, z: pos.z, brain: p.profile === 'police' ? 'police' : 'civ', team: p.profile === 'police' ? 'police' : 'civ', weapon: p.profile === 'police' ? 'gun' : null });
    return n;
  }
  bark(who, text) {
    const pos = who.pos ? who.pos.clone().setY(who.pos.y + (who.height || 1.8) + 0.45) : who.clone().setY(2.5);
    if (pos.distanceTo(this.G.camera.position) > 30) return;
    this.G.fx.pop(text, pos, 'bark', 2.4, 1);
  }
  interact(n) {
    const G = this.G; const rep = G.rep;
    if (n.onTalk) { n.onTalk(); return; }
    if (n.state === 'flee' || n.state === 'cower') { this.bark(n, fpick(LINES.flee)); return; }
    n.faceTo(G.player.pos); n.state = 'idle'; n.stateT = 0; n.idleDur = 8;
    const opts = [
      { id: 'hi', text: 'Saluer' },
      { id: 'tip', text: 'Demander des nouvelles' },
      { id: 'give', text: 'Donner 20 €', disabled: rep.money < 20 },
      { id: 'scare', text: 'Intimider' },
    ];
    if (n.profile === 'thug') opts.push({ id: 'fight', text: 'Provoquer' });
    G.hud.quickMenu(`${n.displayName}`, opts, (id) => {
      if (id === 'hi') { this.bark(n, fpick(rep.karma > 25 ? LINES.greetGood : rep.karma < -30 ? LINES.greetBad : LINES.greetNeutral)); n.model.play('wave', 1); this.bark(G.player, fpick(['Salut !', 'Bonne journée !', 'Ciao !'])); rep.addFame(0.2); }
      if (id === 'tip') { G.hud.subtitle(n.displayName, fpick(LINES.tips), 5); }
      if (id === 'give') { rep.money -= 20; rep.addKarma(2, 'Générosité'); this.bark(n, fpick(['Oh, merci infiniment !', 'Que Dieu te bénisse, petit.', 'Grazie mille !'])); n.model.play('cheer', 1); }
      if (id === 'scare') {
        G.player.model.play('stomp', 0.4); rep.addKarma(-2, 'Intimidation');
        if (n.bravery > 0.75) { this.bark(n, 'Tu crois me faire peur ?'); n.provoke(G.player); }
        else { this.bark(n, fpick(['Pitié ! Prends ça !', 'D-d\'accord, d\'accord !'])); const m = Math.floor(frand(5, 40)); rep.money += m; G.hud.toast(`+${m} €`); n.state = 'flee'; n.threat = G.player; n.stateT = 0; }
      }
      if (id === 'fight') { this.bark(n, fpick(LINES.thugTaunt)); n.provoke(G.player); rep.addGang(-3); }
    });
  }
  update(dt) {
    const G = this.G; const P = G.player;
    const focus = P.vehicle ? P.vehicle.pos : P.pos;
    // population dynamique
    this.spawnT -= dt;
    const ambient = this.list.filter((n) => !n.persistent).length;
    const night = G.env.nightFactor, rain = G.env.w.rain;
    const target = Math.floor(this.maxPop * (1 - night * 0.45) * (1 - rain * 0.4) * (G.populationDensity ?? 1));
    if (this.enabled && !G.interiorActive && this.spawnT <= 0 && ambient < target) { this.spawnT = 0.15; this.spawnAmbient(focus); }
    for (let i = this.list.length - 1; i >= 0; i--) {
      const n = this.list[i];
      const d = Math.hypot(n.pos.x - focus.x, n.pos.z - focus.z);
      if (!n.persistent && (d > 150 || (!n.alive && n.deadT > 25 && d > 25))) { this.remove(n); continue; }
      if (n.vehicle) continue;
      const near = d < 38; if (n._shadow !== near) { n._shadow = near; n.root.traverse((o) => { if (o.isMesh && !o.userData.outline) o.castShadow = near; }); }
      n.culled = d > 125;
      // IA allégée au loin
      if (d > 80 && !n.persistent) { n.thinkT -= dt; if (n.thinkT > 0) { n.sync(dt * 0); continue; } n.thinkT = 0.3; }
      n.update(dt);
    }
  }
  spawnAmbient(focus) {
    const G = this.G; const cam = G.rig.forward;
    for (let tries = 0; tries < 10; tries++) {
      const a = Math.random() * Math.PI * 2; const r = frand(40, 110);
      const x = focus.x + Math.cos(a) * r, z = focus.z + Math.sin(a) * r;
      // de préférence hors champ
      if ((x - focus.x) * cam.x + (z - focus.z) * cam.z > r * 0.6 && tries < 6) continue;
      const dist = districtAt(x, z);
      let px = x, pz = z;
      if (['downtown', 'commercial', 'residential', 'industrial', 'outskirts'].includes(dist) || (dist === 'beach' && z < 405)) {
        // projeter sur le trottoir le plus proche
        const c = G.world.cellInfo.find((c) => x >= c.x0 - 7 && x <= c.x1 + 7 && z >= c.z0 - 7 && z <= c.z1 + 7);
        if (!c) continue;
        const side = Math.floor(Math.random() * 4);
        if (side === 0) { px = clamp(x, c.x0 + 2, c.x1 - 2); pz = c.z0 + 2; } else if (side === 1) { px = clamp(x, c.x0 + 2, c.x1 - 2); pz = c.z1 - 2; }
        else if (side === 2) { px = c.x0 + 2; pz = clamp(z, c.z0 + 2, c.z1 - 2); } else { px = c.x1 - 2; pz = clamp(z, c.z0 + 2, c.z1 - 2); }
      } else if (dist === 'beach' || dist === 'port') { if (terrainHeight(x, z) < -0.3) continue; }
      else if (Math.random() < 0.8) continue;
      const night = G.env.isNight;
      let profile = 'citizen';
      const r2 = Math.random();
      if (dist === 'downtown') profile = r2 < 0.35 ? 'business' : r2 < 0.55 ? 'tourist' : r2 < 0.62 ? 'jogger' : r2 < 0.7 ? 'elder' : 'citizen';
      else if (dist === 'commercial') profile = r2 < 0.2 ? 'tourist' : r2 < 0.3 ? 'elder' : r2 < 0.38 ? 'thug' : 'citizen';
      else if (dist === 'residential') profile = r2 < 0.2 ? 'elder' : r2 < 0.32 ? 'jogger' : 'citizen';
      else if (dist === 'industrial' || dist === 'port') profile = r2 < 0.55 ? 'worker' : r2 < 0.7 ? 'thug' : 'citizen';
      else if (dist === 'beach') profile = r2 < 0.45 ? 'beach' : r2 < 0.65 ? 'tourist' : r2 < 0.75 ? 'jogger' : 'citizen';
      if (night && Math.random() < 0.3) profile = 'thug';
      if (Math.random() < 0.05) profile = 'police';
      const look = randomLook(profile);
      if (G.env.w.rain > 0.4 && Math.random() < 0.6 && profile !== 'police') look.umbrella = fpick(['#c0392b', '#2c3e50', '#16a085', '#8e44ad', '#f39c12']);
      const n = this.spawn({ profile, look, x: px, z: pz, y: G.col.groundAt(px, pz), brain: profile === 'police' ? 'police' : 'civ', team: profile === 'police' ? 'police' : profile === 'thug' ? 'gang' : 'civ', weapon: profile === 'police' ? 'gun' : (profile === 'thug' && Math.random() < 0.25 ? 'gun' : null), hp: profile === 'thug' ? 90 : 70 });
      if (profile === 'thug') n.talkable = true;
      return n;
    }
  }
  clearAmbient() { for (const n of [...this.list]) if (!n.persistent) this.remove(n); }
}
