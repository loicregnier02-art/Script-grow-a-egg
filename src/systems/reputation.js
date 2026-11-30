// Réputation et conséquences : Honneur/Infamie (karma), célébrité, argent, relations (gang, police, alliés),
// journal des choix utilisé pour les fins et les articles de presse.
import { clamp } from '../core/util.js';

export const ALLY_NAMES = { marco: 'Marco', lucia: 'Lucia', kanda: 'Pr. Kanda', bastien: 'Bastien', moretti: 'Moretti', corvo: 'Le Corvo' };

export class Reputation {
  constructor(G) {
    this.G = G;
    this.karma = 0; this.fame = 0; this.money = 150; this.gangRel = 0; this.policeRel = 0;
    this.allies = { marco: 60, lucia: 50, kanda: 50, bastien: 40, moretti: 0, corvo: 0 };
    this.stats = { civKills: 0, copKills: 0, enemies: 0, poses: 0, helped: 0, distance: 0, playTime: 0 };
    this.choices = []; this.news = [];
    G.events.on('death', (e) => { if (e.from === G.player && (e.actor.team === 'enemy' || e.actor.team === 'gang')) { this.stats.enemies++; if (e.actor.team === 'gang' && !e.actor.story) this.addGang(-2); } });
    G.events.on('pose', () => { this.stats.poses++; this.addFame(0.5); });
  }
  addKarma(n, reason) {
    const before = this.karma; this.karma = clamp(this.karma + n, -100, 100);
    if (reason && Math.abs(n) >= 2) this.G.hud.toast(`${n > 0 ? '▲ Honneur' : '▼ Infamie'} ${n > 0 ? '+' : ''}${n} — ${reason}`, n > 0 ? 'good' : 'bad');
    return this.karma - before;
  }
  addFame(n) { this.fame = clamp(this.fame + n, 0, 100); }
  addGang(n, reason) { this.gangRel = clamp(this.gangRel + n, -100, 100); if (reason) this.G.hud.toast(`Famiglia Serpente ${n > 0 ? '+' : ''}${n} — ${reason}`, n > 0 ? 'good' : 'bad'); }
  addAlly(name, n, reason) {
    this.allies[name] = clamp((this.allies[name] || 0) + n, -100, 100);
    this.G.hud.toast(`${ALLY_NAMES[name] || name} s'en souviendra.${reason ? ' (' + reason + ')' : ''}`, n >= 0 ? 'memory' : 'memoryBad');
  }
  choose(id, value, label) { this.choices.push({ id, value, label, ch: this.G.story?.chapter ?? 0 }); this.G.flags[id] = value; }
  addNews(headline) { this.news.push(headline); }
  get title() {
    const k = this.karma;
    if (k >= 60) return 'Héros de Porto Fiamma'; if (k >= 25) return 'Justicier au grand cœur'; if (k > -25) return 'Jeune homme bizarre';
    if (k > -60) return 'Voyou dangereux'; return 'Fléau de la ville';
  }
  serialize() { return { karma: this.karma, fame: this.fame, money: this.money, gangRel: this.gangRel, policeRel: this.policeRel, allies: this.allies, stats: this.stats, choices: this.choices, news: this.news }; }
  load(d) { Object.assign(this, d); }
}
