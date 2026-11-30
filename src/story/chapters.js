// ===================================================================================
//  L'ÉCHO DORÉ — histoire originale (inspirée du genre "aventure bizarre" façon manga)
//  Porto Fiamma, 2026. Jonas "JoJo" Jourdain hérite d'un secret : les Éclats d'une
//  météorite tombée en 1996 éveillent des "Échos", des esprits combattants.
//  11 chapitres, choix à conséquences, 7 fins.
// ===================================================================================
import * as THREE from 'three';
import { POI } from '../world/layout.js';
import { INTERIORS } from '../world/interiors.js';
import { Moretti, Vesper, Garnier, Corvo, Falco, Valcourt } from '../actors/bosses.js';
import { Fail } from './runner.js';
import { frand, fpick } from '../core/util.js';
import { gridPath, nodePos } from '../vehicles/traffic.js';

const V = (x, z, y) => new THREE.Vector3(x, y ?? 0.14, z);

export const LOOKS = {
  marco: { skin: '#c68863', shirt: '#f2efe8', pants: '#2b2f3a', hairStyle: 'bald', hair: '#1b1210', build: 1.38, height: 1.05, outline: true, sleeves: false, eyes: '#3a2a10' },
  kanda: { skin: '#f1c9a5', shirt: '#4a5a6a', pants: '#3a3a44', hair: '#d0d0d0', hairStyle: 'short', coat: '#f4f4f4', longSleeves: true, outline: true, height: 0.96 },
  lucia: { female: true, skin: '#e0ac85', hair: '#7a1f1f', hairStyle: 'long', shirt: '#1d1d22', pants: '#2a2a33', coat: '#b8463a', outline: true, eyes: '#2a6a3a', height: 0.97 },
  bastien: { skin: '#8d5a3b', hair: '#1b1210', hairStyle: 'short', shirt: '#3c3c44', pants: '#2b2f3a', coat: '#6b5a43', hat: 'fedora', hatColor: '#3a2a1a', outline: true, longSleeves: true },
  moretti: { skin: '#d9a37c', hairStyle: 'bald', shirt: '#5a3a22', pants: '#3a3328', build: 1.45, height: 1.05, accessory: 'gold', outline: true, sleeves: false },
  vera: { female: true, skin: '#f6d8bf', hair: '#d8b46a', hairStyle: 'braid', shirt: '#e8e4dc', skirt: '#1d1d22', pants: '#1d1d22', outline: true, eyes: '#6a3aa0' },
  mira: { female: true, skin: '#f6d8bf', hair: '#d8b46a', hairStyle: 'long', shirt: '#1d1d22', skirt: '#e8e4dc', pants: '#e8e4dc', outline: true, eyes: '#6a3aa0' },
  serpente: { skin: '#e0ac85', hair: '#e0e0e0', hairStyle: 'slick', shirt: '#0e2a1a', pants: '#0e2a1a', hat: 'fedora', hatColor: '#0e2a1a', accessory: 'gold', longSleeves: true, outline: true, height: 0.95 },
  garnier: { skin: '#f1c9a5', hair: '#9a9a9a', hairStyle: 'slick', shirt: '#1a2a4f', pants: '#121a30', coat: '#d8d4c8', longSleeves: true, outline: true, height: 1.03 },
  corvo: { skin: '#e7b994', hair: '#1a1a1a', hairStyle: 'long', shirt: '#1a1022', pants: '#0e0a14', coat: '#0e0a14', longSleeves: true, outline: true, eyes: '#7a3aff' },
  falco: { skin: '#e0ac85', hair: '#d8b46a', hairStyle: 'spiky', shirt: '#ff3d6a', pants: '#1a1a1a', coat: '#1a1a1a', outline: true, accessory: 'gold' },
  valcourt: { skin: '#f6d8bf', hair: '#e8c870', hairStyle: 'slick', shirt: '#f4f0e8', pants: '#f4f0e8', coat: '#f4f0e8', accessory: 'gold', height: 1.08, build: 1.1, outline: true, eyes: '#c02020', longSleeves: true },
  nonna: { female: true, skin: '#e0ac85', hair: '#e0e0e0', hairStyle: 'bun', shirt: '#6a4a6a', skirt: '#3a2a3a', pants: '#3a2a3a', height: 0.9, longSleeves: true },
  pesce: { skin: '#d9a37c', hair: '#c9c9c9', hairStyle: 'short', shirt: '#f4f4f4', pants: '#3a3a44', build: 1.2, height: 0.96 },
  tonino: { skin: '#c68863', hair: '#2a2a2a', hairStyle: 'short', shirt: '#2a4a6a', pants: '#2a4a6a', hat: 'cap', hatColor: '#ff8a2a', longSleeves: true },
  goon: { shirt: '#1a1a24', pants: '#101014', hairStyle: 'slick', accessory: 'gold', longSleeves: true, build: 1.15 },
};
const goon = () => ({ ...LOOKS.goon, skin: fpick(['#f1c9a5', '#e0ac85', '#c68863', '#8d5a3b']), hair: fpick(['#1b1210', '#3b2416', '#2a2a2a']) });

// patrouille simple entre points + détection (infiltration)
function patrol(n, pts) {
  let k = 0; n.brain = 'custom'; n.customThink = (dt) => { const p = pts[k]; if (n.move(dt, p.x, p.z, 1.4, 0.8)) k = (k + 1) % pts.length; };
}
function sees(G, n, range) {
  const P = G.player; const d = n.dist(P); if (d > range) return false;
  const f = n.fwd; const dx = (P.pos.x - n.pos.x) / d, dz = (P.pos.z - n.pos.z) / d;
  if (f.x * dx + f.z * dz < 0.45 && d > 2.5) return false;
  return G.col.lineOfSight(n.eye, P.eye);
}
function hostile(n) { n.brain = 'hostile'; n.customThink = null; n.aggroRange = 80; }
async function chase(S, target, o = {}) {
  const G = S.G; let lost = 0;
  G.hud.setObjective(o.text || 'Détruis le véhicule en fuite !');
  await S.until(() => {
    const pp = G.player.vehicle ? G.player.vehicle.pos : G.player.pos; const d = pp.distanceTo(target.pos);
    G.hud.showBoss(o.name || 'Véhicule en fuite', Math.max(0, target.hp) / target.maxHp);
    if (d > (o.maxDist || 320)) { lost += 1 / 60; if (lost > 4) throw new Fail('La cible a disparu.'); } else lost = 0;
    return target.hp <= 0 || target.dead || target.burnT > 0;
  });
  G.hud.showBoss(null);
}
function routeDriver(G, v, waypoints, speed) {
  let k = 0; v.controller = (veh, dt) => { const t = waypoints[k]; if (veh.pos.distanceTo(t) < 14) k = (k + 1) % waypoints.length; G.vehicles.driveTo(veh, t, dt, { speed }); };
}
function allyCount(G) { return Object.values(G.flags.finalAllies || {}).filter(Boolean).length; }

export const CHAPTERS = [
  // =============================================================== CHAPITRE 0
  { id: 'c0', letter: 'J', where: 'Appartement', start: { poi: 'apartment' }, steps: [
    async (S) => {
      const G = S.G; S.setTime(8.8); S.weather('clear');
      await S.enter('apartment'); const I = INTERIORS.apartment; S.checkpoint(I.spawn.x, I.spawn.z, I.y, 'apartment');
      S.teleport(I.cx - 1, I.cz + 1, Math.PI, I.y);
      await S.title(0, 'UN HÉRITAGE BIZARRE', 'Porto Fiamma — 2026');
      S.music('sad');
      await S.talk([
        ['narr', "Porto Fiamma. Une ville de lumière, de mer et de secrets. Ici, trente ans plus tôt, une pluie d'étoiles filantes s'est abattue sur la colline."],
        ['narr', "Personne ne s'en souvient vraiment. Sauf ceux qui ont été... touchés."],
        ['jonas', "Trois semaines que Nonno Giuseppe est parti. Et toujours ce colis que je n'arrive pas à ouvrir..."],
        ['jonas', "Bon. Aujourd'hui, je le lis. Cette lettre. Pour de bon."],
      ]);
      G.hud.toast(`Déplacement : ${G.input.label('KeyW')}${G.input.label('KeyA')}${G.input.label('KeyS')}${G.input.label('KeyD')} · Souris : caméra · ${G.input.label('KeyE')} : interagir`, 'info');
      S.objective('Lis la lettre de ton grand-père (sur le bureau)');
      await S.interact(I.letter, 'Lire la lettre de grand-père');
      S.cam([I.cx + 2.2, I.y + 1.9, I.cz - 3.6], [I.cx + 2.2, I.y + 0.9, I.cz - 5.2], 40);
      await S.talk([
        ['giuseppe', "« Mon petit Jonas. Si tu lis cette lettre, c'est que je n'ai pas eu le temps de tout t'expliquer. »", { noCam: true }],
        ['giuseppe', "« En 1996, une météorite s'est brisée au-dessus de Porto Fiamma. Ses fragments — les Éclats — éveillent quelque chose chez certaines personnes. Un double. Un esprit. Nous l'appelons un Écho. »", { noCam: true }],
        ['giuseppe', "« J'ai passé ma vie à cacher ces Éclats. Un homme les veut tous : Dorian Valcourt. Autrefois, il était mon ami. »", { noCam: true }],
        ['giuseppe', "« Tu portes la marque de notre famille : cette tache en forme de comète, sur ta nuque. Elle signifie que ton Écho dort en toi. »", { noCam: true }],
        ['giuseppe', "« Ne fais confiance à personne trop vite. Mais n'oublie jamais : la vraie force, c'est ce qu'on choisit d'en faire. Ton Nonno qui t'aime. »", { noCam: true }],
      ], { cam: false });
      const c = await S.choice("Que ressens-tu en refermant la lettre ?", [
        { id: 'anger', text: 'De la colère. Valcourt paiera.', hint: 'Jonas sera plus dur' },
        { id: 'resolve', text: 'De la détermination. Je protégerai ce qu\'il protégeait.', hint: 'Jonas sera plus juste' },
        { id: 'fear', text: 'De la peur... mais je n\'ai pas le choix.', hint: 'Jonas sera plus prudent' },
      ]);
      S.rep.choose('tone', c, 'Sentiment initial');
      await S.talk([['jonas', c === 'anger' ? "Valcourt... Si tu as fait du mal à Nonno, je te retrouverai." : c === 'resolve' ? "D'accord, Nonno. Je reprends le flambeau." : "J'ai les mains qui tremblent. Mais je vais avancer quand même."]]);
      await S.talk([['jonas', "Il faut que j'en parle à Marco. Le Café Bizzarro, sur la Piazza Lumière. Lui, il connaissait bien Nonno."]]);
      S.objective('Sors de l\'appartement');
      await S.until(() => !G.interiorActive);
    },
    async (S) => {
      const G = S.G; S.checkpoint(POI.apartment.x, POI.apartment.z); S.music('explore');
      G.hud.toast(`${G.input.label('ShiftLeft')} : sprinter · ${G.input.label('Space')} : sauter · ${G.input.label('KeyM')} : carte`, 'info');
      await S.goTo(V(-75, -16), 'Rejoins le Café Bizzarro en passant par la Piazza Lumière', { radius: 26 });
      const nonna = S.spawn('nonna', { look: LOOKS.nonna, x: -58, z: -16, name: 'Signora Roux', named: true });
      const t1 = S.spawn('thug', { profile: 'thug', x: -56.5, z: -15, team: 'enemy' }), t2 = S.spawn('thug2', { profile: 'thug', x: -59.5, z: -14.2, team: 'enemy' });
      t1.faceTo(nonna.pos); t2.faceTo(nonna.pos); t1.model.play('grab', 3); nonna.model.setPose('cower');
      await S.talk([
        ['nonna', "Au secours ! Lâchez mon sac, voyous !"],
        ['thug', "Donne ça, la vieille, et personne ne sera blessé !"],
      ], { with: 'nonna' });
      const c = await S.choice('Une vieille dame se fait agresser.', [
        { id: 'help', text: 'Intervenir', hint: 'Combat' }, { id: 'ignore', text: 'Passer ton chemin', hint: 'Ce ne sont pas tes affaires' },
      ], { timer: 10, default: 'ignore' });
      S.rep.choose('helpedNonna', c === 'help', 'Signora Roux');
      if (c === 'help') {
        await S.talk([['jonas', "Hé ! Vous deux. Il y a des façons plus élégantes de gagner sa vie."], ['thug', "T'es qui, toi ? Le coiffeur du quartier ?"], ['jonas', "...Personne ne critique ma coiffure.", { menace: true }]]);
        G.hud.toast(`Clic gauche : coups (combo) · Clic droit : uppercut`, 'info');
        hostile(t1); hostile(t2); t1.hp = t2.hp = 55;
        await S.fight([t1, t2], 'Mets les voyous K.O.', { protect: [nonna] });
        nonna.model.setPose(null);
        await S.talk([
          ['nonna', "Oh, merci jeune homme ! Quel courage... et quelle coiffure magnifique !"],
          ['nonna', "Mon fils est inspecteur de police, tu sais. Bastien Roux. Si un jour tu as des ennuis, dis-lui que sa mère te doit une fière chandelle."],
        ], { with: 'nonna' });
        S.rep.addKarma(10, 'Tu as protégé une passante'); S.rep.addAlly('bastien', 10, 'sa mère');
      } else {
        t1.brain = 'flee'; t2.brain = 'flee'; nonna.model.setPose(null);
        await S.talk([['nonna', "Mon sac... toute ma pension..."], ['jonas', "(Je ne peux pas sauver tout le monde. Pas aujourd'hui.)"]], { with: 'nonna' });
        S.rep.addKarma(-5, 'Tu as détourné le regard');
      }
    },
    async (S) => {
      const G = S.G; S.checkpoint(POI.cafe.x, POI.cafe.z);
      await S.goTo(POI.cafe, 'Entre dans le Café Bizzarro', { radius: 2.5 });
      await S.enter('cafe'); const I = INTERIORS.cafe; S.checkpoint(I.spawn.x, I.spawn.z, I.y, 'cafe');
      const marco = S.spawn('marco', { look: LOOKS.marco, x: I.cx, z: I.cz - 3.4, y: I.y, name: 'Marco', named: false, yaw: 0 });
      S.teleport(I.cx, I.cz + 1, Math.PI, I.y);
      S.music('explore');
      await S.talk([
        ['marco', "JoJo ! Mon petit. Viens là. Un espresso, serré, comme ton grand-père l'aimait."],
        ['jonas', "Marco... J'ai lu sa lettre. Les Éclats. Les Échos. Valcourt. Dis-moi que c'est une blague."],
        ['marco', "...Giuseppe m'a toujours dit que ce jour viendrait. Je ne voulais pas y croire."],
        ['marco', "Ton grand-père ne buvait jamais son café sans regarder la porte. Comme s'il attendait quelqu'un."],
      ], { with: 'marco' });
      // l'intrus
      const corvo = S.spawn('corvo', { look: LOOKS.corvo, x: I.cx, z: I.cz + 5, y: I.y, name: 'Le Corvo', named: false });
      G.audio.play('door', { vol: 0.8 }); S.music('menace'); G.renderer.u.uMenace.value = 0.7;
      await S.talk([
        ['corvo', "Il attendait quelqu'un, en effet. Bonjour, petit-fils Jourdain.", { menace: true }],
        ['jonas', "Qui êtes-vous ?"],
        ['corvo', "Un messager. Monsieur Valcourt veut savoir si le sang Jourdain mérite son attention."],
      ], { with: 'corvo' });
      corvo.goTo(G.player.pos.x, G.player.pos.z + 1, 9);
      const ok = await S.qte('Space', 'ESQUIVE !', 1.4);
      corvo.brain = 'idle';
      G.renderer.u.uFlash.value = 1; G.audio.play('heavy', { vol: 1 }); G.rig.shake(0.4);
      await S.talk([
        ['corvo', ok ? "Rapide... mais pas assez. L'Éclat t'a effleuré. C'est suffisant." : "L'Éclat est entré. Maintenant... survis.", { menace: true }],
        ['jonas', "Ma... nuque... elle brûle..."],
      ], { with: 'corvo' });
      // vision
      G.hud.letterbox(true); G.renderer.u.uMenace.value = 1; S.music('menace');
      await S.cam([I.cx + 3, I.y + 1, I.cz], [I.cx, I.y + 1.5, I.cz + 1], 30, 1);
      await S.talk([
        ['narr', "Le monde se fige. Le café disparaît. Il ne reste qu'un coucher de soleil infini... et une silhouette dorée qui t'observe."],
        ['voice', "Tu m'as fait attendre, Jonas. Toute ta vie, je dormais derrière tes yeux."],
        ['voice', "Je suis l'heure où tout devient possible. L'heure où la lumière est la plus belle — juste avant la nuit."],
        ['voice', "Prononce mon nom."],
      ], { cam: false });
      G.flags.standAwakened = true;
      await G.hud.card('<div class="stand-card"><small>ÉCHO DE JONAS JOURDAIN</small><h1>「GOLDEN HOUR」</h1><em>Puissance : A · Vitesse : A · Portée : C · Précision : B · Potentiel : ???</em></div>', 4, 'standcard');
      G.stand.toggle(true); G.renderer.u.uMenace.value = 0;
      await S.talk([
        ['jonas', "GOLDEN HOUR...", { pose: 'defi' }],
        ['corvo', "Magnifique. Valcourt sera ravi. Mes collègues dehors vont tester ton réveil. Ciao, Jourdain."],
      ], { with: 'corvo' });
      G.player.model.setPose(null);
      for (let k = 0; k < 30; k++) G.fx.aura(corvo.pos, [0.3, 0.1, 0.5], 3, 0.8);
      S.G.npcs.remove(corvo); delete S.story.actors.corvo;
      await S.talk([['marco', "Par la Madone... Ce truc doré derrière toi... Fais attention, JoJo, il y a des hommes en costume dehors !"]], { with: 'marco' });
      S.objective('Sors affronter les hommes de Valcourt');
      await S.until(() => !G.interiorActive);
    },
    async (S) => {
      const G = S.G; S.checkpoint(POI.cafe.x - 3, POI.cafe.z);
      const foes = S.enemies([{ x: -70, z: -45, look: goon() }, { x: -70, z: -35, look: goon() }, { x: -66, z: -40, look: goon(), hp: 90 }, { x: -73, z: -30, look: goon() }]);
      G.hud.toast(`${G.input.label('KeyR')} : invoquer l'Écho · Clic gauche maintenu : barrage · Clic droit : frappe lourde · ${G.input.label('Space')} avec l'Écho : super saut`, 'info');
      await S.talk([['thug', "C'est lui ! Le petit-fils ! Attrapez-le !"], ['jonas', "Désolé, messieurs. Il est l'heure.", { pose: 'doigt' }]], { cam: true });
      G.player.model.setPose(null);
      await S.fight(foes, 'Repousse les hommes de Valcourt');
      const marco = S.spawn('marco', { look: LOOKS.marco, x: POI.cafe.x - 1.5, z: POI.cafe.z + 1, name: 'Marco' });
      await S.talk([
        ['marco', "Je... je n'ai jamais vu ça. Tu frappais si vite que je voyais des poings partout."],
        ['jonas', "Moi non plus, je n'ai jamais vu ça, Marco."],
        ['marco', "Écoute. Ton grand-père avait un ami, le Professeur Kanda. Il étudie la météorite à l'Observatoire, sur la colline à l'est. S'il y a quelqu'un qui peut t'expliquer... c'est lui."],
      ], { with: 'marco' });
      S.rep.addFame(5);
    },
  ] },
  // =============================================================== CHAPITRE 1
  { id: 'c1', letter: 'K', where: 'Café Bizzarro (Marco)', start: { poi: 'cafe' }, steps: [
    async (S) => {
      const G = S.G; S.setTime(11.5, false);
      await S.title(1, "L'OBSERVATOIRE", 'Celui qui regarde les étoiles');
      const marco = S.spawn('marco', { look: LOOKS.marco, x: POI.cafe.x + 1, z: POI.cafe.z - 1, name: 'Marco' });
      const toro = S.vehicle('muscle', -75.5, -30, Math.PI, { color: '#1a3a6a' }); toro.keep = true; G.flags.toroRef = true; S.story.toro = toro;
      await S.talk([
        ['marco', "Tiens, les clés de ma Toro 72. Elle a plus de quarante ans et plus de caractère que moi."],
        ['marco', "Ramène-la entière, d'accord ? C'est le dernier souvenir de ma femme."],
      ], { with: 'marco' });
      const c = await S.choice('Marco te tend les clés.', [{ id: 'promise', text: 'Promis. Pas une égratignure.' }, { id: 'joke', text: 'Une égratignure, c\'est du caractère en plus.' }]);
      await S.talk([['marco', c === 'promise' ? "Je te crois, JoJo. Va." : "...Je vais prier pour elle. Va, petit insolent."]], { with: 'marco' });
      S.flag('toroPromise', c === 'promise');
      G.hud.toast(`${G.input.label('KeyF')} : monter/descendre · ${G.input.label('Space')} : frein à main · ${G.input.label('KeyH')} : klaxon`, 'info');
      S.objective('Monte dans la Toro 72', toro.pos);
      await S.until(() => G.player.vehicle === toro);
      S.music('drive');
      await S.goTo(V(668, -320), "Rends-toi à l'Observatoire Kanda (colline est)", { radius: 10 });
      G.flags.toroHp = toro.hp / toro.maxHp;
    },
    async (S) => {
      const G = S.G; S.checkpoint(680, -330);
      if (G.player.vehicle) G.vehicles.exit(G.player, true);
      const kanda = S.spawn('kanda', { look: LOOKS.kanda, x: 680, z: -334, name: 'Pr. Kanda', yaw: Math.PI });
      S.music('tension');
      await S.talk([
        ['kanda', "Qui va là ? ...Oh. Ces yeux. Tu es le petit-fils de Giuseppe."],
        ['kanda', "Hiro Kanda. J'ai travaillé vingt ans avec ton grand-père. Entre, entre... non, reste là, la vue est plus belle."],
        ['jonas', "Un homme m'a planté un éclat de pierre dans la nuque. Depuis, j'ai... un ami doré."],
        ['kanda', "Un Écho. Alors c'est arrivé. Écoute-moi bien, Jonas."],
        ['kanda', "La météorite de 1996 contenait un minéral inconnu. Au contact du sang de certaines lignées, il réveille la volonté profonde d'une personne et lui donne forme."],
        ['kanda', "Chaque Écho est unique. Il reflète son porteur. Le tien est fait de lumière dorée... la lumière de la fin du jour."],
        ['kanda', "Dorian Valcourt rassemble les Éclats. Avec assez de fragments, il pourrait forger ce que Giuseppe appelait la « Couronne du Crépuscule »."],
        ['kanda', "Celui qui la porte deviendrait un Écho vivant. Immortel. Et la ville entière dormirait sous son soleil couchant."],
        ['kanda', "Giuseppe t'a-t-il laissé quelque chose ? Une lettre, une clé... un indice sur l'endroit où il cachait ses Éclats ?"],
      ], { with: 'kanda' });
      const c = await S.choice("Kanda veut savoir ce que t'a laissé ton grand-père.", [
        { id: 'show', text: 'Lui montrer la lettre', hint: 'Faire confiance' },
        { id: 'hide', text: 'Mentir : « Il ne m\'a rien laissé. »', hint: '« Ne fais confiance à personne trop vite »' },
      ], { timer: 15, default: 'hide' });
      S.rep.choose('kandaKnows', c === 'show', 'Lettre montrée à Kanda');
      if (c === 'show') { await S.talk([['kanda', "« La maison de la colline Rosa »... Bien sûr. Il cachait tout chez lui. Merci de ta confiance, Jonas.", {}], ['kanda', "(Son regard s'assombrit un instant.)"]], { with: 'kanda' }); S.rep.addAlly('kanda', 15, 'confiance'); }
      else { await S.talk([['kanda', "Rien ? ...Hmm. C'est peut-être mieux ainsi. Moins tu en sais, moins ils t'en prendront."]], { with: 'kanda' }); S.rep.addAlly('kanda', -5); }
      await S.talk([['kanda', "Maintenant, montre-moi ce que ton Écho sait faire. Les rochers d'entraînement, là. Pulvérise-les."]], { with: 'kanda' });
    },
    async (S) => {
      const G = S.G; S.checkpoint(680, -330);
      const rocks = [];
      for (let k = 0; k < 5; k++) { const a = k / 5 * Math.PI * 1.2 + 2; const r = S.spawn(null, { look: { skin: '#7d766c', shirt: '#7d766c', pants: '#6d665c', shoes: '#5d564c', hairStyle: 'bald', build: 1.5, face: false }, x: 680 + Math.cos(a) * 18, z: -340 + Math.sin(a) * 18, team: 'enemy', hp: 45 }); r.model.setPose('cower'); r.dmgTakenMul = 1; rocks.push(r); }
      G.stand.toggle(true);
      await S.fight(rocks, 'Pulvérise les 5 rochers avec ton Écho', { music: 'drive' });
      const kanda = S.story.actors.kanda;
      await S.talk([['kanda', "Remarquable ! Maintenant, la mobilité. Avec ton Écho invoqué, saute. Il te propulsera. Rejoins-moi sur le dôme !"]], { with: 'kanda' });
      kanda.pos.set(680, 25.2, -352); kanda.vel.set(0, 0, 0);
      G.hud.toast(`Invoque l'Écho (${G.input.label('KeyR')}) puis saute (${G.input.label('Space')}) pour un super saut`, 'info');
      await S.goTo({ x: 680, z: -352, y: 25.2 }, 'Atteins le sommet du dôme de l\'observatoire', { radius: 9, dy: 3 });
      S.checkpoint(680, -352, 25.2);
      await S.talk([
        ['kanda', "Ha ! Giuseppe serait fier. Regarde, Jonas. Toute la ville, d'ici."],
        ['kanda', "...Attends. Ma radio capte la fréquence du port. « Livraison Morriconi, ce soir, docks, quai 7. Pour M. V. »"],
        ['kanda', "M. V. — Valcourt. Ils déplacent des Éclats ce soir. Si tu veux des réponses... c'est là-bas qu'elles t'attendent."],
        ['jonas', "Alors j'y serai."],
      ], { with: 'kanda' });
      await S.fade(() => { S.setTime(20.5, false); });
      G.hud.toast('Le soir tombe sur Porto Fiamma...', 'info');
    },
  ] },
  // =============================================================== CHAPITRE 2
  { id: 'c2', letter: 'D', where: 'Docks Morriconi (de nuit)', start: { poi: 'docks' }, steps: [
    async (S) => {
      const G = S.G; S.setTime(21.2); S.weather('clear'); G.populationDensity = 0.3;
      await S.title(2, 'ROUILLE ET OS', 'Quai 7, 21 h 12');
      S.music('night');
      await S.talk([['jonas', "Des gardes armés. Si j'entre en force, tout le port va se réveiller. Si je reste discret... je peux atteindre leur bureau."]]);
      G.hud.toast(`${G.input.label('KeyC')} : s'accroupir (moins visible). Reste hors du cône de vision des gardes.`, 'info');
      const guards = [];
      const routes = [[V(150, 425), V(220, 425)], [V(230, 452), V(230, 418)], [V(340, 420), V(340, 470)], [V(260, 470), V(330, 470)], [V(100, 452), V(100, 418)], [V(380, 422), V(420, 422)]];
      for (const r of routes) { const g = S.spawn(null, { profile: 'enemy', look: goon(), x: r[0].x, z: r[0].z, team: 'enemy', weapon: 'gun', hp: 70, dmg: 7 }); patrol(g, r); guards.push(g); }
      const ledger = V(288, 422.5);
      S.objective('Infiltre-toi jusqu\'au registre devant l\'entrepôt Morriconi', ledger);
      G.hud.markers.push({ pos: ledger, color: '#4fd7ff', label: '?' });
      let alarm = false; let reached = false;
      const it = { pos: ledger, label: 'Prendre le registre', radius: 0.8, story: true, onUse: () => { reached = true; G.interactables.splice(G.interactables.indexOf(it), 1); } };
      G.interactables.push(it);
      let sus = 0;
      await S.until(() => {
        if (!alarm) {
          let seen = false; for (const g of guards) if (g.alive && sees(G, g, G.player.crouch ? 7 : 15)) seen = true;
          sus = seen ? sus + 1 / 60 * 1.6 : Math.max(0, sus - 1 / 60);
          G.hud.el.obj.innerHTML = `<span class="obj-k">DISCRÉTION</span> ${sus > 0 ? '⚠ Détection ' + Math.round(sus * 100) + '%' : 'Non repéré'} — atteins le registre`;
          if (sus >= 1 || guards.some((g) => g.alive && g.hp < g.maxHp)) { alarm = true; G.audio.play('alert', { vol: 1 }); G.hud.toast('ALERTE ! Tu as été repéré !', 'bad'); guards.forEach(hostile); S.music('combat'); }
        }
        return reached || (alarm && guards.every((g) => !g.alive));
      });
      if (alarm && !reached) { S.objective('Récupère le registre', ledger); await S.until(() => reached); }
      S.rep.choose('stealthDocks', !alarm, 'Infiltration des docks');
      if (!alarm) S.rep.addKarma(3, 'Discrétion — personne n\'a été blessé');
      await S.talk([['jonas', "Le registre... « Galleria Specchio — sœurs V. », « Journaliste L. Bellandi — à neutraliser », « Commissariat — G. payé »... Ils ont une liste."]]);
    },
    async (S) => {
      const G = S.G; S.checkpoint(285, 440);
      const m = new Moretti(G, { look: LOOKS.moretti, x: 285, z: 448, name: 'Sal Moretti' });
      S.story.actors.moretti = m; m.yaw = Math.PI;
      S.music('menace');
      await S.talk([
        ['moretti', "Tu lis le courrier des autres, gamin ? Chez moi, ça s'appelle du vol.", { menace: true }],
        ['moretti', "Sal Moretti. Trente ans que je fais rouiller les ennuis de Monsieur Valcourt."],
        ['jonas', "Ces registres parlent de tuer une journaliste. Tu es fier de ça ?"],
        ['moretti', "Je ne suis fier de rien. Je suis payé. Allez, montre-moi ton petit soleil.", { menace: true }],
      ], { with: 'moretti' });
      await S.boss(m, { user: 'SAL MORETTI', desc: 'Corrode le métal et ralentit ses victimes. Attention aux zones de rouille au sol !' });
    },
    async (S) => {
      const G = S.G; const m = S.story.actors.moretti;
      await S.talk([
        ['moretti', "Arrête... arrête. J'ai une fille. Elle a sept ans. Je fais ça pour payer ses médicaments, je te jure."],
      ], { with: 'moretti' });
      const c = await S.choice('Sal Moretti est à genoux.', [
        { id: 'spare', text: "L'épargner", hint: 'Tout le monde mérite une seconde chance' },
        { id: 'scare', text: "L'interroger durement", hint: 'Lui faire tout cracher' },
        { id: 'kill', text: "L'achever", hint: 'Un ennemi de moins' },
      ], { timer: 12, default: 'scare' });
      S.rep.choose('moretti', c, 'Sort de Moretti');
      if (c === 'spare') {
        await S.talk([['jonas', "Va retrouver ta fille. Et trouve un autre travail."], ['moretti', "...Je n'oublierai pas, Jourdain. Si un jour tu as besoin d'un homme qui sait faire rouiller des portes... appelle-moi."]], { with: 'moretti' });
        S.flag('morettiSpared', true); S.rep.addAlly('moretti', 40, 'épargné'); S.rep.addKarma(8, 'Miséricorde');
      } else if (c === 'scare') {
        await S.talk([['jonas', "Tout. Maintenant.", { menace: true }], ['moretti', "D'accord ! Le commissaire Garnier touche de l'argent de Valcourt. Et les sœurs Vesper vendent les Éclats à la Galleria !"], ['moretti', "Je quitte la ville ce soir. Tu ne me reverras jamais."]], { with: 'moretti' });
        S.flag('knowGarnier', true); S.rep.addKarma(-4, 'Interrogatoire brutal');
      } else {
        G.stand.toggle(true); G.player.faceTo(m.pos); G.stand.wantBarrage = true;
        await S.talk([['jonas', "Tu as choisi ton camp il y a trente ans.", { menace: true }]], { with: 'moretti' });
        G.stand.wantBarrage = false; m.protected = false; m.die(G.player); G.fx.pop('VAIIIII!!', m.chestPos, 'pop big', 1.2);
        S.flag('morettiDead', true); S.rep.addKarma(-15, 'Exécution'); G.police.report(2, G.player.pos);
        await S.talk([['jonas', "(Les sirènes. Les dockers ont tout vu... Il faut que je file.)"]]);
      }
      G.populationDensity = 1;
      S.rep.addNews(c === 'kill' ? 'Un contremaître retrouvé sans vie aux Docks : la police évoque un « règlement de comptes ».' : 'Mystérieuse bagarre aux Docks Morriconi : des conteneurs « rongés par la rouille » en une nuit.');
    },
  ] },
  // =============================================================== CHAPITRE 3
  { id: 'c3', letter: 'L', where: 'Grande Roue (plage)', start: { poi: 'ferris' }, steps: [
    async (S) => {
      const G = S.G; S.setTime(15); S.weather('clear');
      await S.news(G.rep.news.slice(-1));
      await S.title(3, 'ENCRE ET SEL', 'La journaliste aux yeux verts');
      const lucia = S.spawn('lucia', { look: LOOKS.lucia, x: -108, z: 440, y: G.col.groundAt(-108, 440), name: 'Lucia', yaw: Math.PI });
      S.music('explore');
      await S.talk([
        ['lucia', "Tu me suis depuis le parking. Si tu es un tueur de Valcourt, tu es le plus mal habillé que j'aie vu."],
        ['jonas', "Mal habillé ? Ce manteau est une œuvre d'art. Je suis Jonas Jourdain. Ton nom est sur une liste. Une liste de cibles."],
        ['lucia', "...Lucia Bellandi, Gazzetta di Fiamma. Je sais. Ça fait deux ans que j'enquête sur Valcourt."],
        ['lucia', "Des disparitions, des immeubles rachetés pour rien, des témoins qui parlent de « fantômes » qui frappent. J'ai des photos. Des preuves."],
        ['lucia', "Et Jourdain... ce nom-là revient souvent dans mes notes. Ton grand-père, c'est ça ?"],
        ['jonas', "C'est ça. On devrait parler ailleurs. Ici, on est à découvert."],
        ['lucia', "Trop tard."],
      ], { with: 'lucia' });
      // escouade
      S.vehicle('sedan', -150, 400, Math.PI / 2, { color: '#1d1d22' }); S.vehicle('sedan', -70, 400, -Math.PI / 2, { color: '#1d1d22' });
      const foes = S.enemies([{ x: -146, z: 406, gun: true, look: goon() }, { x: -152, z: 405, look: goon() }, { x: -74, z: 406, gun: true, look: goon() }, { x: -66, z: 405, look: goon() }, { x: -140, z: 410, look: goon() }, { x: -80, z: 410, gun: true, look: goon() }]);
      lucia.model.setPose('cower'); lucia.hp = lucia.maxHp = 160;
      for (const f of foes) { f.target = Math.random() < 0.5 ? lucia : null; }
      S.music('combat'); G.stand.toggle(true);
      S.objective('Protège Lucia !');
      await S.until(() => { if (!lucia.alive) throw new Fail("Lucia n'a pas survécu."); return foes.filter((f) => f.alive).length <= 3; });
      // l'instant décisif
      const shooter = foes.find((f) => f.alive && f.weapon === 'gun') || foes.find((f) => f.alive);
      if (shooter) { shooter.faceTo(lucia.pos); shooter.model.setPose('aim'); }
      G.timeScale = 0.15; G.renderer.u.uMenace.value = 0.5;
      await S.talk([['lucia', "JONAS !", { auto: 1.2 }], ['voice', "Maintenant, Jonas. Étire l'instant. Fais durer la lumière.", { auto: 2.5 }]], { cam: false });
      const ok = await S.qte('KeyG', "L'HEURE DORÉE !", 4);
      G.timeScale = 1; G.renderer.u.uMenace.value = 0;
      G.stand.unlocked.gold = true; G.stand.energy = 100; G.stand.goldCD = 0; G.stand.goldenHour();
      if (shooter && shooter.alive) { shooter.takeHit({ dmg: 999, from: G.player, kind: 'stand', knock: new THREE.Vector3(0, 6, 0), down: true }); }
      G.hud.toast(`Nouveau pouvoir : L'HEURE DORÉE (${G.input.label('KeyG')}) — le temps ralentit, pas toi.`, 'good');
      if (!ok) await S.talk([['jonas', "(J'ai failli être trop lent... mais la lumière m'a attendu.)"]]);
      await S.fight(foes.filter((f) => f.alive), 'Élimine le reste de l\'escouade', { protect: [lucia] });
      lucia.model.setPose(null);
    },
    async (S) => {
      const G = S.G; S.checkpoint(-110, 425);
      const lucia = S.story.actors.lucia || S.spawn('lucia', { look: LOOKS.lucia, x: -108, z: 430, name: 'Lucia' });
      await S.talk([['lucia', "Ma caméra ! Le dernier — il l'a prise ! Toutes mes preuves sont sur cette carte mémoire !"], ['jonas', "Reste ici. Je m'en occupe."]], { with: 'lucia' });
      const mine = S.vehicle('sedan', -100, 400, Math.PI / 2, { color: '#7a1220' });
      const runner = S.vehicle('sports', -40, 400, Math.PI / 2, { color: '#101010' }); runner.hp = runner.maxHp = 700;
      runner.npcDriver = { profile: 'enemy' };
      const wp = [V(0, 400), V(0, 240), V(160, 240), V(160, 80), V(-80, 80), V(-80, 320), V(-240, 320), V(-240, 400), V(-480, 400), V(-480, 160), V(-160, 160), V(-160, 400)];
      routeDriver(G, runner, wp, 26);
      S.objective('Monte dans une voiture et rattrape le voleur', runner.pos);
      await S.wait(1.5);
      S.music('drive');
      await chase(S, runner, { text: 'Percute ou frappe (clic gauche en voiture) le voleur jusqu\'à détruire sa voiture', name: 'Voleur de la caméra' });
      runner.controller = null;
      const at = runner.pos.clone();
      await S.goTo(at, 'Récupère la carte mémoire dans l\'épave', { radius: 5, onFoot: true });
      G.hud.toast('Carte mémoire récupérée', 'good');
    },
    async (S) => {
      const G = S.G;
      await S.goTo(V(-108, 428, G.col.groundAt(-108, 428)), 'Rapporte la carte mémoire à Lucia (Grande Roue)', { radius: 6 });
      const lucia = S.spawn('lucia', { look: LOOKS.lucia, x: -106, z: 430, y: G.col.groundAt(-106, 430), name: 'Lucia' });
      await S.talk([
        ['lucia', "Tu l'as ! Jonas... Merci. Je ne sais pas ce qu'était cette chose dorée, mais elle m'a sauvé la vie."],
        ['lucia', "Avec ces photos, je peux tout publier. Valcourt, les Éclats, la police corrompue. Toute la ville saurait."],
        ['lucia', "Mais si je publie... ils viendront pour moi. Et pour toi. Qu'est-ce que tu en penses ?"],
      ], { with: 'lucia' });
      const c = await S.choice('Que faire des preuves de Lucia ?', [
        { id: 'publish', text: 'Publie tout. Les gens doivent savoir.', hint: 'Vérité — danger pour Lucia' },
        { id: 'secret', text: 'Garde-les secrètes, pour ta sécurité.', hint: 'Prudence' },
        { id: 'police', text: 'Confions-les à la police.', hint: 'Faire confiance aux institutions' },
      ], { timer: 20, default: 'secret' });
      S.rep.choose('evidence', c, 'Les preuves de Lucia');
      if (c === 'publish') { S.flag('luciaPublished', true); S.rep.addAlly('lucia', 15, 'tu crois en son travail'); S.rep.addKarma(5, 'La vérité éclate'); S.rep.addFame(10); await S.talk([['lucia', "Alors demain, Porto Fiamma se réveillera. Merci, Jonas. Vraiment."]], { with: 'lucia' }); S.rep.addNews('« LES FANTÔMES DE VALCOURT » : notre enquête exclusive sur l\'empire de l\'ombre de Porto Fiamma.'); }
      else if (c === 'secret') { S.rep.addAlly('lucia', -10, 'elle se sent muselée'); await S.talk([['lucia', "Deux ans de travail... dans un tiroir. Tu as peut-être raison. Mais je n'aime pas ça."]], { with: 'lucia' }); S.rep.addNews('Fusillade sur la promenade Costa Azzurra : aucune piste selon la police.'); }
      else { S.flag('gaveToPolice', true); S.rep.addAlly('lucia', -5); S.rep.addAlly('bastien', 15, 'les preuves'); await S.talk([['lucia', "La police... D'accord. Je connais un inspecteur honnête, Bastien Roux. Je les lui donnerai. Lui seul."]], { with: 'lucia' }); S.rep.addNews('La brigade de l\'inspecteur Roux ouvre une enquête sur des « transactions minérales » suspectes.'); }
      await S.talk([['lucia', "Les sœurs Vesper, dans ton registre... Elles tiennent une boutique à la Galleria Specchio. Si elles vendent les Éclats, c'est là qu'il faut frapper."], ['lucia', "Et Jonas ? ...Sois prudent. J'aimerais te revoir. Pour l'interview, bien sûr."]], { with: 'lucia' });
    },
  ] },
  // =============================================================== CHAPITRE 4
  { id: 'c4', letter: 'G', where: 'Galleria Specchio', start: { poi: 'mall' }, steps: [
    async (S) => {
      const G = S.G; S.setTime(17.5);
      await S.news(G.rep.news.slice(-1));
      await S.title(4, 'GALLERIA SPECCHIO', 'Deux reflets, une seule vérité');
      await S.enter('mall'); const I = INTERIORS.mall; S.checkpoint(I.spawn.x, I.spawn.z, I.y, 'mall');
      S.teleport(I.spawn.x, I.spawn.z, Math.PI, I.y);
      const shoppers = []; for (let k = 0; k < 8; k++) shoppers.push(S.spawn(null, { profile: fpick(['citizen', 'tourist', 'business']), x: I.cx + frand(-15, 15), z: I.cz + frand(-10, 10), y: I.y, brain: 'civ', team: 'civ', talkable: true }));
      const clerk = S.spawn('clerk', { profile: 'citizen', female: true, x: I.cx + 6, z: I.cz - 12, y: I.y, name: 'Vendeuse' });
      const vera = new Vesper(G, { look: LOOKS.vera, x: I.cx - 3, z: I.cz - 12, y: I.y, name: 'Vera Vesper' }); S.story.actors.vera = vera;
      const mira = S.spawn('mira', { look: LOOKS.mira, x: I.cx + 3, z: I.cz - 12.5, y: I.y, name: 'Mira Vesper', named: true });
      S.music('tension');
      await S.goTo(V(I.cx, I.cz - 6, I.y), 'Approche-toi de la boutique des sœurs Vesper', { radius: 4 });
      await S.talk([
        ['vera', "Bienvenue à la Galleria Specchio. Vous cherchez un miroir ?"],
        ['mira', "...Ou une raison de ne pas vous y voir disparaître ?"],
        ['jonas', "Je cherche des Éclats de météorite. Vous en vendez, paraît-il. À Valcourt."],
        ['vera', "Oh, Mira. Il est mignon. Et mal informé : nous ne vendons pas À Valcourt..."],
        ['mira', "...nous vendons POUR lui. Jumelles, partenaires, reflets. Deux fois plus de problèmes pour toi.", { menace: true }],
      ], { with: 'vera' });
      for (const s of shoppers) { s.state = 'flee'; s.threat = vera; }
      await S.boss(vera, { user: 'VERA VESPER', desc: 'Crée des reflets trompeurs et lance des éclats de miroir. Frappe la vraie, pas son reflet !' });
    },
    async (S) => {
      const G = S.G; const I = INTERIORS.mall; const mira = S.story.actors.mira; const clerk = S.story.actors.clerk;
      mira.pos.set(clerk.pos.x - 0.8, I.y, clerk.pos.z); clerk.model.setPose('hands_up');
      await S.talk([
        ['mira', "VERA ! ...Très bien, Jourdain. Tu veux jouer ? Voilà les règles."],
        ['mira', "J'ai la mallette d'Éclats. Et j'ai cette gentille vendeuse. Je vais la lancer à travers la vitrine du deuxième étage."],
        ['mira', "Tu peux la rattraper. Ou me rattraper. Pas les deux. Choisis !", { menace: true }],
      ], { with: 'mira' });
      const c = await S.choice('Mira s\'enfuit avec les Éclats en poussant l\'otage dans le vide.', [
        { id: 'save', text: 'Sauver la vendeuse', hint: 'Mira s\'échappera avec les Éclats' },
        { id: 'chase', text: 'Poursuivre Mira et la mallette', hint: 'Valcourt aura moins de puissance' },
      ], { timer: 8, default: 'chase' });
      S.rep.choose('mall', c, 'L\'otage ou les Éclats');
      if (c === 'save') {
        mira.hidden = true; G.stand.toggle(true);
        const ok = await S.qte('Space', 'RATTRAPE-LA !', 2.5);
        clerk.model.setPose(null);
        await S.talk([['clerk', ok ? "Vous... vous m'avez rattrapée en plein vol ! Merci, merci !" : "J'ai cru mourir... Merci d'être venu..."], ['jonas', "Rentrez chez vous. Et changez de travail."]], { with: 'clerk' });
        S.flag('miraEscaped', true); S.rep.addKarma(10, 'Une vie avant tout');
        const vera = S.story.actors.vera;
        await S.talk([['vera', "Idiot... Mira a les Éclats. Valcourt va devenir encore plus fort grâce à ton grand cœur.", {}], ['vera', "Et pour te remercier... un conseil : le commissaire Garnier. Il est à Valcourt. Corps et âme."]], { with: 'vera' });
        S.rep.addNews('Galleria Specchio : un inconnu sauve une vendeuse d\'une chute de dix mètres. Les témoins parlent d\'un « ange doré ».');
      } else {
        clerk.model.setPose('cower'); clerk.takeHit({ dmg: 60, kind: 'fall', down: true, downTime: 99 });
        S.rep.addKarma(-10, 'L\'otage a été blessée');
        mira.hidden = true; S.G.npcs.remove(mira); delete S.story.actors.mira;
        const m2 = new Vesper(G, { look: LOOKS.mira, x: I.cx - 10, z: I.cz + 8, y: I.y, name: 'Mira Vesper', hp: 220 }); S.story.actors.mira = m2;
        await S.boss(m2, { user: 'MIRA VESPER', desc: 'La seconde moitié du reflet. Plus rapide, plus désespérée.' });
        await S.talk([['mira', "La mallette... prends-la. Garnier... le commissaire... c'est lui qui nous protège. Va le voir, si tu l'oses."]], { with: 'mira' });
        S.flag('fragmentTaken', true); G.stand.dmgMul = 1.15; G.hud.toast('Éclats récupérés : la puissance de ton Écho augmente (+15 %)', 'good');
        S.rep.addNews('Drame à la Galleria Specchio : une vendeuse grièvement blessée. La police recherche un jeune homme au manteau bleu.');
      }
      S.flag('knowGarnier', true);
      S.objective('Quitte la Galleria');
      await S.until(() => !G.interiorActive);
    },
  ] },
  // =============================================================== CHAPITRE 5
  { id: 'c5', letter: 'S', where: 'Ristorante La Serpe', start: { poi: 'restaurant' }, steps: [
    async (S) => {
      const G = S.G; S.setTime(21.5);
      await S.news(G.rep.news.slice(-1));
      await S.title(5, 'LA FAMIGLIA', 'Les serpents ont aussi des ennemis');
      const sold = S.spawn('thug', { profile: 'thug', x: 202, z: 87, name: 'Soldat Serpente', team: 'gang' });
      await S.talk([['thug', "Jourdain. Le Don veut te voir. Ce n'est pas une invitation qu'on refuse... enfin, si, mais une seule fois."]], { with: 'thug' });
      await S.goTo(POI.restaurant, 'Entre dans le Ristorante La Serpe', { radius: 2.5 });
      await S.enter('restaurant'); const I = INTERIORS.restaurant; S.checkpoint(I.spawn.x, I.spawn.z, I.y, 'restaurant');
      const don = S.spawn('serpente', { look: LOOKS.serpente, x: I.cx, z: I.cz - 5.8, y: I.y, name: 'Don Ottavio Serpente' }); don.model.setPose('sit');
      const guards = []; for (const [x, z] of [[-4, -4], [4, -4], [-7, 2], [7, 2], [-2, 4], [2, 4]]) { const g = S.spawn(null, { profile: 'thug', x: I.cx + x, z: I.cz + z, y: I.y, team: 'gang' }); g.lookAtPlayer = true; guards.push(g); }
      S.teleport(I.cx, I.cz + 3, Math.PI, I.y);
      S.music('night');
      await S.talk([
        ['serpente', "Assieds-toi, ragazzo. Tu as faim ? Non ? Dommage. Les pâtes ici sont la seule chose honnête de cette ville."],
        ['serpente', "Je suis Ottavio Serpente. Depuis quarante ans, la Famiglia contrôle les nuits de Porto Fiamma. Et depuis dix ans, Valcourt nous les vole, une rue à la fois."],
        ['serpente', "Tu as fait tomber Moretti. Tu as humilié les Vesper. Tu as du talent, et un ennemi commun avec moi."],
        ['serpente', "Je te propose une alliance. Mes hommes, mes armes, mes informations. En échange... tu me rends quelques services."],
      ], { with: 'serpente' });
      const c = await S.choice('Don Serpente te propose une alliance.', [
        { id: 'accept', text: 'Accepter l\'alliance', hint: 'Des alliés puissants... et peu recommandables' },
        { id: 'refuse', text: 'Refuser poliment', hint: 'Ne rien devoir à la mafia' },
        { id: 'insult', text: '« Je ne m\'allie pas avec des serpents. »', hint: 'Déclarer la guerre à la Famiglia' },
      ], { timer: 20, default: 'refuse' });
      S.rep.choose('famiglia', c, 'Offre du Don');
      if (c === 'accept') {
        S.flag('gangAllied', true); S.rep.addGang(30, 'alliance');
        await S.talk([['serpente', "Saggio. Premier service : Signor Pesce, l'épicier de la Via Mercato, me doit trois mois. Va chercher ce qui m'appartient."]], { with: 'serpente' });
        S.story.nextJob = true;
      } else if (c === 'refuse') {
        S.rep.addGang(-20);
        await S.talk([['serpente', "Dommage. Va, ragazzo. Mais à Porto Fiamma, ceux qui ne sont pas avec nous... marchent seuls la nuit."]], { with: 'serpente' });
        S.story.ambush = true;
      } else {
        S.flag('gangWar', true); S.rep.addGang(-60, 'guerre déclarée'); S.rep.addKarma(-3);
        await S.talk([['serpente', "Des serpents ? ...Tuez-le.", { menace: true }]], { with: 'serpente' });
        guards.forEach((g) => { g.team = 'enemy'; hostile(g); g.hp = 80; });
        G.npcs.remove(don); delete S.story.actors.serpente;
        await S.fight(guards, 'Survis à la Famiglia');
      }
      S.objective('Sors du restaurant'); await S.until(() => !G.interiorActive);
    },
    async (S) => {
      const G = S.G; S.checkpoint(POI.restaurant.x, POI.restaurant.z - 3);
      if (S.story.nextJob) {
        await S.goTo(POI.shop, 'Rends visite à Signor Pesce (Épicerie Pesce, Via Mercato)', { radius: 3 });
        const pesce = S.spawn('pesce', { look: LOOKS.pesce, x: POI.shop.x, z: POI.shop.z + 1.5, name: 'Signor Pesce' });
        await S.talk([
          ['pesce', "Tu viens de la part du Don, hein ? Je le vois à ton regard. Je n'ai rien. Ma femme est malade, les clients ont peur de sortir..."],
          ['pesce', "Trois mois de « protection ». Protection contre qui ? Contre eux !"],
        ], { with: 'pesce' });
        const c = await S.choice('Signor Pesce ne peut pas payer.', [
          { id: 'threat', text: 'L\'intimider pour obtenir l\'argent', hint: 'Le Don sera content' },
          { id: 'pay', text: 'Payer sa dette de ta poche (200 €)', disabled: G.rep.money < 200, hint: G.rep.money < 200 ? 'Pas assez d\'argent' : 'Tout le monde y gagne... sauf ton portefeuille' },
          { id: 'warn', text: 'Le prévenir : qu\'il ferme et quitte le quartier', hint: 'Trahir la Famiglia' },
        ], { timer: 20, default: 'threat' });
        S.rep.choose('pesce', c, 'Signor Pesce');
        if (c === 'threat') { G.player.model.play('stomp', 0.5); G.stand.toggle(true); await S.talk([['jonas', "Je n'aime pas ça plus que toi. L'argent. Maintenant.", { menace: true }], ['pesce', "D-d'accord... Prends. Prends tout. Que Dieu te pardonne."]], { with: 'pesce' }); S.rep.addKarma(-10, 'Racket'); S.rep.addGang(15, 'dette récupérée'); G.rep.money += 100; }
        else if (c === 'pay') { G.rep.money -= 200; await S.talk([['jonas', "Voilà 200. Pour le Don. Vous ne me devez rien."], ['pesce', "Tu... tu paies pour moi ? Tu es un drôle de mafieux, toi."]], { with: 'pesce' }); S.rep.addKarma(5, 'Générosité'); S.rep.addGang(10); }
        else {
          await S.talk([['jonas', "Fermez la boutique ce soir. Partez chez votre sœur à Naples. Je dirai au Don que vous étiez parti."], ['pesce', "...Merci. Merci, mon garçon."]], { with: 'pesce' });
          S.flag('betrayedGang', true); S.rep.addKarma(10, 'Tu as protégé un innocent'); S.rep.addGang(-25, 'trahison');
          await S.wait(2);
          const foes = S.enemies([{ x: POI.shop.x - 12, z: POI.shop.z - 6, profile: 'thug', look: undefined }, { x: POI.shop.x + 12, z: POI.shop.z - 6, profile: 'thug' }, { x: POI.shop.x, z: POI.shop.z - 14, profile: 'thug', gun: true }, { x: POI.shop.x - 6, z: POI.shop.z - 12, profile: 'thug' }]);
          await S.talk([['thug', "Le Don savait que tu étais un rat, Jourdain !"]]);
          await S.fight(foes, 'La Famiglia a tout vu : défends-toi');
        }
      } else if (S.story.ambush) {
        await S.wait(1);
        const p = G.player.pos;
        const foes = S.enemies([{ x: p.x + 14, z: p.z - 8, profile: 'thug' }, { x: p.x - 14, z: p.z - 8, profile: 'thug' }, { x: p.x + 10, z: p.z - 16, profile: 'thug', gun: true }, { x: p.x - 10, z: p.z - 16, profile: 'thug' }, { x: p.x, z: p.z - 20, profile: 'thug', gun: true }]);
        await S.talk([['thug', "Le Don dit que tu marches seul ce soir, Jourdain !"]]);
        await S.fight(foes, 'Embuscade de la Famiglia !');
      }
      await S.talk([['narr', "Ton téléphone vibre. Un numéro inconnu."], ['bastien', "Jonas Jourdain ? Inspecteur Bastien Roux. Je sais qui vous êtes. Et je sais que Garnier aussi."], ['bastien', "Demain matin, venez au commissariat. Discrètement. J'ai des choses à vous montrer — et lui aussi, j'en ai peur."]], { cam: false });
      await S.fade(() => { S.setTime(9.5, false); S.weather('rain'); });
    },
  ] },
  // =============================================================== CHAPITRE 6
  { id: 'c6', letter: 'P', where: 'Commissariat central', start: { poi: 'police' }, steps: [
    async (S) => {
      const G = S.G; S.setTime(10); S.weather('rain');
      await S.title(6, 'PAPIER FROISSÉ', 'La loi a un prix');
      const b = S.spawn('bastien', { look: LOOKS.bastien, x: POI.police.x + 2, z: POI.police.z - 1, name: 'Insp. Bastien', yaw: Math.PI });
      const lines = [['bastien', "Vous êtes venu. Bien. Je vais être franc : je ne sais pas ce que vous êtes, et je n'aime pas ça."]];
      if (G.flags.helpedNonna) { lines.push(['bastien', "Mais ma mère m'a raconté la Piazza. Le jeune homme à la coiffure impossible qui l'a sauvée. ...Merci."]); S.rep.addAlly('bastien', 15, 'tu as aidé sa mère'); }
      if (G.flags.gaveToPolice) lines.push(['bastien', "Les preuves de Lucia sont accablantes. Mais elles ont disparu de mon bureau cette nuit. Quelqu'un les a prises."]);
      lines.push(['bastien', "Le commissaire Garnier signe tous les dossiers qui touchent Valcourt. Et tous finissent classés. Entrez avec moi, faites profil bas."]);
      await S.talk(lines, { with: 'bastien' });
      await S.enter('police'); const I = INTERIORS.police; S.checkpoint(I.spawn.x, I.spawn.z, I.y, 'police');
      const g = S.spawn('garnier', { look: LOOKS.garnier, x: I.cx, z: I.cz - 3, y: I.y, name: 'Commissaire Garnier', named: true });
      const cops = []; for (const x of [-6, 6, -3, 3]) cops.push(S.spawn(null, { profile: 'police', x: I.cx + x, z: I.cz + 2, y: I.y, team: 'police' }));
      S.music('tension');
      await S.talk([
        ['garnier', "Tiens, tiens. Jonas Jourdain. Le « justicier doré » dont parlent les ragots. Vous tombez bien."],
        ['garnier', "Je vous arrête pour les violences des Docks, de la promenade et de la Galleria. Messieurs ?"],
        ['jonas', "Vous êtes payé par Valcourt. Tout le monde ici le sait."],
        ['garnier', "Tout le monde ici sait surtout que j'ai les menottes. ARRÊTEZ-LE !", { menace: true }],
      ], { with: 'garnier' });
      await G.leaveInterior();
      S.teleport(POI.police.x, POI.police.z - 6, Math.PI);
      G.police.report(G.flags.gaveToPolice ? 4 : 3, G.player.pos);
      S.music('combat');
      G.hud.toast('Astuce : sème la police — fuis leur champ de vision, change de quartier, monte sur les toits.', 'info');
      await S.until(() => G.police.heat === 0);
      S.music('tension');
    },
    async (S) => {
      const G = S.G;
      await S.talk([['bastien', "(au téléphone) Vous les avez semés ? Bien. Garnier a filé vers la Torre dell'Eco. Il a un hélicoptère qui l'attend sur le toit."], ['bastien', "Si vous voulez l'arrêter, c'est maintenant. Je vous rejoins."]], { cam: false });
      await S.goTo(POI.tower, "Prends l'ascenseur de la Torre dell'Eco", { radius: 3 });
      const top = G.world.landmarks.towerTop;
      await S.fade(() => { S.teleport(top.x - 4, top.z + 4, Math.PI, top.y); });
      S.checkpoint(top.x - 4, top.z + 4, top.y);
      const g = new Garnier(G, { look: LOOKS.garnier, x: top.x + 3, z: top.z - 5, y: top.y, name: 'Commissaire Garnier' }); S.story.actors.garnier = g;
      await S.talk([
        ['garnier', "Têtu. Comme ton grand-père. Lui aussi refusait de comprendre comment fonctionne le monde."],
        ['garnier', "La loi, c'est du papier, Jourdain. Et le papier... se plie à qui le tient.", { menace: true }],
      ], { with: 'garnier' });
      await S.boss(g, { user: 'COMMISSAIRE GARNIER', desc: 'Des avions de papier à tête chercheuse. Le barrage de ton Écho peut les dévier !' });
    },
    async (S) => {
      const G = S.G; const g = S.story.actors.garnier; const top = G.world.landmarks.towerTop;
      const b = S.spawn('bastien', { look: LOOKS.bastien, x: top.x - 6, z: top.z + 6, y: top.y, name: 'Insp. Bastien' });
      await S.talk([['garnier', "Attends... Attends ! Je peux t'être utile. Je connais les codes de la villa, les horaires des gardes, les noms des juges achetés..."], ['bastien', "Jonas. C'est à vous de décider. Mais réfléchissez bien."]], { with: 'garnier' });
      const c = await S.choice('Le commissaire Garnier est à ta merci, au bord du toit.', [
        { id: 'arrest', text: 'Le livrer à Bastien', hint: 'La justice' },
        { id: 'puppet', text: 'Le faire chanter : il travaillera pour toi', hint: 'Un pion dans la police' },
        { id: 'throw', text: 'Le jeter du toit', hint: 'La vengeance' },
      ], { timer: 15, default: 'arrest' });
      S.rep.choose('garnier', c, 'Sort de Garnier');
      if (c === 'arrest') { await S.talk([['bastien', "Commissaire Garnier, vous êtes en état d'arrestation. Ça fait longtemps que je rêvais de dire ça."], ['bastien', "Jonas... vous pouvez compter sur moi. Pour la suite."]], { with: 'bastien' }); S.flag('garnierArrested', true); S.rep.addAlly('bastien', 25, 'justice'); S.rep.addKarma(8, 'Justice'); S.rep.policeRel += 30; S.rep.addNews('SCANDALE : le commissaire Garnier arrêté pour corruption par son propre inspecteur !'); }
      else if (c === 'puppet') { await S.talk([['jonas', "Tu vas rester commissaire. Et chaque fois que la police me cherchera... tu perdras le dossier."], ['garnier', "...Entendu. Tu apprends vite, Jourdain."], ['bastien', "Je n'arrive pas à croire que vous ayez fait ça."]], { with: 'garnier' }); S.flag('garnierPuppet', true); S.rep.addKarma(-6, 'Chantage'); S.rep.addAlly('bastien', -20, 'chantage'); G.hud.toast('Conséquence : la police te perd plus vite de vue.', 'info'); S.rep.addNews('Le commissaire Garnier annonce la fermeture de plusieurs enquêtes « faute de preuves ».'); }
      else { g.protected = false; g.knock.set(0, 6, 14); g.die(G.player); G.audio.play('whoosh', { vol: 1 }); await S.talk([['bastien', "NON ! ...Vous êtes devenu ce que vous combattez, Jourdain."]], { with: 'bastien' }); S.flag('garnierDead', true); S.rep.addKarma(-20, 'Meurtre d\'un policier'); S.rep.addAlly('bastien', -35, 'meurtre'); S.rep.addNews('Le commissaire Garnier fait une chute mortelle de la Torre dell\'Eco. Un jeune homme recherché.'); }
      G.weatherAfter = 'cloudy';
      await S.fade(() => { const t = G.world.landmarks.towerTop; S.teleport(POI.tower.x - 3, POI.tower.z, Math.PI / 2); S.weather('cloudy'); if (c === 'throw') G.police.report(2, G.player.pos); });
    },
  ] },
  // =============================================================== CHAPITRE 7
  { id: 'c7', letter: 'M', where: 'Maison Jourdain (Colline Rosa)', start: { poi: 'grandpa' }, steps: [
    async (S) => {
      const G = S.G; S.setTime(16.2); S.weather('cloudy');
      await S.news(G.rep.news.slice(-1));
      await S.title(7, 'MÉMOIRE DE SANG', 'Ce que le grand-père cachait');
      if (G.flags.kandaKnows) {
        await S.talk([['jonas', "Des voitures noires devant la maison de Nonno... Comment savaient-ils ? Seul Kanda connaissait l'adresse..."]]);
        const foes = S.enemies([{ x: -418, z: -190, look: goon() }, { x: -420, z: -210, look: goon(), gun: true }, { x: -425, z: -200, look: goon() }, { x: -416, z: -215, look: goon() }, { x: -430, z: -185, look: goon(), gun: true }]);
        await S.fight(foes, 'Chasse les hommes de Valcourt de la maison');
      } else await S.talk([['jonas', "La maison de Nonno. Rien n'a bougé. Il disait toujours que cette maison avait la mémoire plus longue que lui."]]);
      await S.goTo(POI.grandpa, 'Entre dans la maison de ton grand-père', { radius: 3 });
      await S.enter('grandpa'); const I = INTERIORS.grandpa; S.checkpoint(I.spawn.x, I.spawn.z, I.y, 'grandpa');
      S.music('sad');
      const memories = [
        [I.photo, 'Regarder la vieille photo', [['narr', "Une photo de 1996. Deux jeunes hommes devant la météorite fumante. Giuseppe... et Dorian Valcourt. Ils rient."], ['giuseppe', "(souvenir) « Dorian, ce n'est pas un trésor. C'est une responsabilité. »"], ['valcourt', "(souvenir) « Une responsabilité ? C'est une COURONNE, Giuseppe. Et je ne compte pas la laisser à la poussière. »"]]],
        [I.musicbox, 'Ouvrir la boîte à musique', [['narr', "La mélodie que Nonno fredonnait en cuisinant. Sous le mécanisme, un mot : « Pour Jonas, quand il sera prêt. »"], ['giuseppe', "(souvenir) « Jonas, la peur n'est pas une faiblesse. C'est la preuve que tu as quelque chose à protéger. »"]]],
        [I.key, 'Examiner le piano', [['narr', "Sous le couvercle du piano, une clé dorée en forme de comète. La même forme que la marque sur ta nuque."], ['jonas', "La cheminée... Il y avait toujours ce bloc de pierre qui ne chauffait jamais."]]],
      ];
      for (const [pos, label, lines] of memories) { S.objective('Explore les souvenirs de la maison'); await S.interact(pos, label); await S.talk(lines, { cam: false }); }
      await S.interact(I.vault, 'Ouvrir le coffre secret de la cheminée');
      if (G.flags.kandaKnows) {
        await S.talk([['narr', "Le coffre est ouvert. Forcé. Il ne reste qu'un écrin vide et une plume noire."], ['jonas', "Le Corvo... Il est passé avant moi. Kanda... tu m'as vendu."]], { cam: false });
        S.story.vaultEmpty = true;
      } else {
        await S.talk([['narr', "Dans l'écrin, un fragment pulsant d'une lumière ambrée : l'Éclat Primordial, le cœur de la météorite."], ['voice', "Je me souviens de tout, Jonas. Chaque seconde. Je peux te rendre celles que tu as perdues."]], { cam: false });
        G.stand.unlocked.rewind = true; G.stand.dmgMul *= 1.2; G.hud.toast(`Nouveau pouvoir : REMBOBINAGE (${G.input.label('KeyB')}) — reviens 4 secondes en arrière. Puissance +20 %.`, 'good');
      }
      await S.talk([['voice', "...Jonas. Dehors. Des ailes noires."]], { cam: false });
      S.objective('Sors affronter le Corvo'); await S.until(() => !G.interiorActive);
    },
    async (S) => {
      const G = S.G; S.checkpoint(-420, -200);
      const c = new Corvo(G, { look: LOOKS.corvo, x: -428, z: -196, name: 'Le Corvo' }); S.story.actors.corvo = c;
      S.music('menace');
      await S.talk([
        ['corvo', "Le jardin de Giuseppe. Il y faisait pousser des tomates, tu savais ? Moi, je préfère les corbeaux.", { menace: true }],
        ['jonas', "C'est toi qui m'as planté l'Éclat. Tu travailles pour Valcourt depuis le début."],
        ['corvo', "Je travaille pour qui tient ma mère en otage, Jourdain. Assez parlé. Montre-moi si ton aurore vaut ma nuit.", { menace: true }],
      ], { with: 'corvo' });
      if (S.story.vaultEmpty) G.hud.toast('Bats le Corvo pour récupérer l\'Éclat Primordial !', 'info');
      await S.boss(c, { user: 'LE CORVO', desc: 'Vole au-dessus du sol, lance des éventails de plumes et fond sur ses proies.' });
      if (S.story.vaultEmpty) { G.stand.unlocked.rewind = true; G.stand.dmgMul *= 1.2; G.hud.toast(`Éclat Primordial récupéré ! REMBOBINAGE (${G.input.label('KeyB')}) débloqué. Puissance +20 %.`, 'good'); }
    },
    async (S) => {
      const G = S.G; const c = S.story.actors.corvo;
      await S.talk([
        ['corvo', "Tu frappes comme lui... comme Giuseppe. Il m'a épargné, une fois. Il y a dix ans."],
        ['corvo', "Mon vrai nom est Matteo. Matteo Bellandi. Ma petite sœur écrit pour la Gazzetta. Elle ne sait pas ce que je suis devenu."],
        ['jonas', "...Lucia est ta sœur ?"],
        ['corvo', "Valcourt garde notre mère dans sa villa. Si je n'obéis pas, elle meurt. Si je meurs... au moins, ce sera fini."],
      ], { with: 'corvo' });
      const ch = await S.choice('Le Corvo — Matteo Bellandi — attend ton verdict.', [
        { id: 'forgive', text: 'Lui pardonner : « Aide-moi à libérer ta mère. »', hint: 'Un allié de plus' },
        { id: 'leave', text: 'Le laisser partir sans un mot', hint: 'Ni pardon ni vengeance' },
        { id: 'end', text: 'En finir avec lui', hint: 'Lucia l\'apprendra peut-être...' },
      ], { timer: 15, default: 'leave' });
      S.rep.choose('corvo', ch, 'Sort du Corvo');
      if (ch === 'forgive') { S.flag('corvoForgiven', true); S.rep.addAlly('corvo', 50, 'pardon'); S.rep.addAlly('lucia', 10); S.rep.addKarma(8, 'Pardon'); await S.talk([['corvo', "...Giuseppe avait raison sur toi. Quand tu monteras à la villa, mes ailes seront là."]], { with: 'corvo' }); }
      else if (ch === 'leave') await S.talk([['corvo', "Le silence. C'est presque pire. Adieu, Jourdain."]], { with: 'corvo' });
      else { c.protected = false; c.die(G.player); S.flag('corvoDead', true); S.rep.addKarma(-15, 'Exécution'); S.rep.addAlly('lucia', -30, 'son frère'); await S.talk([['jonas', "(Une plume noire tombe lentement. Elle ne touche jamais le sol.)"]]); }
      if (G.flags.kandaKnows) { await S.talk([['kanda', "(au téléphone) Jonas... pardonne-moi. Ils détiennent ma fille, Aiko. Je leur ai donné l'adresse. Je n'avais pas le choix..."], ['jonas', "On a toujours le choix, Professeur. C'est ce que Nonno disait."]], { cam: false }); S.flag('kandaTraitor', true); }
      // Lucia
      if (G.flags.luciaPublished) {
        await S.talk([['falco', "(au téléphone de Lucia) Ciao, petit soleil. Ta copine journaliste fait un tour dans mon coffre. Autoroute nord, minuit. Viens jouer."], ['jonas', "Si tu la touches..."], ['falco', "Vroum vroum, Jourdain. Vroum vroum."]], { cam: false });
        S.flag('luciaKidnapped', true);
      } else {
        await S.talk([['lucia', "(au téléphone) Jonas ? Mes sources disent qu'un convoi transporte les derniers Éclats vers la villa cette nuit. Autoroute nord. Le chauffeur s'appelle Nico Falco — un Écho, lui aussi."]], { cam: false });
      }
    },
  ] },
  // =============================================================== CHAPITRE 8
  { id: 'c8', letter: 'T', where: 'Garage Tonino', start: { poi: 'garage' }, steps: [
    async (S) => {
      const G = S.G; S.setTime(23.5); S.weather('clear');
      await S.title(8, 'MOTEUR DE MINUIT', 'Autoroute nord, 0 h 00');
      const t = S.spawn('tonino', { look: LOOKS.tonino, x: POI.garage.x + 2, z: POI.garage.z, name: 'Tonino' });
      const car = S.vehicle('sports', POI.garage.x - 4, POI.garage.z - 6, Math.PI / 2, { color: '#ffb400' }); car.hp = car.maxHp = 1600;
      await S.talk([
        ['tonino', "Alors c'est toi, le petit Jourdain. Marco m'a appelé. Tiens : la Saetta GT. Blindée, nitro, et une peinture qui coûte plus cher que ma maison."],
        ['tonino', "Ce Falco... on dit que sa voiture roule sans moteur. Que ses phares rendent fou. Ramène-moi au moins le volant."],
      ], { with: 'tonino' });
      S.objective('Monte dans la Saetta GT', car.pos);
      await S.until(() => G.player.vehicle === car);
      S.music('drive');
      await S.goTo(V(0, -560), 'Rejoins l\'autoroute nord', { radius: 15 });
    },
    async (S) => {
      const G = S.G; S.checkpoint(-20, -548);
      if (!G.player.vehicle) { const car = S.vehicle('sports', -20, -556, Math.PI / 2, { color: '#ffb400' }); car.hp = car.maxHp = 1600; G.vehicles.enter(G.player, car); }
      G.trafficDensity = 0.5;
      const ph = S.vehicle('phantom', 60, -560, Math.PI / 2); ph.hp = ph.maxHp = 1400; ph.npcDriver = { profile: 'enemy' };
      const wp = [V(560, -560), V(560, 400), V(-560, 400), V(-560, -560)];
      routeDriver(G, ph, wp, 34);
      await S.talk([['falco', "(radio) Tu as une jolie voiture, Jourdain. Dommage qu'elle ne tienne pas la route face à MIDNIGHT ENGINE !"]], { cam: false, exitCar: false });
      // voitures fantômes qui foncent sur le joueur
      let spawnT = 4; const ghosts = [];
      const tick = () => {
        spawnT -= 1 / 60;
        if (spawnT <= 0 && ghosts.filter((g) => !g.dead && !g.disposed).length < 3) {
          spawnT = 6; const p = ph.pos.clone().addScaledVector(ph.fwd, -10);
          const g = S.vehicle('phantom', p.x, p.z, ph.heading); g.hp = g.maxHp = 220; ghosts.push(g);
          g.controller = (v, dt) => G.vehicles.driveTo(v, (G.player.vehicle || G.player).pos, dt, { speed: 40 });
          G.fx.pop('FANTÔME!', g.pos.clone().setY(2), 'pop small');
        }
        return false;
      };
      const stop = S.until(tick).catch(() => {});
      await chase(S, ph, { text: 'Détruis la voiture fantôme de Falco (percute-la, frappe avec ton Écho : clic gauche)', name: 'MIDNIGHT ENGINE — voiture fantôme', maxDist: 380 });
      ph.controller = null; ph.burnT = 0; ph.dead = false; ph.hp = 1;
      for (const g of ghosts) if (!g.disposed) g.explode();
      S.story.fpos = ph.pos.clone();
      void stop;
    },
    async (S) => {
      const G = S.G; const p = S.story.fpos || G.player.pos.clone();
      S.checkpoint(p.x + 6, p.z);
      if (G.player.vehicle) G.vehicles.exit(G.player, true);
      G.trafficDensity = 0; G.vehicles.clearTraffic();
      const f = new Falco(G, { look: LOOKS.falco, x: p.x + 2, z: p.z + 3, name: 'Nico Falco' }); S.story.actors.falco = f;
      await S.talk([['falco', "Tu as cassé mon bébé ! Tu sais combien de nuits il m'a fallu pour l'éveiller ?!", { menace: true }], ['jonas', "Rends-moi ce qui ne t'appartient pas, et on n'en parle plus."], ['falco', "Les pleins phares, Jourdain. Personne ne les regarde en face !"]], { with: 'falco' });
      await S.boss(f, { user: 'NICO FALCO', desc: 'Charge comme une voiture lancée et aveugle avec ses phares. Esquive latéralement !' });
      const c = await S.choice('Falco rampe sur l\'asphalte.', [
        { id: 'spare', text: '« Le code de la villa. Et tu disparais. »', hint: 'Une entrée discrète pour l\'assaut final' },
        { id: 'kill', text: 'Finir le travail', hint: 'Il ne nuira plus' },
      ], { timer: 12, default: 'spare' });
      S.rep.choose('falco', c, 'Sort de Falco');
      if (c === 'spare') { await S.talk([['falco', "D'accord, d'accord ! Le portail de service, côté est, code 1-9-9-6. L'année de la pluie d'étoiles. Il est sentimental, le patron."]], { with: 'falco' }); S.flag('falcoCode', true); S.rep.addKarma(4, 'Clémence'); }
      else { f.protected = false; f.die(G.player); S.rep.addKarma(-10, 'Exécution'); S.flag('falcoDead', true); }
      if (G.flags.luciaKidnapped) {
        const lucia = S.spawn('lucia', { look: LOOKS.lucia, x: p.x - 2, z: p.z - 2, name: 'Lucia' });
        await S.talk([['lucia', "Jonas ! Tu es venu... dans un coffre qui sentait l'essence, j'ai eu le temps de réfléchir à ma carrière."], ['lucia', "Merci. Et cette fois, je ne te lâche plus. On finit ça ensemble."]], { with: 'lucia' });
        S.rep.addAlly('lucia', 20, 'sauvetage');
      }
      G.trafficDensity = 1;
      await S.fade(() => { S.setTime(17, false); });
    },
  ] },
  // =============================================================== CHAPITRE 9
  { id: 'c9', letter: 'V', where: 'Café Bizzarro (la veille)', start: { poi: 'cafe' }, steps: [
    async (S) => {
      const G = S.G; S.setTime(17.2); S.weather('clear');
      await S.title(9, 'LA VEILLE', 'Ceux qui répondent présent');
      await S.enter('cafe'); const I = INTERIORS.cafe; S.checkpoint(I.spawn.x, I.spawn.z, I.y, 'cafe');
      S.teleport(I.cx, I.cz + 2, Math.PI, I.y); S.music('sad');
      const F = G.flags; const R = G.rep; const al = {};
      al.marco = R.karma > -40 && R.allies.marco > 20;
      al.lucia = R.allies.lucia >= 40 && !F.corvoDead || (F.luciaKidnapped && R.allies.lucia >= 30);
      al.bastien = !!F.garnierArrested || (R.allies.bastien >= 60 && !F.garnierDead);
      al.moretti = !!F.morettiSpared;
      al.corvo = !!F.corvoForgiven;
      al.famiglia = !!F.gangAllied && !F.betrayedGang;
      F.finalAllies = al;
      const spots = [[-3, -1], [3, -1], [-5, 2], [5, 2], [-1.5, -2.5], [1.5, -2.5]]; let k = 0;
      const place = (key, look, name) => { const [x, z] = spots[k++]; return S.spawn(key, { look, x: I.cx + x, z: I.cz + z, y: I.y, name }); };
      if (al.marco) place('marco', LOOKS.marco, 'Marco');
      if (al.lucia) place('lucia', LOOKS.lucia, 'Lucia');
      if (al.bastien) place('bastien', LOOKS.bastien, 'Bastien');
      if (al.moretti) place('moretti', LOOKS.moretti, 'Moretti');
      if (al.corvo) place('corvo', LOOKS.corvo, 'Le Corvo');
      if (al.famiglia) place('serpente', LOOKS.serpente, 'Don Serpente');
      const lines = [['narr', "Le Café Bizzarro, une heure avant le coucher du soleil. Demain, Valcourt forgera la Couronne. Ce soir, on compte ceux qui restent."]];
      if (al.marco) lines.push(['marco', F.toroHp !== undefined && F.toroHp < 0.4 ? "J'ai vu l'état de ma Toro, JoJo. ...On en reparlera si on survit. Je viens quand même." : "Ton grand-père était mon meilleur ami. Je ne laisserai pas son petit-fils monter seul là-haut."]);
      else lines.push(['narr', R.karma <= -40 ? "Marco n'est pas venu. Sur le comptoir, un mot : « Je ne te reconnais plus, JoJo. »" : "Marco est resté derrière son comptoir. Il n'a pas eu le courage. Personne ne lui en veut."]);
      if (al.lucia) lines.push(['lucia', F.corvoForgiven ? "Matteo m'a tout raconté. Tu as épargné mon frère. Je te dois... tout. Allons chercher notre mère." : "J'ai mon appareil, mon calepin et une batte de baseball. La Gazzetta couvrira la chute de Valcourt en direct."]);
      else lines.push(['narr', F.corvoDead ? "Lucia a appris ce qui est arrivé à son frère. Elle n'est pas venue." : "Lucia n'a pas répondu à tes messages."]);
      if (al.bastien) lines.push(['bastien', "J'ai quatre agents honnêtes et un mandat signé par la seule juge que Valcourt n'a pas achetée. On vous suit."]);
      if (al.moretti) lines.push(['moretti', "Ma fille va mieux. Grâce à toi. Ce soir, Valcourt va découvrir ce que la rouille fait à ses grilles dorées."]);
      if (al.corvo) lines.push(['corvo', "Mes corbeaux surveillent la villa depuis l'aube. Trente gardes. Un seul homme qui compte."]);
      if (al.famiglia) lines.push(['serpente', "La Famiglia tient ses promesses, ragazzo. Mes hommes bloqueront la route. Après ce soir, on parlera de l'avenir... de NOTRE ville."]);
      if (!F.kandaTraitor) { lines.push(['narr', "Un colis du Professeur Kanda : un bracelet de météorite poli. « Il amplifiera ton Écho. Bonne chance. — H.K. »"]); }
      else lines.push(['narr', "Un message du Professeur Kanda : le plan de la villa, et un seul mot : « Pardon. »"]);
      await S.talk(lines, { cam: false });
      if (!F.kandaTraitor) { G.stand.dmgMul *= 1.1; G.hud.toast('Bracelet de Kanda : puissance +10 %', 'good'); }
      const n = Object.values(al).filter(Boolean).length;
      G.hud.toast(`Alliés pour l'assaut final : ${n}`, n >= 3 ? 'good' : 'bad');
      const c = await S.choice("Comment attaquer la villa Valcourt ?", [
        { id: 'front', text: 'Assaut frontal par le grand portail', hint: 'Plus de gardes' },
        { id: 'back', text: 'Le portail de service (code 1996)', hint: F.falcoCode ? 'Grâce à Falco' : 'Code inconnu', disabled: !F.falcoCode },
      ]);
      S.flag('assault', c);
      await S.talk([['jonas', "Le soleil se couche dans une heure. Pour Nonno. Pour Porto Fiamma. On y va.", { pose: 'doigt' }]], { cam: false });
      G.player.model.setPose(null);
      S.objective('Sors du café'); await S.until(() => !G.interiorActive);
    },
    async (S) => {
      const G = S.G; S.checkpoint(POI.cafe.x - 3, POI.cafe.z);
      S.setTime(18.6); S.music('drive');
      const car = S.vehicle('muscle', -76, -32, 0, { color: '#e8b030' });
      await S.goTo(V(0, -800, 46), 'Monte jusqu\'à la Villa Valcourt par la route du Monte Crepuscolo', { radius: 14 });
      void car;
    },
  ] },
  // =============================================================== CHAPITRE 10
  { id: 'c10', letter: '☠', where: 'Villa Valcourt', start: { poi: 'villa' }, steps: [
    async (S) => {
      const G = S.G; S.setTime(19.4); S.weather('clear'); G.populationDensity = 0; G.trafficDensity = 0;
      await S.title(10, 'CRÉPUSCULE ÉTERNEL', 'Le soleil ne se couchera pas ce soir');
      if (G.player.vehicle) G.vehicles.exit(G.player, true);
      const yb = 47; const F = G.flags; const al = F.finalAllies || {};
      S.teleport(F.assault === 'back' ? 46 : 0, -808, Math.PI, yb + 0.1);
      S.checkpoint(F.assault === 'back' ? 46 : 0, -808, yb + 0.1);
      // alliés
      const allyLooks = { marco: LOOKS.marco, lucia: LOOKS.lucia, bastien: LOOKS.bastien, moretti: LOOKS.moretti, corvo: LOOKS.corvo };
      let i = 0;
      for (const key of Object.keys(allyLooks)) if (al[key]) { const n = S.spawn(key, { look: allyLooks[key], x: (i % 2 ? 3 : -3) + (F.assault === 'back' ? 46 : 0), z: -806 + i, y: yb, name: key, hp: 240, dmg: 12 }); S.ally(n); n.maxHp = n.hp = 240; i++; }
      if (al.famiglia) for (let k = 0; k < 3; k++) { const n = S.spawn(null, { profile: 'thug', x: -6 + k * 6, z: -804, y: yb, hp: 120, weapon: 'gun' }); S.ally(n); }
      if (al.bastien) for (let k = 0; k < 2; k++) { const n = S.spawn(null, { profile: 'police', x: 6 + k * 2, z: -804, y: yb, hp: 120, weapon: 'gun' }); S.ally(n); }
      S.music('combat');
      const wave = (n, guns) => { const out = []; for (let k = 0; k < n; k++) out.push({ x: frand(-40, 40), z: frand(-850, -828), y: yb, look: goon(), gun: k < guns, hp: 90, dmg: 9 }); return S.enemies(out); };
      const waves = F.assault === 'back' ? [[5, 2], [6, 3]] : [[6, 2], [7, 3], [7, 4]];
      let w = 1;
      for (const [n, g] of waves) { await S.fight(wave(n, g), `Assaut de la villa — vague ${w++}/${waves.length}`, { after: 'combat' }); }
      if (F.garnierPuppet) {
        const g = S.spawn('garnier', { look: LOOKS.garnier, x: 0, z: -812, y: yb, name: 'Garnier' });
        await S.talk([['garnier', "Surprise, Jourdain. Le chantage, ça marche dans les deux sens. Valcourt paie mieux que toi !"]], { with: 'garnier' });
        G.npcs.remove(g);
        const cops = []; for (let k = 0; k < 5; k++) cops.push({ x: frand(-20, 20), z: -812, y: yb, look: { ...LOOKS.garnier, shirt: '#1a2a4f', coat: null, hat: 'police' }, gun: true, hp: 100 });
        await S.fight(S.enemies(cops), 'Les policiers corrompus de Garnier !');
      }
    },
    async (S) => {
      const G = S.G; const yb = 47; S.checkpoint(0, -812, yb + 0.1);
      S.setTime(19.75); G.env.locked = true;
      const v = new Valcourt(G, { look: LOOKS.valcourt, x: 0, z: -840, y: yb, name: 'Dorian Valcourt', extraPhase: !!G.flags.miraEscaped, hp: G.flags.fragmentTaken ? 1150 : 1300 }); S.story.actors.valcourt = v;
      v.yaw = 0; S.music('menace'); G.renderer.u.uMenace.value = 0.5;
      await S.talk([
        ['valcourt', "Jonas Jourdain. Tu as les yeux de ton grand-père. Le même regard têtu, la même lumière inutile.", { menace: true }],
        ['jonas', "Tu l'as tué. Ton meilleur ami."],
        ['valcourt', "Giuseppe est mort de vieillesse, petit. De vieillesse ! Tu sais ce que c'est, voir un homme qu'on admire se faner, année après année ?"],
        ['valcourt', "La météorite nous a offert l'éternité, et lui l'a enterrée sous une cheminée. Moi, je vais l'offrir à cette ville. Un coucher de soleil qui ne finit jamais."],
        ['valcourt', "Plus de nuit. Plus de peur. Plus de fin. Seulement moi, et la lumière du soir — pour toujours.", { menace: true }],
        ['jonas', "Le coucher de soleil est beau parce qu'il finit, Dorian. Nonno me l'a appris. Mon Écho aussi."],
        ['valcourt', "Alors voyons si ton heure dorée peut survivre à mon CRÉPUSCULE ÉTERNEL !", { menace: true }],
      ], { with: 'valcourt' });
      G.hud.toast(`Quand Valcourt arrête le temps, active L'HEURE DORÉE (${G.input.label('KeyG')}) pour pouvoir bouger !`, 'info');
      await S.boss(v, { user: 'DORIAN VALCOURT', desc: 'Téléportation, couteaux, et l\'arrêt du crépuscule : le temps se fige pour tous... sauf pour lui.' });
    },
    async (S) => {
      const G = S.G; const v = S.story.actors.valcourt; const F = G.flags; const R = G.rep;
      G.timeStop = 0; G.renderer.u.uMenace.value = 0; S.music('sad');
      await S.talk([
        ['valcourt', "Le soleil... se couche ? Non... Je sens le froid... Giuseppe... c'est ça que tu ressentais ?"],
        ['narr', "Sur la terrasse, la Couronne du Crépuscule roule jusqu'à tes pieds. Elle brille de tous les Éclats volés. Elle murmure ton nom."],
        ['voice', "Tu pourrais tout réparer, Jonas. Tout protéger. Pour toujours. Il suffit de la porter."],
      ], { with: 'valcourt' });
      const c = await S.choice('La Couronne du Crépuscule. Le destin de Porto Fiamma.', [
        { id: 'destroy', text: 'DÉTRUIRE la Couronne', hint: 'Que la nuit revienne' },
        { id: 'wear', text: 'PORTER la Couronne', hint: 'Le pouvoir absolu' },
        { id: 'spare', text: 'Épargner Dorian et le livrer à la justice', hint: 'Que la vérité soit jugée' },
      ]);
      R.choose('final', c, 'Le choix final');
      const allies = allyCount(G);
      let end;
      if (c === 'wear') end = F.gangAllied && !F.betrayedGang ? 'parrain' : 'roi';
      else if (c === 'spare') end = F.finalAllies?.bastien || F.garnierArrested ? 'justice' : 'echo';
      else end = R.karma <= -40 ? 'exil' : allies >= 3 && R.karma >= 15 ? 'aube' : 'prix';
      F.ending = end;
      await ENDINGS[end](S, v);
      await credits(S, end);
    },
  ] },
];

// ======================== FINS ========================
const ENDING_META = {
  aube: ['L\'AUBE DORÉE', 'Fin 1/7 — La meilleure fin'],
  prix: ['LE PRIX DE L\'AUBE', 'Fin 2/7 — Le sacrifice'],
  exil: ['L\'EXIL', 'Fin 3/7 — Le héros que personne n\'attendait'],
  roi: ['LE ROI DU CRÉPUSCULE', 'Fin 4/7 — La chute'],
  parrain: ['LE PARRAIN DORÉ', 'Fin 5/7 — La couronne de l\'ombre'],
  justice: ['JUSTICE', 'Fin 6/7 — Le procès du siècle'],
  echo: ['LE DERNIER ÉCHO', 'Fin 7/7 — À suivre...'],
};
const ENDINGS = {
  async aube(S) {
    const G = S.G; G.stand.toggle(true); G.stand.wantBarrage = true;
    await S.talk([['jonas', "Il est l'heure, Dorian. L'heure de dormir.", { menace: true }]]);
    G.stand.wantBarrage = false; G.renderer.u.uFlash.value = 1; G.audio.play('explosion', { vol: 1 }); G.audio.play('goldenHour', { vol: 1 });
    S.setTime(19.9, false); G.env.timeSpeed = 1 / 6;
    await S.talk([
      ['narr', "La Couronne éclate en mille étincelles d'or. Pour la première fois depuis des mois, le soleil se couche vraiment sur Porto Fiamma."],
      ['narr', "Les Éclats, privés de leur cœur, s'éteignent un à un. Les Échos de la ville s'endorment... tous, sauf un. Golden Hour reste, plus faible, mais là."],
      ['narr', "Ta mère et celle de Matteo sont libérées de la cave de la villa. Bastien obtient enfin ses procès. Lucia publie l'article de sa vie."],
      ['narr', "Et chaque soir, au Café Bizzarro, Marco sert deux espressos serrés. Un pour toi. Un pour Giuseppe."],
      ['jonas', "Bonne nuit, Nonno. Demain, il fera jour."],
    ], { cam: false });
    G.audio.setMood('victory');
  },
  async prix(S) {
    const G = S.G; G.stand.toggle(true);
    await S.talk([
      ['jonas', "Je vais la détruire. Mais elle est trop puissante... Je dois la briser de l'intérieur."],
      ['voice', "Si tu fais ça, Jonas, je disparaîtrai. Et une part de toi avec moi."],
      ['jonas', "Alors on disparaîtra ensemble. Comme un vrai coucher de soleil."],
    ], { cam: false });
    G.renderer.u.uFlash.value = 1; G.audio.play('explosion', { vol: 1 });
    await S.talk([
      ['narr', "La Couronne se brise. Golden Hour s'éteint dans un dernier éclat. Jonas se réveille trois jours plus tard à l'Hôpital San Marco."],
      ['narr', "Il n'entend plus la voix dorée. La tache en forme de comète sur sa nuque a pâli. La ville est sauvée, mais il a combattu presque seul — et ça se voit sur son visage."],
      ['narr', "Parfois, au coucher du soleil, il croit sentir une présence derrière son épaule droite. Puis plus rien."],
    ], { cam: false });
    G.flags.standAwakened = true;
  },
  async exil(S) {
    const G = S.G;
    await S.talk([
      ['narr', "Tu brises la Couronne. Valcourt tombe. Porto Fiamma est libre."],
      ['narr', "Mais la ville se souvient aussi des innocents blessés, des exécutions, de la peur dans les rues. Pour les journaux, tu n'es qu'un monstre de plus, juste un peu plus fort que l'ancien."],
      ['narr', "Au petit matin, tu prends la route de la côte, seul, ton manteau sur l'épaule. Personne ne te remercie. Personne ne te retient."],
      ['jonas', "J'ai sauvé une ville qui me déteste. ...C'est peut-être ce que je méritais."],
    ], { cam: false });
  },
  async roi(S) {
    const G = S.G; G.renderer.u.uMenace.value = 1; S.music('menace');
    await S.talk([
      ['narr', "Tu poses la Couronne sur ta tête. Une chaleur infinie t'envahit. Golden Hour se met à hurler, puis se tait."],
      ['jonas', "Je comprends, maintenant. Pourquoi il voulait que ça ne finisse jamais.", { menace: true }],
      ['narr', "Le soleil s'arrête au bord de l'horizon. Il ne bougera plus. Porto Fiamma vit désormais dans un éternel soir doré, sous le regard de son nouveau maître."],
      ['narr', "Dans les ruines de la villa, Dorian Valcourt rit doucement. « Bienvenue, Jourdain. Tu verras. On s'habitue à tout. »"],
    ], { cam: false });
  },
  async parrain(S) {
    const G = S.G; G.renderer.u.uMenace.value = 0.7;
    await S.talk([
      ['narr', "Tu portes la Couronne. Le Don Serpente s'incline le premier. Puis ses hommes. Puis la ville."],
      ['serpente', "Je t'avais dit qu'on parlerait de l'avenir, ragazzo. Il est à toi. À NOUS."],
      ['narr', "Le Café Bizzarro devient le siège du Parrain Doré. Le crime n'a jamais été aussi bien organisé, la ville jamais aussi calme... ni aussi silencieuse."],
      ['jonas', "Nonno disait que la vraie force, c'est ce qu'on choisit d'en faire. J'ai choisi. Qu'on ne me demande pas si j'ai bien choisi."],
    ], { cam: false });
  },
  async justice(S, v) {
    const G = S.G;
    S.spawn('bastien', { look: LOOKS.bastien, x: v.pos.x + 2, z: v.pos.z + 2, y: v.pos.y, name: 'Bastien' });
    await S.talk([
      ['bastien', "Dorian Valcourt, vous êtes en état d'arrestation pour meurtres, corruption, enlèvements... la liste fait douze pages."],
      ['valcourt', "Une prison ne peut pas retenir un Écho, inspecteur."],
      ['jonas', "La Couronne, si. On la scellera avec les Éclats. Sous la garde de quelqu'un qui n'en veut pas."],
      ['narr', "Le procès de Valcourt dure huit mois et fait la une de toute l'Europe. Lucia en tire un livre. Bastien devient commissaire."],
      ['narr', "La Couronne repose dans un coffre sous le Café Bizzarro. Marco s'assoit dessus tous les matins pour boire son café. « Le meilleur garde du monde », dit-il."],
    ], { cam: false });
  },
  async echo(S, v) {
    const G = S.G;
    await S.talk([
      ['jonas', "Je ne suis pas un bourreau. La justice te jugera, Dorian."],
      ['narr', "Mais personne n'est là pour l'emmener. Pas de police honnête, pas de témoin. Juste toi, lui, et le soir."],
      ['narr', "Le temps d'un battement de cils, l'air se fige. Quand il reprend, Valcourt a disparu. Et la Couronne avec lui."],
      ['voice', "Il reviendra, Jonas. Les crépuscules reviennent toujours. Mais l'aube aussi."],
      ['jonas', "Alors je l'attendrai."],
    ], { cam: false });
  },
};

async function credits(S, end) {
  const G = S.G; const R = G.rep; const [t, sub] = ENDING_META[end];
  G.audio.setMood('credits');
  await G.hud.card(`<div class="ending"><small>${sub}</small><h1>${t}</h1></div>`, 5, 'chapter');
  const allies = Object.entries(G.flags.finalAllies || {}).filter(([, v]) => v).map(([k]) => ({ marco: 'Marco', lucia: 'Lucia', bastien: 'Bastien', moretti: 'Moretti', corvo: 'Le Corvo', famiglia: 'Famiglia Serpente' }[k])).join(', ') || 'aucun';
  const choices = R.choices.map((c) => `<li>${c.label} : <b>${String(c.value)}</b></li>`).join('');
  const mins = Math.round(R.stats.playTime / 60);
  await G.hud.card(`<div class="stats"><h2>BILAN</h2><p>Titre : <b>${R.title}</b> · Honneur : <b>${Math.round(R.karma)}</b> · Célébrité : <b>${Math.round(R.fame)}</b></p><p>Alliés au combat final : <b>${allies}</b></p><p>Ennemis vaincus : ${R.stats.enemies} · Innocents tués : ${R.stats.civKills} · Policiers tués : ${R.stats.copKills} · Poses : ${R.stats.poses} · Temps de jeu : ${mins} min</p><ul>${choices}</ul><p class="tbc">Rejoue pour découvrir les 7 fins. Tes choix comptent.</p></div>`, 14, 'statscard');
  await G.hud.card(`<div class="credits"><h1>L'ÉCHO DORÉ</h1><p>Une aventure bizarre à Porto Fiamma</p><p>Conception, programmation, monde, personnages, musique et sons générés procéduralement.</p><p>Moteur : Three.js (licence MIT)</p><p class="tbc">Merci d'avoir joué. La ville reste ouverte : continue d'explorer !</p></div>`, 8, 'chapter');
  G.env.locked = false; G.populationDensity = 1; G.trafficDensity = 1; G.env.timeSpeed = 1 / 60;
  G.flags.gameComplete = true;
}
export { nodePos, gridPath };
