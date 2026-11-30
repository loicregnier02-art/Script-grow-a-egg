// Événements aléatoires du monde ouvert : vols à l'arraché, bagarres de rue, Échos sauvages, artistes de rue.
// Chacun réagit à ce que fait (ou ne fait pas) le joueur, avec des conséquences sur la réputation.
import * as THREE from 'three';
import { frand, fpick } from '../core/util.js';

export class WorldEvents {
  constructor(G) { this.G = G; this.t = 60; this.active = null; }
  update(dt) {
    const G = this.G;
    if (G.story.active || G.interiorActive || G.police.heat > 0 || G.state !== 'play') return;
    if (this.active) { if (this.active.update(dt)) this.active = null; return; }
    this.t -= dt; if (this.t > 0) return;
    this.t = frand(70, 130);
    const P = G.player; if (P.vehicle && P.vehicle.speedAbs > 20) return;
    const base = P.pos; const a = frand(0, Math.PI * 2);
    const c = G.world.cellInfo.find((c) => { const x = base.x + Math.cos(a) * 30, z = base.z + Math.sin(a) * 30; return x > c.x0 - 6 && x < c.x1 + 6 && z > c.z0 - 6 && z < c.z1 + 6; });
    if (!c) return;
    const pos = new THREE.Vector3(c.x0 + 2, 0.14, (c.z0 + c.z1) / 2);
    const kinds = ['mugging', 'brawl', 'busker']; if (G.flags.standAwakened && G.story.chapter >= 3) kinds.push('rogue', 'rogue');
    const k = fpick(kinds);
    this.active = this[k](pos);
  }
  mugging(pos) {
    const G = this.G; const victim = G.npcs.spawn({ profile: 'elder', x: pos.x, z: pos.z + 1, brain: 'idle', persistent: true });
    const thief = G.npcs.spawn({ profile: 'thug', x: pos.x + 1, z: pos.z, brain: 'idle', team: 'gang', persistent: true, hp: 60 });
    victim.model.setPose('cower'); G.npcs.bark(victim, 'Au voleur ! Mon sac !'); G.hud.toast('Un vol à l\'arraché a lieu près de toi !', 'info');
    let t = 0, fled = false; G.hud.markers.push({ pos: thief.pos, color: '#ff3b3b', label: '!' }); const mk = G.hud.markers[G.hud.markers.length - 1];
    thief.brain = 'custom'; thief.customThink = (dt) => { const away = thief.pos.clone().sub(victim.pos).setY(0).normalize(); thief.move(dt, thief.pos.x + away.x * 10 + 0.01, thief.pos.z + away.z * 10, 5.2); };
    return { update: (dt) => {
      t += dt; mk.pos = thief.pos;
      if (!thief.alive || thief.down > 0) {
        if (!fled) { fled = true; victim.model.setPose(null); G.npcs.bark(victim, 'Merci, jeune homme ! Prends ça, tu le mérites.'); G.rep.money += 40; G.rep.addKarma(4, 'Voleur arrêté'); G.rep.addFame(2); G.audio.play('cash', { vol: 0.5 }); this.end(victim, thief, mk); }
        return true;
      }
      if (t > 40 || thief.dist(G.player) > 90) { G.hud.toast('Le voleur s\'est enfui.', ''); this.end(victim, thief, mk); return true; }
    } };
  }
  brawl(pos) {
    const G = this.G; const a = G.npcs.spawn({ profile: 'thug', x: pos.x, z: pos.z, brain: 'civ', team: 'gang', persistent: true }); const b = G.npcs.spawn({ profile: 'citizen', x: pos.x + 1.5, z: pos.z, brain: 'civ', team: 'civ', persistent: true, bravery: 0.9 });
    a.state = 'fight'; a.target = b; b.state = 'fight'; b.target = a; G.npcs.bark(a, 'Tu m\'as regardé de travers !'); G.npcs.bark(b, 'Viens, si t\'es un homme !');
    let t = 0;
    return { update: (dt) => { t += dt; if (t > 45 || !a.alive || !b.alive || a.down > 0 && b.down > 0) { a.persistent = b.persistent = false; if (a.down > 0 && b.alive) { G.rep.addKarma(2); G.npcs.bark(b, 'Merci du coup de main !'); } return true; } } };
  }
  busker(pos) {
    const G = this.G; const d = G.npcs.spawn({ profile: 'tourist', x: pos.x, z: pos.z, brain: 'idle', persistent: true }); d.model.play('cheer', 30, { loop: true });
    const crowd = []; for (let k = 0; k < 4; k++) { const n = G.npcs.spawn({ profile: fpick(['citizen', 'tourist']), x: pos.x + Math.cos(k * 1.6) * 3, z: pos.z + Math.sin(k * 1.6) * 3, brain: 'idle', persistent: true }); n.faceTo(d.pos); crowd.push(n); }
    G.npcs.bark(d, 'Mesdames et messieurs, la danse de la Piazza !'); let t = 0, tipped = false;
    const off = G.events.on('pose', (e) => { if (!tipped && e.pos.distanceTo(d.pos) < 10) { tipped = true; for (const n of crowd) { n.model.play('cheer', 1.5); } G.npcs.bark(d, 'Quel style ! La foule t\'adore !'); G.rep.money += 25; G.rep.addFame(3); G.audio.play('cash', { vol: 0.5 }); G.hud.toast('+25 € — La foule a adoré ta pose !', 'good'); } });
    return { update: (dt) => { t += dt; if (t > 40) { off(); for (const n of [d, ...crowd]) { n.persistent = false; n.brain = 'civ'; n.model.action = null; } return true; } } };
  }
  rogue(pos) {
    const G = this.G; G.hud.toast('Un utilisateur d\'Écho sauvage sème la panique !', 'warn');
    const e = G.npcs.spawn({ profile: 'enemy', x: pos.x, z: pos.z, brain: 'hostile', team: 'enemy', hp: 220, dmg: 12, persistent: true, weapon: Math.random() < 0.5 ? 'gun' : null });
    e.model.addOutline(0x2a0030, 0.016); e.fireRateMul = 0.5; e.atkRateMul = 0.6; e.runSpeed = 6.8;
    G.npcs.broadcast('violence', { pos: e.pos, culprit: e });
    let t = 0; const mk = { pos: e.pos, color: '#ff3b3b', label: '☠' }; G.hud.markers.push(mk);
    return { update: (dt) => { t += dt; mk.pos = e.pos; for (let k = 0; k < 1; k++) if (Math.random() < 0.3) G.fx.aura(e.pos, [0.7, 0.2, 1], 1, 0.5);
      if (!e.alive) { G.rep.addKarma(5, 'Écho sauvage neutralisé'); G.rep.addFame(4); G.rep.money += 80; G.audio.play('cash', { vol: 0.5 }); this.end(null, e, mk); return true; }
      if (t > 90) { this.end(null, e, mk); return true; } } };
  }
  end(a, b, mk) { const G = this.G; for (const n of [a, b]) if (n) { n.persistent = false; if (n.alive && n.brain === 'custom') { n.brain = 'civ'; n.state = 'walk'; } } const i = G.hud.markers.indexOf(mk); if (i >= 0) G.hud.markers.splice(i, 1); }
}
