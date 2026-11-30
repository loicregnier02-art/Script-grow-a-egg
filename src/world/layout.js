// Plan de la ville de PORTO FIAMMA : grille routière, quartiers et lieux importants.
import { smoothstep, fbm, clamp } from '../core/util.js';

export const XS = [-560, -480, -400, -320, -240, -160, -80, 0, 80, 160, 240, 320, 400, 480, 560];
export const ZS = [-560, -480, -400, -320, -240, -160, -80, 0, 80, 160, 240, 320, 400];
export const SEA_LEVEL = -0.6;

export function roadWidthX(i) { return i === 0 || i === XS.length - 1 ? 20 : 14; }
export function roadWidthZ(j) { return j === 0 ? 20 : j === ZS.length - 1 ? 18 : 14; }
export function isHighwayX(i) { return i === 0 || i === XS.length - 1; }
export function isHighwayZ(j) { return j === 0; }

export const DISTRICTS = {
  downtown: { name: 'Centre — Piazza Lumière', color: '#f4c95d' },
  commercial: { name: 'Via Mercato', color: '#ff7a59' },
  residential: { name: 'Colline Rosa', color: '#e58fb1' },
  industrial: { name: 'Docks Morriconi', color: '#8fa3b8' },
  beach: { name: 'Costa Azzurra', color: '#5ec8e5' },
  outskirts: { name: 'Périphérie', color: '#9bc472' },
  mountain: { name: 'Monte Crepuscolo', color: '#b58b5e' },
  forest: { name: 'Bosco Nero', color: '#4f8a4b' },
  port: { name: 'Port de Porto Fiamma', color: '#7fb0d6' },
};

export function cellDistrict(i, j) {
  const cx = (XS[i] + XS[i + 1]) / 2, cz = (ZS[j] + ZS[j + 1]) / 2;
  if (i === 0 || i === XS.length - 2 || j === 0) return 'outskirts';
  if (Math.abs(cx) < 200 && cz > -240 && cz < 200) return 'downtown';
  if (cz > 200 && cx > 0) return 'industrial';
  if (cz > 280 && cx < 0) return 'beach';
  if (cx >= 200 && cz <= 200) return 'commercial';
  if (cx <= -200) return 'residential';
  if (cz <= -240) return cx < 0 ? 'residential' : 'commercial';
  return 'residential';
}

export function districtAt(x, z) {
  if (z < -575) return 'mountain';
  if (x < -575 || x > 575) return 'forest';
  if (z > 405) return x > 20 ? 'port' : 'beach';
  const i = XS.findIndex((v, k) => x >= v && x < XS[k + 1]);
  const j = ZS.findIndex((v, k) => z >= v && z < ZS[k + 1]);
  if (i < 0 || j < 0) return 'outskirts';
  return cellDistrict(i, j);
}

// Blocs spéciaux (lieux de l'histoire)
export const PARKS = [[-120, 120], [280, -280], [-440, -440], [-200, -360]];
export const isPark = (cx, cz) => PARKS.some(([a, b]) => Math.abs(a - cx) < 1 && Math.abs(b - cz) < 1);

// Points d'intérêt (positions sur le trottoir devant les portes)
export const POI = {
  apartment: { x: -280, z: 9, name: 'Appartement de Jonas', icon: '⌂' },
  cafe: { x: -89, z: -40, name: 'Café Bizzarro', icon: '☕' },
  plaza: { x: -40, z: -40, name: 'Piazza Lumière', icon: '★' },
  tower: { x: 22, z: -40, name: "Torre dell'Eco", icon: '♜' },
  observatory: { x: 680, z: -332, name: 'Observatoire Kanda', icon: '✦' },
  docks: { x: 300, z: 418, name: 'Docks Morriconi', icon: '⚓' },
  beach: { x: -200, z: 418, name: 'Promenade Costa Azzurra', icon: '☀' },
  ferris: { x: -110, z: 440, name: 'Grande Roue', icon: '◎' },
  mall: { x: 360, z: -71, name: 'Galleria Specchio', icon: '◆' },
  restaurant: { x: 200, z: 89, name: 'Ristorante La Serpe', icon: '♠' },
  police: { x: 120, z: 89, name: 'Commissariat Central', icon: '✚' },
  grandpa: { x: -409, z: -200, name: 'Maison Jourdain', icon: '❖' },
  villa: { x: 0, z: -835, name: 'Villa Valcourt', icon: '☠' },
  garage: { x: 120, z: 249, name: 'Garage Tonino', icon: '⚙' },
  boutique: { x: 280, z: -71, name: 'Boutique Stile', icon: '✂' },
  shop: { x: 440, z: 9, name: 'Épicerie Pesce', icon: '€' },
  gas1: { x: -520, z: -40, name: 'Station Fiamma Ouest', icon: '⛽' },
  gas2: { x: 520, z: 200, name: 'Station Fiamma Est', icon: '⛽' },
  lighthouse: { x: 540, z: 468, name: 'Phare', icon: '☼' },
  hospital: { x: -40, z: 89, name: 'Hôpital San Marco', icon: '✚' },
};

// Route : vrai si (x,z) est sur la chaussée de la grille
export function onRoad(x, z) {
  if (x < -572 || x > 572 || z < -572 || z > 411) return false;
  const lx = ((x + 560) % 80 + 80) % 80, lz = ((z + 560) % 80 + 80) % 80;
  const ix = Math.round((x + 560) / 80), iz = Math.round((z + 560) / 80);
  const hwx = (ix === 0 || ix === XS.length - 1 ? 10 : 7), hwz = (iz === 0 ? 10 : iz === ZS.length - 1 ? 9 : 7);
  const dx = Math.min(lx, 80 - lx), dz = Math.min(lz, 80 - lz);
  const inX = dx <= hwx && z >= -570 && z <= 409, inZ = dz <= hwz && x >= -570 && x <= 570;
  return inX || inZ;
}

// ----- Route de montagne vers la villa -----
export const MOUNTAIN_ROAD = [
  [0, -566], [30, -600], [70, -630], [40, -665], [-30, -690], [-70, -720], [-20, -750], [40, -770], [20, -800], [0, -815],
];
const MR_H0 = 0, MR_H1 = 47;
// échantillonnage fin de la route pour les requêtes de distance
export const MR_SAMPLES = (() => {
  const pts = []; const P = MOUNTAIN_ROAD;
  const cat = (p0, p1, p2, p3, t) => { const t2 = t * t, t3 = t2 * t; return 0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3); };
  for (let i = 0; i < P.length - 1; i++) {
    const p0 = P[Math.max(0, i - 1)], p1 = P[i], p2 = P[i + 1], p3 = P[Math.min(P.length - 1, i + 2)];
    for (let k = 0; k < 12; k++) { const t = k / 12; pts.push([cat(p0[0], p1[0], p2[0], p3[0], t), cat(p0[1], p1[1], p2[1], p3[1], t)]); }
  }
  pts.push(P[P.length - 1]);
  let L = 0; const out = [];
  for (let i = 0; i < pts.length; i++) { if (i) L += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); out.push({ x: pts[i][0], z: pts[i][1], s: L }); }
  for (const p of out) p.h = MR_H0 + (MR_H1 - MR_H0) * smoothstep(0, 1, p.s / L) ;
  return out;
})();
export function mountainRoadInfo(x, z) {
  let best = 1e9, bh = 0, bi = 0;
  for (let i = 0; i < MR_SAMPLES.length - 1; i++) {
    const a = MR_SAMPLES[i], b = MR_SAMPLES[i + 1];
    const abx = b.x - a.x, abz = b.z - a.z; const l2 = abx * abx + abz * abz;
    let t = ((x - a.x) * abx + (z - a.z) * abz) / l2; t = clamp(t, 0, 1);
    const px = a.x + abx * t, pz = a.z + abz * t; const d = Math.hypot(x - px, z - pz);
    if (d < best) { best = d; bh = a.h + (b.h - a.h) * t; bi = i; }
  }
  return { d: best, h: bh, i: bi };
}

// ----- Relief -----
function rawHeight(x, z) {
  let h = 0;
  // montagne au nord
  const m = smoothstep(-575, -720, z);
  if (m > 0) h += m * (30 + fbm(x * 0.005 + 3, z * 0.005, 5) * 70 + Math.abs(x) * 0.06);
  // collines boisées est/ouest
  const ax = Math.abs(x);
  const s = smoothstep(585, 720, ax) * smoothstep(420, 330, z);
  if (s > 0) h += s * (6 + fbm(x * 0.008, z * 0.008 + 7, 4) * 55);
  // plage et fonds marins au sud
  if (z > 405) {
    if (x < 20) h = Math.min(h, -smoothstep(430, 620, z) * 7);
    else h = z < 482 ? 0 : -9;
    if (x > 560) h = Math.min(h, -smoothstep(482, 520, z) * 9);
  }
  if (z > 660) h = Math.min(h, -9);
  return h;
}
const VILLA = { x: 0, z: -850, r: 78, h: 47 };
export function terrainHeight(x, z) {
  // ville totalement plate
  if (x > -578 && x < 578 && z > -578 && z < 409) return onRoad(x, z) ? 0 : 0.14;
  let h = rawHeight(x, z);
  // plateau de la villa
  const dv = Math.hypot(x - VILLA.x, z - VILLA.z);
  if (dv < VILLA.r + 40) h = h + (VILLA.h - h) * smoothstep(VILLA.r + 40, VILLA.r, dv);
  // aplanissement le long de la route de montagne
  if (z < -560 && z > -830 && x > -120 && x < 120) {
    const r = mountainRoadInfo(x, z);
    if (r.d < 26) h = h + (r.h - h) * smoothstep(26, 7, r.d);
  }
  // l'observatoire (colline est)
  const dob = Math.hypot(x - 680, z - 330 * -1);
  if (dob < 70) h = h * smoothstep(40, 70, dob);
  // bretelle vers l'observatoire
  if (x > 560 && x < 700) { const dz = Math.abs(z + 320); if (dz < 30) h = h * smoothstep(9, 30, dz); }
  return h;
}
export const OBS_PLATEAU = { x: 680, z: -330 };
