// Personnage humanoïde procédural : squelette hiérarchique, vêtements, coiffures, visage manga,
// contours encrés optionnels, et animations procédurales (marche, course, saut, coups, poses dramatiques...).
import * as THREE from 'three';
import { damp, lerp, clamp } from '../core/util.js';
import { faceTex } from '../gfx/textures.js';

const matCache = new Map();
export function mat(color, opts = {}) {
  const k = color + JSON.stringify(opts);
  if (!matCache.has(k)) matCache.set(k, new THREE.MeshStandardMaterial({ color, roughness: opts.rough ?? 0.75, metalness: opts.metal ?? 0, ...opts.extra }));
  return matCache.get(k);
}
const geoCache = new Map();
function capsule(r, l, seg = 8) {
  const k = 'c' + r + '_' + l + '_' + seg;
  if (!geoCache.has(k)) { const g = new THREE.CapsuleGeometry(r, l, 4, seg); g.translate(0, -l / 2 - r * 0.6, 0); geoCache.set(k, g); }
  return geoCache.get(k);
}
function cached(k, f) { if (!geoCache.has(k)) geoCache.set(k, f()); return geoCache.get(k); }

let outlineMat = null;
function getOutlineMat(color = 0x0a0608, thick = 0.018) {
  const k = 'ol' + color + thick;
  if (matCache.has(k)) return matCache.get(k);
  const m = new THREE.MeshBasicMaterial({ color, side: THREE.BackSide });
  m.onBeforeCompile = (sh) => { sh.vertexShader = sh.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>\ntransformed += normal * ${thick.toFixed(4)};`); };
  matCache.set(k, m); return m;
}

export const SKINS = ['#f1c9a5', '#e0ac85', '#c68863', '#8d5a3b', '#5c3a26', '#f6d8bf', '#d9a37c'];
export const HAIRS = ['#1b1210', '#3b2416', '#6b4423', '#a8743a', '#d8b46a', '#2a2a2a', '#7a1f1f', '#c9c9c9'];
export const CLOTHES = ['#2f4f6f', '#7a2d2d', '#2d5a3d', '#d6c7a1', '#3c3c44', '#e8e4dc', '#9b6a2f', '#4a3a6a', '#1e1e24', '#b8463a', '#cf8f2e', '#5a7d8c', '#e2a0b0'];

const POSES = {
  // poses "bizarres" (rotations en radians) — originales, inspirées du théâtre et de la mode
  defi: { spine: [-0.25, 0.5, 0.1], chest: [-0.1, 0.4, 0.15], head: [0.2, -0.6, 0.2], rSh: [-2.9, 0, -0.3], rEl: [-1.9, 0, 0], lSh: [-0.6, 0, 1.2], lEl: [-1.2, 0, 0], lHip: [0.1, 0, 0.25], rHip: [-0.35, 0, -0.1], rKn: [0.5, 0, 0], hipsY: -0.03 },
  torsion: { spine: [0.05, -0.9, -0.2], chest: [0, -0.5, 0.25], head: [-0.2, 1.1, 0], rSh: [-2.7, 0, 0.7], rEl: [-1.6, 0, 0], lSh: [-2.6, 0, -0.8], lEl: [-1.7, 0, 0], lHip: [-0.2, 0, 0.1], lKn: [0.6, 0, 0], rHip: [0.15, 0, -0.15], hipsY: -0.06 },
  doigt: { spine: [-0.1, -0.3, 0], chest: [0, -0.3, 0], head: [-0.1, 0.4, -0.15], rSh: [-1.55, 0, -0.2], rEl: [0, 0, 0], lSh: [0.2, 0, 0.35], lEl: [-2.2, 0, 0], lHip: [0, 0, 0.2], rHip: [0, 0, -0.2], hipsY: 0 },
  elegance: { spine: [-0.15, 0.3, -0.2], chest: [-0.1, 0.2, -0.15], head: [0.25, -0.4, 0.3], rSh: [-0.3, 0, -0.9], rEl: [-2.3, 0, 0], lSh: [-2.4, 0.4, 0.2], lEl: [-2.4, 0, 0], lHip: [-0.25, 0, -0.15], lKn: [0.3, 0, 0], rHip: [0.1, 0, 0.05], hipsY: -0.02 },
  menace: { spine: [0.15, 0, 0], chest: [0.1, 0, 0], head: [0.3, 0, 0], rSh: [0.1, 0, -0.25], rEl: [-0.3, 0, 0], lSh: [0.1, 0, 0.25], lEl: [-0.3, 0, 0], hipsY: 0 },
  sit: { lHip: [-1.5, 0, 0.05], rHip: [-1.5, 0, -0.05], lKn: [1.5, 0, 0], rKn: [1.5, 0, 0], rSh: [-0.4, 0, -0.1], rEl: [-0.6, 0, 0], lSh: [-0.4, 0, 0.1], lEl: [-0.6, 0, 0], hipsY: -0.48 },
  drive: { lHip: [-1.4, 0, 0.1], rHip: [-1.4, 0, -0.1], lKn: [1.2, 0, 0], rKn: [1.2, 0, 0], rSh: [-1.1, 0, -0.1], rEl: [-0.5, 0, 0], lSh: [-1.1, 0, 0.1], lEl: [-0.5, 0, 0], hipsY: -0.45 },
  cower: { spine: [0.6, 0, 0], chest: [0.3, 0, 0], head: [0.4, 0, 0], rSh: [-2.6, 0, 0.6], rEl: [-2.2, 0, 0], lSh: [-2.6, 0, -0.6], lEl: [-2.2, 0, 0], lHip: [-1.2, 0, 0.2], rHip: [-1.2, 0, -0.2], lKn: [2.1, 0, 0], rKn: [2.1, 0, 0], hipsY: -0.5 },
  phone: { rSh: [-1.3, 0, -0.1], rEl: [-1.0, 0, 0], lSh: [-1.2, 0, 0.1], lEl: [-1.1, 0, 0], head: [0.25, 0, 0] },
  call: { rSh: [-0.5, 0, -0.5], rEl: [-2.5, 0, 0], head: [0.1, 0.2, 0.1] },
  guard: { spine: [0.1, 0.2, 0], rSh: [-1.0, 0, -0.2], rEl: [-2.0, 0, 0], lSh: [-1.2, 0, 0.2], lEl: [-2.1, 0, 0], lHip: [-0.2, 0, 0.1], rHip: [0.2, 0, -0.1], lKn: [0.3, 0, 0], rKn: [0.3, 0, 0], hipsY: -0.05 },
  hands_up: { rSh: [-2.9, 0, -0.3], rEl: [-0.3, 0, 0], lSh: [-2.9, 0, 0.3], lEl: [-0.3, 0, 0] },
  kneel: { spine: [0.3, 0, 0], head: [0.4, 0, 0], lHip: [-1.5, 0, 0.1], lKn: [1.6, 0, 0], rHip: [0.2, 0, -0.1], rKn: [2.2, 0, 0], rSh: [0.2, 0, -0.2], lSh: [0.2, 0, 0.2], hipsY: -0.45 },
  aim: { rSh: [-1.55, 0, 0], rEl: [0, 0, 0], lSh: [-1.3, 0, -0.5], lEl: [-0.6, 0, 0], spine: [0, -0.2, 0] },
  work: { spine: [0.5, 0, 0], rSh: [-1.2, 0, 0], rEl: [-0.6, 0, 0], lSh: [-1.2, 0, 0], lEl: [-0.6, 0, 0], lKn: [0.3, 0, 0], rKn: [0.3, 0, 0], hipsY: -0.08 },
  float: { spine: [-0.05, 0, 0], rSh: [0.2, 0, -0.5], rEl: [-0.4, 0, 0], lSh: [0.2, 0, 0.5], lEl: [-0.4, 0, 0], lHip: [-0.15, 0, 0.1], rHip: [0.1, 0, -0.1], lKn: [0.4, 0, 0], rKn: [0.6, 0, 0] },
  dead: { spine: [0, 0, 0], rSh: [-0.4, 0, -1.3], lSh: [-0.2, 0, 1.4], rEl: [-0.3, 0, 0], lEl: [-0.5, 0, 0], lHip: [0, 0, 0.3], rHip: [-0.3, 0, -0.2], rKn: [0.4, 0, 0], head: [0, 0.5, 0] },
};
export const POSE_NAMES = ['defi', 'torsion', 'doigt', 'elegance'];
const JOINTS = ['spine', 'chest', 'neck', 'head', 'lSh', 'lEl', 'rSh', 'rEl', 'lHip', 'lKn', 'rHip', 'rKn'];

export class Humanoid {
  constructor(o = {}) {
    this.o = o; const h = this.h = o.height || 1; const b = o.build || 1; const fem = !!o.female;
    const skin = mat(o.skin || SKINS[0], { rough: 0.6 });
    const shirt = o.stand ? o.standMat : mat(o.shirt || CLOTHES[0], { rough: o.shirtRough ?? 0.8, metal: o.shirtMetal || 0 });
    const pants = o.stand ? o.standMat : mat(o.pants || CLOTHES[4]);
    const shoes = o.stand ? o.standMat : mat(o.shoes || '#1a1a1a', { rough: 0.4 });
    const hairM = mat(o.hair || HAIRS[0], { rough: 0.55 });
    const skinM = o.stand ? o.standMat : skin;
    this.mats = { skin, shirt, pants, shoes, hairM };
    const root = this.root = new THREE.Group();
    const body = this.body = new THREE.Group(); root.add(body);
    const add = (parent, geo, m, x = 0, y = 0, z = 0) => { const me = new THREE.Mesh(geo, m); me.position.set(x, y, z); me.castShadow = true; parent.add(me); return me; };
    const G = (parent, x, y, z) => { const g = new THREE.Group(); g.position.set(x, y, z); parent.add(g); return g; };
    const hipY = 0.95 * h;
    const hips = this.hips = G(body, 0, hipY, 0);
    add(hips, cached('pelvis' + b + fem, () => { const g = new THREE.SphereGeometry(0.17 * b, 12, 8); g.scale(fem ? 1.15 : 1.05, 0.7, 0.75); return g; }), pants);
    const spine = this.spine = G(hips, 0, 0.06, 0);
    add(spine, cached('abd' + b + fem, () => { const g = new THREE.CylinderGeometry(0.15 * b * (fem ? 0.88 : 1), 0.16 * b * (fem ? 1.05 : 1), 0.26 * h, 12); g.translate(0, 0.13 * h, 0); return g; }), shirt);
    const chest = this.chest = G(spine, 0, 0.24 * h, 0);
    add(chest, cached('chest' + b + fem + h, () => { const g = new THREE.SphereGeometry(0.2 * b, 14, 10); g.scale(1.08 * (fem ? 0.92 : 1.08), 1.05 * h, 0.72); g.translate(0, 0.1 * h, 0); return g; }), shirt);
    if (fem) add(chest, cached('bust', () => { const g = new THREE.SphereGeometry(0.075, 8, 6); g.translate(0.07, 0.06, 0.1); const g2 = g.clone(); g2.translate(-0.14, 0, 0); const m = new THREE.BufferGeometry(); return g; }), shirt);
    const neck = this.neck = G(chest, 0, 0.27 * h, 0);
    add(neck, cached('neck', () => { const g = new THREE.CylinderGeometry(0.055, 0.065, 0.12, 8); g.translate(0, 0.04, 0); return g; }), skinM);
    const head = this.head = G(neck, 0, 0.1, 0);
    const headGeo = cached('head' + fem, () => { const g = new THREE.SphereGeometry(0.115, 20, 16); g.scale(fem ? 0.92 : 0.95, 1.12, 1.0); g.translate(0, 0.11, 0); return g; });
    this.headMesh = add(head, headGeo, skinM);
    if (!o.stand && o.face !== false) {
      const ft = faceTex(o.skin || SKINS[0], o.eyes || '#2a1a10', fem);
      const fk = 'faceMat' + (o.skin || SKINS[0]) + (o.eyes || '') + fem; if (!matCache.has(fk)) matCache.set(fk, new THREE.MeshStandardMaterial({ map: ft, roughness: 0.6 })); const fm = matCache.get(fk);
      const face = add(head, cached('face' + fem, () => { const g = new THREE.SphereGeometry(0.1165, 16, 12, -Math.PI * 0.32 + Math.PI / 2 - Math.PI / 2, Math.PI * 0.64, Math.PI * 0.25, Math.PI * 0.45); g.scale(fem ? 0.92 : 0.95, 1.12, 1.0); g.translate(0, 0.11, 0.0015); g.rotateY(0); return g; }), fm);
      face.castShadow = false;
    }
    if (o.stand && o.standEyes) {
      for (const s of [-1, 1]) add(head, cached('seye', () => new THREE.SphereGeometry(0.022, 8, 6)), o.standEyes, s * 0.04, 0.13, 0.1);
    }
    this._hair(head, o.hairStyle || (fem ? 'long' : 'short'), hairM, fem);
    // bras
    const shW = 0.21 * b * (fem ? 0.9 : 1);
    const mkArm = (s) => {
      const sh = G(chest, s * shW, 0.2 * h, 0);
      add(sh, cached('shoulder' + b, () => new THREE.SphereGeometry(0.07 * b, 10, 8)), shirt);
      add(sh, capsule(0.055 * b, 0.2 * h), o.sleeves === false ? skinM : shirt);
      const el = G(sh, 0, -0.29 * h, 0);
      add(el, capsule(0.047 * b, 0.19 * h), o.longSleeves ? shirt : skinM);
      const hand = add(el, cached('hand', () => { const g = new THREE.SphereGeometry(0.05, 8, 6); g.scale(0.8, 1.2, 0.6); g.translate(0, -0.3 * h, 0); return g; }), skinM);
      return [sh, el, hand];
    };
    [this.lSh, this.lEl, this.lHand] = mkArm(1); [this.rSh, this.rEl, this.rHand] = mkArm(-1);
    // jambes
    const mkLeg = (s) => {
      const hp = G(hips, s * 0.095 * b, -0.04, 0);
      add(hp, capsule(0.075 * b, 0.33 * h), pants);
      const kn = G(hp, 0, -0.45 * h, 0);
      add(kn, capsule(0.06 * b, 0.33 * h), o.skirt ? skinM : pants);
      add(kn, cached('foot', () => { const g = new THREE.BoxGeometry(0.1, 0.07, 0.24); g.translate(0, -0.45, 0.05); return g; }), shoes);
      return [hp, kn];
    };
    [this.lHip, this.lKn] = mkLeg(1); [this.rHip, this.rKn] = mkLeg(-1);
    // jupe / manteau long
    if (o.skirt) add(hips, cached('skirt', () => { const g = new THREE.CylinderGeometry(0.17, 0.3, 0.45, 14, 1, true); g.translate(0, -0.2, 0); return g; }), mat(o.skirt, { extra: { side: THREE.DoubleSide } }));
    if (o.coat) {
      const cm = o.stand ? o.standMat : mat(o.coat, { rough: 0.7, extra: { side: THREE.DoubleSide } });
      this.coatTail = add(hips, cached('coat' + b, () => { const g = new THREE.CylinderGeometry(0.2 * b, 0.36 * b, 0.74, 16, 3, true, Math.PI * 0.27, Math.PI * 1.46); g.translate(0, -0.33, -0.01); return g; }), cm);
      add(chest, cached('coatTop' + b + h, () => { const g = new THREE.SphereGeometry(0.215 * b, 14, 10); g.scale(1.14, 1.08 * h, 0.78); g.translate(0, 0.1 * h, -0.005); return g; }), cm);
      for (const sh of [this.lSh, this.rSh]) add(sh, capsule(0.062 * b, 0.2 * h), cm);
      // col relevé
      add(chest, cached('collar', () => { const g = new THREE.CylinderGeometry(0.12, 0.16, 0.14, 12, 1, true); g.translate(0, 0.32, -0.02); return g; }), cm);
    }
    if (o.accessory === 'gold') {
      const gm = mat('#ffcf4a', { rough: 0.2, metal: 1 });
      add(chest, cached('chain', () => new THREE.TorusGeometry(0.11, 0.012, 6, 20).rotateX(1.2).translate(0, 0.22, 0.08)), gm);
      add(head, cached('earring', () => new THREE.TorusGeometry(0.018, 0.005, 6, 12).translate(-0.11, 0.08, 0)), gm);
    }
    if (o.hat === 'fedora') {
      const hm = mat(o.hatColor || '#1d1d1d');
      add(head, cached('fedoraB', () => new THREE.CylinderGeometry(0.21, 0.21, 0.015, 20).translate(0, 0.21, 0)), hm);
      add(head, cached('fedoraT', () => new THREE.CylinderGeometry(0.1, 0.125, 0.14, 16).translate(0, 0.28, 0)), hm);
    } else if (o.hat === 'cap') {
      const hm = mat(o.hatColor || '#2a4a8a');
      add(head, cached('capT', () => { const g = new THREE.SphereGeometry(0.125, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2); g.translate(0, 0.16, 0); return g; }), hm);
      add(head, cached('capV', () => new THREE.BoxGeometry(0.18, 0.01, 0.12).translate(0, 0.165, 0.15)), hm);
    } else if (o.hat === 'police') {
      const hm = mat('#14213d');
      add(head, cached('polT', () => new THREE.CylinderGeometry(0.13, 0.12, 0.08, 16).translate(0, 0.24, 0)), hm);
      add(head, cached('polV', () => new THREE.BoxGeometry(0.16, 0.01, 0.1).translate(0, 0.2, 0.12)), mat('#111111', { rough: 0.2 }));
    }
    if (o.umbrella) {
      const um = mat(o.umbrella, { extra: { side: THREE.DoubleSide } });
      this.umbrella = new THREE.Group(); this.rEl.add(this.umbrella); this.umbrella.position.set(0, -0.3, 0.05);
      add(this.umbrella, cached('umbS', () => new THREE.CylinderGeometry(0.01, 0.01, 0.9).translate(0, 0.45, 0)), mat('#222'));
      add(this.umbrella, cached('umbC', () => new THREE.ConeGeometry(0.55, 0.25, 10, 1, true).translate(0, 0.95, 0)), um);
    }
    if (o.outline) this.addOutline(o.outlineColor, o.outlineThick);
    this.root.scale.setScalar(o.scale || 1);
    // état d'animation
    this.phase = Math.random() * 6; this.cur = {}; for (const j of JOINTS) this.cur[j] = [0, 0, 0];
    this.hipsYOff = 0; this.poseName = null; this.poseW = 0; this.action = null; this.lean = 0; this.breath = Math.random() * 6;
    this.talkT = 0; this.flinch = 0;
  }
  _hair(head, style, m, fem) {
    const add = (g, x = 0, y = 0, z = 0) => { const me = new THREE.Mesh(g, m); me.position.set(x, y, z); me.castShadow = true; head.add(me); return me; };
    if (style === 'bald') return;
    // calotte
    add(cached('hairCap' + fem, () => { const g = new THREE.SphereGeometry(0.123, 16, 10, 0, Math.PI * 2, 0, Math.PI * 0.55); g.scale(fem ? 0.95 : 0.98, 1.12, 1.04); g.rotateX(-0.25); g.translate(0, 0.125, -0.012); return g; }));
    if (style === 'pompadour') {
      add(cached('pomp', () => { const g = new THREE.CapsuleGeometry(0.07, 0.16, 6, 12); g.rotateX(Math.PI / 2 - 0.5); g.scale(1.25, 1, 1); g.translate(0, 0.27, 0.06); return g; }));
    } else if (style === 'spiky') {
      for (let k = 0; k < 7; k++) { const a = k / 7 * Math.PI * 2; add(cached('spike', () => new THREE.ConeGeometry(0.035, 0.14, 5)), Math.cos(a) * 0.06, 0.25, Math.sin(a) * 0.06 - 0.01).rotation.set(Math.sin(a) * 0.7, 0, -Math.cos(a) * 0.7); }
    } else if (style === 'long') {
      add(cached('hairLong', () => { const g = new THREE.CylinderGeometry(0.115, 0.13, 0.32, 14, 1, true, Math.PI * 0.75, Math.PI * 1.5); g.translate(0, 0.02, -0.015); return g; }));
    } else if (style === 'bun') {
      add(cached('bun', () => new THREE.SphereGeometry(0.06, 10, 8)), 0, 0.2, -0.1);
    } else if (style === 'slick') {
      add(cached('slick', () => { const g = new THREE.SphereGeometry(0.06, 10, 8); g.scale(1.4, 0.6, 2); g.translate(0, 0.21, 0.0); return g; }));
    } else if (style === 'braid') {
      add(cached('braid', () => { const g = new THREE.CapsuleGeometry(0.035, 0.35, 4, 8); g.translate(0, -0.1, -0.13); return g; }));
    }
  }
  addOutline(color = 0x0a0608, thick = 0.014) {
    const om = getOutlineMat(color, thick); const list = [];
    this.root.traverse((o) => { if (o.isMesh && !o.userData.outline) list.push(o); });
    for (const m of list) { const ol = new THREE.Mesh(m.geometry, om); ol.userData.outline = true; ol.position.copy(m.position); ol.rotation.copy(m.rotation); ol.scale.copy(m.scale); m.parent.add(ol); }
  }
  setPose(name) { this.poseName = name; }
  play(name, dur = 0.35, opts = {}) { this.action = { name, t: 0, dur, ...opts }; }
  get busy() { return this.action && this.action.t < this.action.dur; }
  // s = { speed, grounded, vy, crouch, aim, lookYaw }
  update(dt, s) {
    const T = {}; for (const j of JOINTS) T[j] = [0, 0, 0];
    let hipsY = 0;
    const sp = s.speed || 0;
    this.breath += dt * 1.6;
    if (s.grounded !== false) {
      const run = clamp((sp - 2.5) / 4, 0, 1);
      const freq = lerp(1.9, 1.45, run);
      this.phase += dt * sp * freq;
      const a = clamp(sp / 2.2, 0, 1);
      const ph = this.phase;
      const amp = lerp(0.55, 0.95, run) * a;
      T.lHip[0] = Math.sin(ph) * amp; T.rHip[0] = -Math.sin(ph) * amp;
      T.lKn[0] = Math.max(0, -Math.cos(ph)) * lerp(0.7, 1.6, run) * a + 0.05; T.rKn[0] = Math.max(0, Math.cos(ph)) * lerp(0.7, 1.6, run) * a + 0.05;
      T.lSh[0] = -Math.sin(ph) * lerp(0.45, 0.9, run) * a; T.rSh[0] = Math.sin(ph) * lerp(0.45, 0.9, run) * a;
      T.lSh[2] = 0.08; T.rSh[2] = -0.08;
      T.lEl[0] = -lerp(0.15, 1.4, run) - 0.1; T.rEl[0] = -lerp(0.15, 1.4, run) - 0.1;
      T.spine[0] = run * 0.22; T.spine[1] = Math.sin(ph) * 0.12 * a; T.chest[1] = -Math.sin(ph) * 0.16 * a;
      hipsY = -Math.abs(Math.cos(ph)) * 0.05 * a * (1 + run) + Math.sin(this.breath) * 0.004;
      T.chest[0] = Math.sin(this.breath) * 0.02 * (1 - a);
      if (s.crouch) { T.lHip[0] -= 0.9; T.rHip[0] -= 0.9; T.lKn[0] += 1.3; T.rKn[0] += 1.3; T.spine[0] += 0.4; hipsY -= 0.3; }
    } else {
      const up = clamp((s.vy || 0) / 8, -1, 1);
      T.lHip[0] = -0.6; T.rHip[0] = 0.1; T.lKn[0] = 1.1; T.rKn[0] = 0.5;
      T.lSh[2] = 0.5 + up * 0.4; T.rSh[2] = -0.5 - up * 0.4; T.lSh[0] = -0.4; T.rSh[0] = -0.4; T.lEl[0] = -0.6; T.rEl[0] = -0.6;
    }
    if (s.lookYaw) T.head[1] = clamp(s.lookYaw, -1.1, 1.1);
    // pose maintenue
    const pw = this.poseName ? 1 : 0; this.poseW = damp(this.poseW, pw, 9, dt);
    if (this.poseName) this._lastPose = this.poseName;
    if (this.poseW > 0.001 && this._lastPose) {
      const P = POSES[this._lastPose];
      for (const j of JOINTS) if (P[j]) for (let k = 0; k < 3; k++) T[j][k] = lerp(T[j][k], P[j][k], this.poseW);
      hipsY = lerp(hipsY, P.hipsY || 0, this.poseW);
      if (this._lastPose === 'talk') {}
    }
    if (s.talk) { this.talkT += dt; const g = Math.sin(this.talkT * 3.1); T.rSh[0] += -0.35 - g * 0.25; T.rEl[0] += -0.9 + g * 0.3; T.lSh[0] += -0.2 + Math.sin(this.talkT * 2.3) * 0.2; T.lEl[0] -= 0.5; T.head[0] += Math.sin(this.talkT * 4) * 0.05; }
    // action ponctuelle
    let fast = false;
    if (this.action) {
      const A = this.action; A.t += dt; const u = clamp(A.t / A.dur, 0, 1);
      const pulse = Math.sin(u * Math.PI);
      switch (A.name) {
        case 'punchR': T.rSh[0] = lerp(T.rSh[0], -1.55, pulse); T.rSh[2] = 0.1 * pulse; T.rEl[0] = lerp(-1.6, 0, pulse); T.spine[1] -= 0.45 * pulse; T.chest[1] -= 0.25 * pulse; T.lSh[0] = -0.8; T.lEl[0] = -1.9; fast = true; break;
        case 'punchL': T.lSh[0] = lerp(T.lSh[0], -1.55, pulse); T.lSh[2] = -0.1 * pulse; T.lEl[0] = lerp(-1.6, 0, pulse); T.spine[1] += 0.45 * pulse; T.chest[1] += 0.25 * pulse; T.rSh[0] = -0.8; T.rEl[0] = -1.9; fast = true; break;
        case 'kick': T.rHip[0] = -1.6 * pulse; T.rKn[0] = 0.9 * (1 - pulse); T.spine[0] = -0.3 * pulse; T.lSh[2] = 0.7; T.rSh[2] = -0.7; fast = true; break;
        case 'uppercut': T.rSh[0] = lerp(0.4, -2.8, u); T.rEl[0] = lerp(-2, -0.4, u); T.spine[0] = lerp(0.3, -0.35, u); hipsY -= 0.15 * (1 - u); fast = true; break;
        case 'heavy': { const w = u < 0.5 ? u * 2 : 1; const back = u < 0.4 ? u / 0.4 : Math.max(0, 1 - (u - 0.4) * 4); T.rSh[0] = lerp(0.8 * back, -1.6, u > 0.4 ? 1 : 0); T.rEl[0] = u > 0.4 ? 0 : -1.5; T.spine[1] = u > 0.4 ? -0.7 : 0.6 * back; T.chest[1] = u > 0.4 ? -0.4 : 0.3; T.lHip[0] = -0.3; T.rKn[0] = 0.3; hipsY -= 0.08 * w; fast = true; break; }
        case 'barrage': { const f = Math.sin(A.t * 55); const f2 = Math.sin(A.t * 55 + Math.PI); T.rSh[0] = -1.4 - f * 0.25; T.rEl[0] = -0.4 - Math.max(0, f) * 1.2; T.lSh[0] = -1.4 - f2 * 0.25; T.lEl[0] = -0.4 - Math.max(0, f2) * 1.2; T.rSh[2] = 0.15 * f; T.lSh[2] = -0.15 * f2; T.spine[1] = f * 0.12; fast = true; break; }
        case 'hit': T.spine[0] = -0.4 * pulse; T.chest[0] = -0.3 * pulse; T.head[0] = -0.5 * pulse; T.lSh[2] = 0.6 * pulse; T.rSh[2] = -0.6 * pulse; fast = true; break;
        case 'shoot': T.rSh[0] = -1.55; T.rEl[0] = -0.05 - pulse * 0.3; T.lSh[0] = -1.3; T.lSh[2] = -0.5; T.lEl[0] = -0.6; break;
        case 'wave': T.rSh[0] = -0.2; T.rSh[2] = -2.6; T.rEl[0] = -0.6 + Math.sin(A.t * 14) * 0.5; break;
        case 'throw': T.rSh[0] = lerp(1.2, -2.0, u); T.rEl[0] = lerp(-1.5, -0.2, u); T.spine[1] = lerp(0.5, -0.5, u); fast = true; break;
        case 'stomp': T.lHip[0] = -1.2 * pulse; T.lKn[0] = 1.4 * pulse; T.rSh[2] = -1 * pulse; T.lSh[2] = 1 * pulse; break;
        case 'cheer': T.rSh[0] = -2.9; T.lSh[0] = -2.9; T.rEl[0] = -0.3 + Math.sin(A.t * 12) * 0.3; T.lEl[0] = -0.3 - Math.sin(A.t * 12) * 0.3; hipsY += Math.abs(Math.sin(A.t * 8)) * 0.08; break;
        case 'grab': T.rSh[0] = -1.4 * pulse; T.lSh[0] = -1.4 * pulse; T.rEl[0] = -0.3; T.lEl[0] = -0.3; T.spine[0] = 0.3 * pulse; break;
      }
      if (A.t >= A.dur && !A.loop) this.action = null; else if (A.loop && A.t >= A.dur) A.t = 0;
    }
    if (this.flinch > 0) { this.flinch -= dt * 4; T.spine[0] -= this.flinch * 0.4; T.head[0] -= this.flinch * 0.3; }
    // application avec lissage
    const k = fast ? 40 : 16;
    for (const j of JOINTS) { const c = this.cur[j], t = T[j]; c[0] = damp(c[0], t[0], k, dt); c[1] = damp(c[1], t[1], k, dt); c[2] = damp(c[2], t[2], k, dt); this[j === 'neck' ? 'neck' : j].rotation.set(c[0], c[1], c[2]); }
    this.hipsYOff = damp(this.hipsYOff, hipsY, 14, dt);
    this.hips.position.y = 0.95 * this.h + this.hipsYOff;
    if (this.coatTail) { this.coatTail.rotation.x = Math.min(0, Math.min(this.lHip.rotation.x, this.rHip.rotation.x)) * 0.6 + (s.speed || 0) * 0.03; }
    if (this.umbrella) { this.rSh.rotation.set(-0.9, 0, -0.15); this.rEl.rotation.set(-1.3, 0, 0); }
  }
}
