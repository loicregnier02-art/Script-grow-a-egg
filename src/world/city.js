// Génération procédurale de PORTO FIAMMA : routes, trottoirs, bâtiments par quartier, monuments,
// port, plage, villa, observatoire. Les maillages sont fusionnés par matériau et par zone.
import * as THREE from 'three';
import { GB, Buckets } from './geo.js';
import * as TX from '../gfx/textures.js';
import { XS, ZS, roadWidthX, roadWidthZ, cellDistrict, isPark, POI, MR_SAMPLES, terrainHeight, isHighwayX, isHighwayZ } from './layout.js';
import { seed, rand, randi, pick, chance } from '../core/util.js';

const STD = (o) => new THREE.MeshStandardMaterial(o);

export function createMaterials() {
  const M = {};
  for (const st of Object.keys(TX.FACADE_STYLES)) {
    const nv = TX.FACADE_STYLES[st].pastel ? 4 : 2;
    for (let v = 0; v < nv; v++) {
      const f = TX.facade(st, v);
      const m = STD({ map: f.map, roughnessMap: f.rough, roughness: 1, metalness: f.metal, emissiveMap: f.emissive, emissive: new THREE.Color(1, 0.92, 0.8), emissiveIntensity: 0 });
      m.userData = { uw: f.cols * f.colW, uh: f.floors * f.floorH, night: true, style: st };
      if (st === 'glass') m.envMapIntensity = 1.6;
      M['fac_' + st + '_' + v] = m;
    }
  }
  const rep = (t, x, y) => { const c = t.clone(); c.needsUpdate = true; c.repeat.set(x, y); return c; };
  M.roof = STD({ map: TX.roofTex(), roughness: 0.95 });
  M.tileroof = STD({ map: TX.tileRoofTex(), roughness: 0.8 });
  M.trim = STD({ color: 0xcfc8ba, roughness: 0.85, map: TX.plasterTex('#cfc8ba') });
  M.darktrim = STD({ color: 0x3d3f44, roughness: 0.6, metalness: 0.3 });
  M.metal = STD({ color: 0xb8bcc2, roughness: 0.35, metalness: 0.9 });
  M.rust = STD({ color: 0x8a4a2a, roughness: 0.8, metalness: 0.5 });
  M.road_city = STD({ map: TX.roadTex('city'), roughness: 0.88 });
  M.road_highway = STD({ map: TX.roadTex('highway'), roughness: 0.85 });
  M.road_mountain = STD({ map: TX.roadTex('mountain'), roughness: 0.9 });
  M.inter = STD({ map: TX.intersectionTex(), roughness: 0.88 });
  M.sidewalk = STD({ map: TX.sidewalkTex(), roughness: 0.92 });
  M.plaza = STD({ map: TX.plazaTex(), roughness: 0.8 });
  M.grass = STD({ color: 0x6f9a48, roughness: 1, map: TX.groundDetail() });
  M.concrete = STD({ color: 0x9a9893, roughness: 0.95, map: TX.groundDetail() });
  M.asphaltLot = STD({ color: 0x55575b, roughness: 0.9, map: TX.groundDetail() });
  M.wood = STD({ map: TX.woodTex(), roughness: 0.75 });
  M.glassDark = STD({ color: 0x1a2530, roughness: 0.05, metalness: 0.9, envMapIntensity: 1.8 });
  M.white = STD({ color: 0xf2efe8, roughness: 0.6 });
  M.marble = STD({ color: 0xeeeae0, roughness: 0.25, map: TX.plasterTex('#efebe2') });
  M.gold = STD({ color: 0xffc94a, roughness: 0.25, metalness: 1, emissive: 0x3a2500, emissiveIntensity: 0.4 });
  M.neonPink = STD({ color: 0xff3fae, emissive: 0xff3fae, emissiveIntensity: 4 });
  M.neonGold = STD({ color: 0xffd36a, emissive: 0xffc04a, emissiveIntensity: 4 });
  M.neonBlue = STD({ color: 0x4fd7ff, emissive: 0x3fc7ff, emissiveIntensity: 4 });
  M.lampLit = STD({ color: 0xfff2c8, emissive: 0xffe2a0, emissiveIntensity: 0.0 });
  M.lampLit.userData.lamp = true;
  M.redRoof = STD({ color: 0xa63a2a, roughness: 0.7 });
  M.canvasA = STD({ color: 0xe04a3a, roughness: 0.9, side: THREE.DoubleSide });
  M.canvasB = STD({ color: 0x2a7fcf, roughness: 0.9, side: THREE.DoubleSide });
  M.canvasC = STD({ color: 0xf2d24a, roughness: 0.9, side: THREE.DoubleSide });
  M.water = new THREE.MeshPhysicalMaterial({ color: 0x1b6f8f, roughness: 0.05, metalness: 0.1, normalMap: TX.waterNormal(), normalScale: new THREE.Vector2(0.4, 0.4), transparent: true, opacity: 0.85 });
  M.water.userData.noCast = true;
  for (const c of ['#b5452f', '#2f6db5', '#2f9b5a', '#d9a23a', '#7c7f86', '#9b3fb5', '#d4d4d0']) {
    M['cont' + c] = STD({ map: TX.containerTex(c), roughness: 0.7, metalness: 0.4 });
  }
  M.containerKeys = Object.keys(M).filter((k) => k.startsWith('cont'));
  return M;
}

export function buildCity(scene, col, M) {
  seed(4242);
  const B = new Buckets(200);
  const W = {
    doors: [], lampSpots: [], treeSpots: [], palmSpots: [], benchSpots: [], parkSpots: [], trafficLights: [], props: [],
    animated: [], nightMats: Object.values(M).filter((m) => m && m.userData && m.userData.night),
    signs: [], landmarks: {}, cellInfo: [],
  };
  const signMat = (text, bg, fg) => { const t = TX.signTex(text, bg, fg); const m = STD({ map: t, emissiveMap: t, emissive: 0xffffff, emissiveIntensity: 0.25, roughness: 0.5 }); W.signs.push(m); return m; };

  // ---------- ROUTES ----------
  const roadMat = (horizHighway) => (horizHighway ? 'road_highway' : 'road_city');
  for (let i = 0; i < XS.length; i++) {
    const hw = roadWidthX(i) / 2, x = XS[i];
    for (let j = 0; j < ZS.length - 1; j++) {
      const z0 = ZS[j] + roadWidthZ(j) / 2, z1 = ZS[j + 1] - roadWidthZ(j + 1) / 2;
      const gb = B.get(roadMat(isHighwayX(i)), x, (z0 + z1) / 2);
      gb.quad([x - hw, 0.02, z1], [x + hw, 0.02, z1], [x + hw, 0.02, z0], [x - hw, 0.02, z0], [0, z1 / 20, 1, z0 / 20]);
    }
  }
  for (let j = 0; j < ZS.length; j++) {
    const hw = roadWidthZ(j) / 2, z = ZS[j];
    for (let i = 0; i < XS.length - 1; i++) {
      const x0 = XS[i] + roadWidthX(i) / 2, x1 = XS[i + 1] - roadWidthX(i + 1) / 2;
      const gb = B.get(isHighwayZ(j) ? 'road_highway' : 'road_city', (x0 + x1) / 2, z);
      // u à travers la route, v le long de x : on tourne les UV
      const a = [x0, 0.02, z + hw], b = [x1, 0.02, z + hw], c = [x1, 0.02, z - hw], d = [x0, 0.02, z - hw];
      const base = gb.v; gb.quad(a, b, c, d);
      const uv = gb.u; const k = base * 2;
      uv[k] = 0; uv[k + 1] = x0 / 20; uv[k + 2] = 0; uv[k + 3] = x1 / 20; uv[k + 4] = 1; uv[k + 5] = x1 / 20; uv[k + 6] = 1; uv[k + 7] = x0 / 20;
    }
  }
  for (let i = 0; i < XS.length; i++) for (let j = 0; j < ZS.length; j++) {
    const hx = roadWidthX(i) / 2, hz = roadWidthZ(j) / 2, x = XS[i], z = ZS[j];
    B.get('inter', x, z).quad([x - hx, 0.021, z + hz], [x + hx, 0.021, z + hz], [x + hx, 0.021, z - hz], [x - hx, 0.021, z - hz]);
    // feux tricolores (ville intérieure uniquement)
    if (i > 0 && i < XS.length - 1 && j > 0 && j < ZS.length - 1) {
      W.trafficLights.push({ x: x - hx - 1.2, z: z - hz - 1.2, axis: 0, yaw: 0 }, { x: x + hx + 1.2, z: z + hz + 1.2, axis: 0, yaw: Math.PI },
        { x: x + hx + 1.2, z: z - hz - 1.2, axis: 1, yaw: -Math.PI / 2 }, { x: x - hx - 1.2, z: z + hz + 1.2, axis: 1, yaw: Math.PI / 2 });
    }
  }
  // bretelle vers l'observatoire
  { const gb = B.get('road_city', 620, -320); const x0 = 570, x1 = 690, z = -320, hw = 6;
    const base = gb.v; gb.quad([x0, 0.02, z + hw], [x1, 0.02, z + hw], [x1, 0.02, z - hw], [x0, 0.02, z - hw]);
    const uv = gb.u, k = base * 2; uv[k] = 0; uv[k + 1] = x0 / 20; uv[k + 2] = 0; uv[k + 3] = x1 / 20; uv[k + 4] = 1; uv[k + 5] = x1 / 20; uv[k + 6] = 1; uv[k + 7] = x0 / 20; }
  // route de montagne (ruban suivant la spline)
  {
    const gb = new GB(); const rail = new GB(); const hw = 5.5;
    for (let k = 0; k < MR_SAMPLES.length - 1; k++) {
      const a = MR_SAMPLES[k], b = MR_SAMPLES[k + 1];
      const dx = b.x - a.x, dz = b.z - a.z, l = Math.hypot(dx, dz); const nx = -dz / l, nz = dx / l;
      const pa = MR_SAMPLES[Math.max(0, k - 1)], pb = MR_SAMPLES[Math.min(MR_SAMPLES.length - 1, k + 2)];
      const ndx = pb.x - pa.x, ndz = pb.z - pa.z, nl = Math.hypot(ndx, ndz); const nnx = -ndz / nl, nnz = ndx / nl;
      const A = [a.x - nx * hw, a.h + 0.05, a.z - nz * hw], Bp = [a.x + nx * hw, a.h + 0.05, a.z + nz * hw];
      const C = [b.x + nnx * hw, b.h + 0.05, b.z + nnz * hw], D = [b.x - nnx * hw, b.h + 0.05, b.z - nnz * hw];
      gb.quad(A, Bp, C, D, [0, a.s / 15, 1, b.s / 15]);
      for (const s of [-1, 1]) {
        const ax = a.x + nx * (hw + 0.6) * s, az = a.z + nz * (hw + 0.6) * s, bx = b.x + nnx * (hw + 0.6) * s, bz = b.z + nnz * (hw + 0.6) * s;
        const y0a = a.h + 0.5, y0b = b.h + 0.5;
        rail.quad([ax, y0a, az], [bx, y0b, bz], [bx, y0b + 0.35, bz], [ax, y0a + 0.35, az]);
        rail.quad([bx, y0b, bz], [ax, y0a, az], [ax, y0a + 0.35, az], [bx, y0b + 0.35, bz]);
        if (k % 3 === 0) { rail.box(ax - 0.08, a.h, az - 0.08, ax + 0.08, y0a + 0.3, az + 0.08); col.addCircle(ax, az, 0.5, a.h + 0.9, a.h - 3); }
      }
      if (k % 4 === 0) W.lampSpots.push({ x: a.x + nx * (hw + 1.2), z: a.z + nz * (hw + 1.2), y: a.h, yaw: Math.atan2(-nx, -nz), tall: true });
    }
    const m = new THREE.Mesh(gb.build(), M.road_mountain); m.receiveShadow = true; scene.add(m);
    const r = new THREE.Mesh(rail.build(), M.metal); r.castShadow = true; scene.add(r);
  }

  // ---------- BLOCS ----------
  const buildingBox = (x0, z0, x1, z1, h, styleKey, opts = {}) => {
    const m = M[styleKey]; const { uw, uh } = m.userData;
    const y0 = opts.y0 ?? 0.14;
    const gb = B.get(styleKey, (x0 + x1) / 2, (z0 + z1) / 2);
    gb.walls(x0, y0, z0, x1, y0 + h, z1, uw, uh, randi(0, 3) * 0.25, -y0 / uh);
    const top = y0 + h;
    B.get('roof', x0, z0).top(x0, top, z0, x1, z1, 8);
    // acrotère
    if (!opts.noParapet) {
      const t = B.get('trim', x0, z0), p = 0.35;
      t.walls(x0 - 0.15, top, z0 - 0.15, x1 + 0.15, top + 0.7, z1 + 0.15, 4, 4);
      t.walls(x0 + p, top, z0 + p, x1 - p, top + 0.7, z1 - p, 4, 4);
      // le dessus de l'acrotère
      t.top(x0 - 0.15, top + 0.7, z0 - 0.15, x1 + 0.15, z0 + p, 4); t.top(x0 - 0.15, top + 0.7, z1 - p, x1 + 0.15, z1 + 0.15, 4);
      t.top(x0 - 0.15, top + 0.7, z0 + p, x0 + p, z1 - p, 4); t.top(x1 - p, top + 0.7, z0 + p, x1 + 0.15, z1 - p, 4);
    }
    // équipements de toit
    if (!opts.noRoofProps && (x1 - x0) > 8) {
      const t = B.get('trim', x0, z0);
      for (let k = 0; k < randi(1, 4); k++) { const cx = rand(x0 + 2, x1 - 4), cz = rand(z0 + 2, z1 - 4); t.box(cx, top, cz, cx + rand(1.2, 2.5), top + rand(0.8, 1.6), cz + rand(1, 2), 2); }
      if (chance(0.35)) { const g = new THREE.CylinderGeometry(1.2, 1.2, 2.4, 12); const cx = rand(x0 + 3, x1 - 3), cz = rand(z0 + 3, z1 - 3);
        B.get('rust', cx, cz).geo(g, new THREE.Matrix4().makeTranslation(cx, top + 2.6, cz));
        B.get('darktrim', cx, cz).geo(new THREE.CylinderGeometry(0.12, 0.12, 1.4, 5), new THREE.Matrix4().makeTranslation(cx, top + 0.7, cz)); }
      if (chance(0.25)) { const cx = rand(x0 + 2, x1 - 2), cz = rand(z0 + 2, z1 - 2); B.get('darktrim', cx, cz).geo(new THREE.CylinderGeometry(0.06, 0.1, 6, 5), new THREE.Matrix4().makeTranslation(cx, top + 3, cz)); }
    }
    col.addBox(x0, x1, z0, z1, top, -5, opts.tag || null);
    return top;
  };
  // maison à toit en pente
  const house = (x0, z0, x1, z1, h, styleKey, ridgeAlongX) => {
    const top = buildingBox(x0, z0, x1, z1, h, styleKey, { noParapet: true, noRoofProps: true });
    const rh = Math.min(x1 - x0, z1 - z0) * 0.35; const gb = B.get('tileroof', x0, z0); const o = 0.5;
    if (ridgeAlongX) {
      const zm = (z0 + z1) / 2;
      gb.quad([x0 - o, top, z1 + o], [x1 + o, top, z1 + o], [x1 + o, top + rh, zm], [x0 - o, top + rh, zm], [0, 0, (x1 - x0) / 4, 2]);
      gb.quad([x1 + o, top, z0 - o], [x0 - o, top, z0 - o], [x0 - o, top + rh, zm], [x1 + o, top + rh, zm], [0, 0, (x1 - x0) / 4, 2]);
      const t = B.get(styleKey, x0, z0); const { uw, uh } = M[styleKey].userData;
      t.quad([x1, top, z1], [x1, top, z0], [x1, top + rh, zm], [x1, top + rh, zm], [0, top / uh, (z1 - z0) / uw, (top + rh) / uh]);
      t.quad([x0, top, z0], [x0, top, z1], [x0, top + rh, zm], [x0, top + rh, zm], [0, top / uh, (z1 - z0) / uw, (top + rh) / uh]);
    } else {
      const xm = (x0 + x1) / 2;
      gb.quad([x1 + o, top, z1 + o], [x1 + o, top, z0 - o], [xm, top + rh, z0 - o], [xm, top + rh, z1 + o], [0, 0, (z1 - z0) / 4, 2]);
      gb.quad([x0 - o, top, z0 - o], [x0 - o, top, z1 + o], [xm, top + rh, z1 + o], [xm, top + rh, z0 - o], [0, 0, (z1 - z0) / 4, 2]);
      const t = B.get(styleKey, x0, z0); const { uw, uh } = M[styleKey].userData;
      t.quad([x0, top, z1], [x1, top, z1], [xm, top + rh, z1], [xm, top + rh, z1], [0, top / uh, (x1 - x0) / uw, (top + rh) / uh]);
      t.quad([x1, top, z0], [x0, top, z0], [xm, top + rh, z0], [xm, top + rh, z0], [0, top / uh, (x1 - x0) / uw, (top + rh) / uh]);
    }
    // cheminée
    const cx = rand(x0 + 1.5, x1 - 2.5), cz = rand(z0 + 1.5, z1 - 2.5);
    B.get('brickish' in M ? 'brickish' : 'trim', cx, cz).box(cx, top, cz, cx + 0.8, top + rh + 0.8, cz + 0.8, 2);
  };
  const lotGround = (matKey, x0, z0, x1, z1, y = 0.13) => B.get(matKey, x0, z0).top(x0, y, z0, x1, z1, matKey === 'plaza' ? 16 : 10);
  const fac = (st) => { const nv = TX.FACADE_STYLES[st].pastel ? 4 : 2; return 'fac_' + st + '_' + randi(0, nv - 1); };
  const tree = (x, z, kind = 'broad', s = 1) => { W.treeSpots.push({ x, z, kind, s }); col.addCircle(x, z, 0.4 * s, 8); };

  for (let i = 0; i < XS.length - 1; i++) for (let j = 0; j < ZS.length - 1; j++) {
    const rx0 = XS[i] + roadWidthX(i) / 2, rx1 = XS[i + 1] - roadWidthX(i + 1) / 2;
    const rz0 = ZS[j] + roadWidthZ(j) / 2, rz1 = ZS[j + 1] - roadWidthZ(j + 1) / 2;
    const cx = (XS[i] + XS[i + 1]) / 2, cz = (ZS[j] + ZS[j + 1]) / 2;
    const dist = cellDistrict(i, j);
    W.cellInfo.push({ i, j, x0: rx0, x1: rx1, z0: rz0, z1: rz1, cx, cz, dist });
    // trottoir (anneau de 4 m)
    const sw = 4, sh = 0.14; const g = B.get('sidewalk', cx, cz);
    g.top(rx0, sh, rz0, rx1, rz0 + sw, 4); g.top(rx0, sh, rz1 - sw, rx1, rz1, 4);
    g.top(rx0, sh, rz0 + sw, rx0 + sw, rz1 - sw, 4); g.top(rx1 - sw, sh, rz0 + sw, rx1, rz1 - sw, 4);
    g.walls(rx0, 0, rz0, rx1, sh, rz1, 4, 4); // bordure
    const x0 = rx0 + sw, x1 = rx1 - sw, z0 = rz0 + sw, z1 = rz1 - sw;
    // lampadaires et arbres d'alignement
    for (let t = rx0 + 6; t < rx1 - 4; t += 22) { W.lampSpots.push({ x: t, z: rz0 + 0.8, yaw: 0 }); W.lampSpots.push({ x: t + 11, z: rz1 - 0.8, yaw: Math.PI }); }
    for (let t = rz0 + 14; t < rz1 - 4; t += 22) { W.lampSpots.push({ x: rx0 + 0.8, z: t, yaw: Math.PI / 2 }); W.lampSpots.push({ x: rx1 - 0.8, z: t + 11, yaw: -Math.PI / 2 }); }
    if (dist === 'residential' || dist === 'commercial' || dist === 'beach') {
      for (let t = rx0 + 16; t < rx1 - 6; t += 22) { tree(t, rz0 + 2.2, 'street', 0.8); tree(t, rz1 - 2.2, 'street', 0.8); }
    }
    if (chance(0.6)) W.benchSpots.push({ x: cx + rand(-20, 20), z: rz0 + 2.6, yaw: 0 });
    if (chance(0.6)) W.benchSpots.push({ x: rx0 + 2.6, z: cz + rand(-20, 20), yaw: Math.PI / 2 });

    if (isPark(cx, cz)) { buildPark(x0, z0, x1, z1); continue; }
    const special = specialCell(cx, cz, x0, z0, x1, z1);
    if (special) continue;

    if (dist === 'downtown') {
      lotGround('plaza', x0, z0, x1, z1);
      const halves = chance(0.5) ? [[x0, z0, x1, (z0 + z1) / 2 - 2], [x0, (z0 + z1) / 2 + 2, x1, z1]] : [[x0, z0, (x0 + x1) / 2 - 2, z1], [(x0 + x1) / 2 + 2, z0, x1, z1]];
      for (const [a, b, c, d] of halves) {
        const h = rand(26, 95) * (1 - Math.hypot(cx, cz) / 500);
        const st = pick(['fac_glass_0', 'fac_glass_1', 'fac_office_0', 'fac_office_1', 'fac_classic_0', 'fac_classic_1']);
        buildingBox(a, b, c, d, 7, fac('shop'), { noRoofProps: true });
        const inset = 1.5; buildingBox(a + inset, b + inset, c - inset, d - inset, Math.max(14, h), st);
      }
    } else if (dist === 'commercial') {
      lotGround('asphaltLot', x0, z0, x1, z1);
      // rangée de commerces sur le pourtour
      const depth = rand(12, 16);
      let t = x0; while (t < x1 - 6) { const w = Math.min(x1 - t, rand(9, 16)); buildingBox(t, z0, t + w, z0 + depth, rand(7, 20), fac(pick(['shop', 'pastel', 'brick', 'classic']))); t += w; }
      t = x0; while (t < x1 - 6) { const w = Math.min(x1 - t, rand(9, 16)); buildingBox(t, z1 - depth, t + w, z1, rand(7, 20), fac(pick(['shop', 'pastel', 'brick', 'office']))); t += w; }
      // parking central
      for (let k = 0; k < 4; k++) W.parkSpots.push({ x: x0 + 8 + k * 9, z: (z0 + z1) / 2, yaw: Math.PI / 2 });
    } else if (dist === 'residential') {
      lotGround('grass', x0, z0, x1, z1);
      if (chance(0.3)) {
        // petit immeuble
        buildingBox(x0 + 2, z0 + 2, x1 - 2, z0 + 20, rand(10, 18), fac(pick(['pastel', 'classic', 'brick'])));
        for (let k = 0; k < 3; k++) house(x0 + 3 + k * 16, z1 - 14, x0 + 13 + k * 16, z1 - 3, rand(5.5, 7), fac('pastel'), true);
      } else {
        for (let r = 0; r < 2; r++) for (let k = 0; k < 3; k++) {
          const hx0 = x0 + 2 + k * 16.5, hz0 = r ? z1 - 14 : z0 + 2;
          house(hx0, hz0, hx0 + rand(9, 12), hz0 + rand(9, 11.5), rand(5.5, 8), fac('pastel'), chance(0.5));
          tree(hx0 + 13.5, hz0 + 5, 'broad', rand(0.8, 1.2));
        }
      }
    } else if (dist === 'industrial') {
      lotGround('concrete', x0, z0, x1, z1);
      buildingBox(x0 + 2, z0 + 2, x1 - 2, z0 + rand(22, 32), rand(9, 14), fac('industrial'));
      const ch = new THREE.CylinderGeometry(1.1, 1.5, 22, 12); const px = x1 - 6, pz = z1 - 8;
      B.get('brickish' in M ? 'brickish' : 'fac_brick_0', px, pz).geo(ch, new THREE.Matrix4().makeTranslation(px, 11, pz)); col.addCircle(px, pz, 1.5, 22);
      containerStack(x0 + 4, z1 - 16, 3, 2);
    } else if (dist === 'beach') {
      lotGround('plaza', x0, z0, x1, z1);
      buildingBox(x0 + 2, z0 + 2, x1 - 2, z0 + 18, rand(14, 30), fac(pick(['pastel', 'classic'])));
      for (let k = 0; k < 3; k++) buildingBox(x0 + 2 + k * 17, z1 - 13, x0 + 14 + k * 17, z1 - 2, rand(6, 9), fac('pastel'));
      for (let k = 0; k < 4; k++) W.palmSpots.push({ x: x0 + 6 + k * 14, z: (z0 + z1) / 2 + 2 });
    } else {
      // périphérie : champs, fermes, arbres
      lotGround('grass', x0, z0, x1, z1);
      if (chance(0.4)) house(cx - 6, cz - 5, cx + 6, cz + 5, 6, fac('pastel'), true);
      for (let k = 0; k < randi(6, 14); k++) tree(rand(x0 + 2, x1 - 2), rand(z0 + 2, z1 - 2), chance(0.4) ? 'pine' : 'broad', rand(0.8, 1.4));
    }
  }

  function containerStack(x, z, rows, cols) {
    const L = 12.2, Wd = 2.44, H = 2.6;
    for (let a = 0; a < rows; a++) for (let b = 0; b < cols; b++) {
      const h = randi(1, 3); const x0 = x + b * 13, z0 = z + a * 3.2, x1 = x0 + L, z1 = z0 + Wd;
      for (let c = 0; c < h; c++) B.get(pick(M.containerKeys), x0, z0).box(x0, 0.02 + c * H, z0, x1, 0.02 + (c + 1) * H, z1, L);
      col.addBox(x0, x1, z0, z1, 0.02 + h * H, -5, 'container');
      W.coverSpots = W.coverSpots || []; W.coverSpots.push({ x: x0 + L / 2, z: z0 - 1 });
    }
  }

  function buildPark(x0, z0, x1, z1) {
    lotGround('grass', x0, z0, x1, z1, 0.13);
    const cx = (x0 + x1) / 2, cz = (z0 + z1) / 2;
    // allées en croix
    B.get('plaza', cx, cz).top(cx - 2.5, 0.135, z0, cx + 2.5, z1, 6); B.get('plaza', cx, cz).top(x0, 0.136, cz - 2.5, x1, cz + 2.5, 6);
    fountain(cx, cz, 4.5);
    for (let k = 0; k < 26; k++) { const x = x0 + rand(2, x1 - x0 - 2), z = z0 + rand(2, z1 - z0 - 2); if (Math.abs(x - cx) < 5 || Math.abs(z - cz) < 5) continue; tree(x, z, chance(0.25) ? 'pine' : 'broad', rand(0.9, 1.5)); }
    for (let k = -1; k <= 1; k += 2) { W.benchSpots.push({ x: cx + 4, z: cz + k * 12, yaw: -Math.PI / 2 }); W.benchSpots.push({ x: cx + k * 12, z: cz + 4, yaw: Math.PI }); W.benchSpots.push({ x: cx - 4, z: cz + k * 18, yaw: Math.PI / 2 }); }
  }

  function fountain(x, z, r) {
    const ring = new THREE.CylinderGeometry(r, r + 0.3, 0.8, 32, 1, true);
    B.get('marble', x, z).geo(ring, new THREE.Matrix4().makeTranslation(x, 0.5, z));
    B.get('marble', x, z).geo(new THREE.CylinderGeometry(r - 0.3, r - 0.3, 0.8, 32, 1, true), new THREE.Matrix4().makeTranslation(x, 0.5, z));
    B.get('marble', x, z).geo(new THREE.RingGeometry(r - 0.3, r, 32).rotateX(-Math.PI / 2), new THREE.Matrix4().makeTranslation(x, 0.9, z));
    B.get('marble', x, z).geo(new THREE.CylinderGeometry(0.5, 0.8, 2.6, 16), new THREE.Matrix4().makeTranslation(x, 1.4, z));
    B.get('marble', x, z).geo(new THREE.CylinderGeometry(1.6, 0.4, 0.4, 24), new THREE.Matrix4().makeTranslation(x, 2.8, z));
    const w = new THREE.Mesh(new THREE.CircleGeometry(r - 0.3, 32).rotateX(-Math.PI / 2), M.water); w.position.set(x, 0.75, z); scene.add(w);
    col.addCircle(x, z, r + 0.2, 0.9);
    W.animated.push({ type: 'fountain', x, z, y: 3.0 });
  }

  // ---------- LIEUX SPÉCIAUX ----------
  function door(poiKey, x, z, yaw, interior, label, w = 1.6) {
    const gb = B.get('wood', x, z);
    const fx = Math.sin(yaw), fz = Math.cos(yaw); const rx = Math.cos(yaw), rz = -Math.sin(yaw);
    const m = new THREE.Matrix4().makeRotationY(yaw).setPosition(x - fx * 0.05, 1.35, z - fz * 0.05);
    gb.geo(new THREE.BoxGeometry(w, 2.5, 0.15), m);
    const fr = new THREE.Matrix4().makeRotationY(yaw).setPosition(x, 1.4, z);
    B.get('gold', x, z).geo(new THREE.BoxGeometry(w + 0.3, 2.75, 0.08), fr);
    W.doors.push({ poi: poiKey, x: x + fx * 1.2, z: z + fz * 1.2, yaw, interior, label });
    void rx; void rz;
  }
  function sign(text, x, y, z, yaw, w = 8, h = 1.8, bg = '#1b1b1b', fg = '#ffcf4a') {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), signMat(text, bg, fg)); m.position.set(x, y, z); m.rotation.y = yaw; scene.add(m);
  }

  function specialCell(cx, cz, x0, z0, x1, z1) {
    const is = (x, z) => Math.abs(cx - x) < 1 && Math.abs(cz - z) < 1;
    if (is(-40, -40)) { // PIAZZA LUMIÈRE
      lotGround('plaza', x0 - 4, z0 - 4, x1 + 4, z1 + 4, 0.145);
      fountain(cx, cz, 7);
      // statue dorée "posant" sur la fontaine
      const st = new THREE.Group(); const gm = M.gold;
      const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.45, 1.4, 6, 12), gm); body.position.y = 4.4; body.rotation.z = 0.25; st.add(body);
      const head = new THREE.Mesh(new THREE.SphereGeometry(0.38, 16, 12), gm); head.position.set(-0.35, 5.6, 0); st.add(head);
      const arm = new THREE.Mesh(new THREE.CapsuleGeometry(0.16, 1.2, 4, 8), gm); arm.position.set(0.7, 5.2, 0); arm.rotation.z = -2.2; st.add(arm);
      const arm2 = new THREE.Mesh(new THREE.CapsuleGeometry(0.16, 1.1, 4, 8), gm); arm2.position.set(-0.8, 5.5, 0.2); arm2.rotation.z = 2.6; st.add(arm2);
      st.position.set(cx, 0, cz); st.traverse((o) => { o.castShadow = true; }); scene.add(st);
      for (let a = 0; a < 8; a++) { const ang = a / 8 * Math.PI * 2; tree(cx + Math.cos(ang) * 22, cz + Math.sin(ang) * 22, 'broad', 1.1); W.benchSpots.push({ x: cx + Math.cos(ang + 0.2) * 14, z: cz + Math.sin(ang + 0.2) * 14, yaw: Math.atan2(-Math.cos(ang + 0.2), -Math.sin(ang + 0.2)) }); }
      W.landmarks.plaza = { x: cx, z: cz };
      return true;
    }
    if (is(40, -40)) { // TORRE DELL'ECO
      lotGround('plaza', x0, z0, x1, z1);
      const t0 = buildingBox(cx - 16, cz - 16, cx + 16, cz + 16, 10, 'fac_shop_1', { noRoofProps: true });
      buildingBox(cx - 13, cz - 13, cx + 13, cz + 13, 90, 'fac_glass_0', { y0: t0, noRoofProps: true });
      buildingBox(cx - 10, cz - 10, cx + 10, cz + 10, 48, 'fac_glass_1', { y0: t0 + 90, noRoofProps: true });
      const top = t0 + 138;
      const ring = new THREE.Mesh(new THREE.TorusGeometry(9, 0.35, 8, 48), M.neonGold); ring.rotation.x = Math.PI / 2; ring.position.set(cx, top + 1.2, cz); scene.add(ring);
      const sp = new THREE.Mesh(new THREE.ConeGeometry(1.2, 26, 8), M.metal); sp.position.set(cx, top + 14, cz); sp.castShadow = true; scene.add(sp);
      const beacon = new THREE.Mesh(new THREE.SphereGeometry(0.6, 12, 8), STD({ color: 0xff2020, emissive: 0xff1010, emissiveIntensity: 3 })); beacon.position.set(cx, top + 27.5, cz); scene.add(beacon);
      W.animated.push({ type: 'blink', mesh: beacon });
      // héliport sur le toit
      const hp = new THREE.Mesh(new THREE.CircleGeometry(6, 32).rotateX(-Math.PI / 2), signMat('H', '#2a2a2a', '#f4f4f4')); hp.position.set(cx, top + 0.03, cz + 1); scene.add(hp);
      W.landmarks.towerTop = { x: cx, y: top, z: cz + 4 };
      door('tower', cx - 16.02, cz, -Math.PI / 2, 'towerLift', "Ascenseur de la Torre dell'Eco", 3);
      W.doors.push({ poi: 'towerRoof', x: cx + 6, z: cz + 6, y: top, yaw: 0, interior: 'towerDown', label: 'Redescendre' });
      sign("TORRE DELL'ECO", cx - 16.06, 7.5, cz, -Math.PI / 2, 14, 2, '#101010', '#ffd36a');
      return true;
    }
    if (is(-120, -40)) { // CAFÉ BIZZARRO (+ bâtiments voisins)
      lotGround('plaza', x0, z0, x1, z1);
      buildingBox(x1 - 18, cz - 10, x1, cz + 10, 11, 'fac_classic_0', { tag: 'cafe' });
      // terrasse
      const aw = new THREE.Mesh(new THREE.BoxGeometry(2.6, 0.12, 16), M.canvasA); aw.position.set(x1 + 1.3, 3.6, cz); aw.rotation.z = 0.25; aw.castShadow = true; scene.add(aw);
      for (let k = -1; k <= 1; k++) W.props.push({ type: 'cafeTable', x: x1 + 2.6, z: cz + k * 4.5 });
      sign('CAFÉ BIZZARRO', x1 + 0.06, 5.2, cz, Math.PI / 2, 9, 1.6, '#3a1020', '#ffcf4a');
      door('cafe', x1 + 0.08, cz, Math.PI / 2, 'cafe', 'Entrer — Café Bizzarro');
      buildingBox(x0, z0, x1 - 22, z1, 24, 'fac_classic_1');
      buildingBox(x1 - 18, z0, x1, cz - 14, 18, 'fac_brick_0'); buildingBox(x1 - 18, cz + 14, x1, z1, 16, 'fac_pastel_1');
      return true;
    }
    if (is(-280, 40)) { // APPARTEMENT DE JONAS
      lotGround('grass', x0, z0, x1, z1);
      buildingBox(cx - 14, z0, cx + 14, z0 + 16, 15, 'fac_pastel_2', { tag: 'apartment' });
      door('apartment', cx, z0 - 0.02, Math.PI, 'apartment', 'Entrer — Appartement');
      sign('RESIDENZA ROSA', cx, 4.2, z0 - 0.05, Math.PI, 7, 1.2, '#f6efe2', '#7a2f3f');
      house(x0 + 2, z1 - 14, x0 + 13, z1 - 3, 6, 'fac_pastel_0', true); house(x1 - 13, z1 - 14, x1 - 2, z1 - 3, 7, 'fac_pastel_3', false);
      tree(x0 + 4, z0 + 4, 'broad', 1.2); tree(x1 - 4, z0 + 4, 'broad', 1.1);
      return true;
    }
    if (is(360, -40)) { // GALLERIA SPECCHIO
      lotGround('asphaltLot', x0, z0, x1, z1);
      buildingBox(x0 + 2, z0, x1 - 2, z1 - 6, 22, 'fac_glass_1', { tag: 'mall' });
      const arch = new THREE.Mesh(new THREE.TorusGeometry(6, 0.5, 8, 24, Math.PI), M.metal); arch.position.set(cx, 6, z0 - 0.4); scene.add(arch);
      sign('GALLERIA SPECCHIO', cx, 14, z0 - 0.05, Math.PI, 22, 3, '#120a1f', '#ff7af0');
      door('mall', cx, z0 - 0.02, Math.PI, 'mall', 'Entrer — Galleria Specchio', 4);
      return true;
    }
    if (is(200, 120)) { // RISTORANTE LA SERPE
      lotGround('plaza', x0, z0, x1, z1);
      buildingBox(cx - 14, z0, cx + 14, z0 + 20, 9, 'fac_brick_1', { tag: 'restaurant' });
      buildingBox(x0, z0 + 24, x1, z1, 16, 'fac_classic_0');
      sign('RISTORANTE LA SERPE', cx, 6, z0 - 0.05, Math.PI, 12, 1.8, '#0e2a1a', '#7dff9a');
      door('restaurant', cx, z0 - 0.02, Math.PI, 'restaurant', 'Entrer — Ristorante La Serpe');
      for (let k = -1; k <= 1; k += 2) tree(cx + k * 10, z0 - 2, 'street', 0.8);
      return true;
    }
    if (is(120, 120)) { // COMMISSARIAT
      lotGround('concrete', x0, z0, x1, z1);
      buildingBox(cx - 20, z0, cx + 20, z0 + 26, 16, 'fac_office_0', { tag: 'police' });
      sign('POLIZIA — COMMISSARIAT', cx, 12, z0 - 0.05, Math.PI, 16, 2, '#0b2a5a', '#ffffff');
      door('police', cx, z0 - 0.02, Math.PI, 'police', 'Entrer — Commissariat', 3);
      for (let k = 0; k < 5; k++) W.parkSpots.push({ x: cx - 18 + k * 8, z: z1 - 8, yaw: 0, police: true });
      return true;
    }
    if (is(-40, 120)) { // HÔPITAL
      lotGround('concrete', x0, z0, x1, z1);
      buildingBox(x0 + 4, z0, x1 - 4, z0 + 30, 26, 'fac_office_1', { tag: 'hospital' });
      sign('OSPEDALE SAN MARCO', cx, 20, z0 - 0.05, Math.PI, 16, 2, '#ffffff', '#d01a2a');
      W.landmarks.hospital = { x: cx, z: z0 - 6 };
      return true;
    }
    if (is(-440, -200)) { // MAISON JOURDAIN (grand-père)
      lotGround('grass', x0, z0, x1, z1);
      house(x1 - 20, cz - 8, x1 - 2, cz + 8, 8, 'fac_classic_1', true);
      door('grandpa', x1 - 1.98, cz, Math.PI / 2, 'grandpa', 'Entrer — Maison Jourdain');
      for (let k = 0; k < 10; k++) tree(rand(x0 + 3, x1 - 26), rand(z0 + 3, z1 - 3), 'broad', rand(1, 1.6));
      const fence = B.get('wood', cx, cz); fence.walls(x0 + 1, 0.14, z0 + 1, x1 - 1, 1.1, z1 - 1, 2, 2, 0, 0, 3 | 8);
      W.landmarks.grandpa = { x: x1 - 11, z: cz };
      return true;
    }
    if (is(120, 280)) { // GARAGE TONINO
      lotGround('concrete', x0, z0, x1, z1);
      buildingBox(cx - 16, z0, cx + 16, z0 + 18, 8, 'fac_industrial_0', { tag: 'garage' });
      sign('GARAGE TONINO', cx, 6.5, z0 - 0.05, Math.PI, 10, 1.6, '#202020', '#ff8a2a');
      W.landmarks.garage = { x: cx, z: z0 - 4 };
      for (let k = 0; k < 3; k++) W.parkSpots.push({ x: cx - 10 + k * 10, z: z0 + 26, yaw: 0, sports: true });
      return true;
    }
    if (is(280, -40)) { // BOUTIQUE
      lotGround('asphaltLot', x0, z0, x1, z1);
      buildingBox(cx - 12, z0, cx + 12, z0 + 16, 12, 'fac_shop_0', { tag: 'boutique' });
      sign('BOUTIQUE STILE', cx, 5, z0 - 0.05, Math.PI, 9, 1.5, '#ffffff', '#a01a6a');
      W.landmarks.boutique = { x: cx, z: z0 - 3 };
      let t = x0; while (t < x1 - 6) { const w = Math.min(x1 - t, rand(10, 15)); buildingBox(t, z1 - 15, t + w, z1, rand(8, 18), fac('pastel')); t += w; }
      return true;
    }
    if (is(440, 40)) { // ÉPICERIE PESCE
      lotGround('asphaltLot', x0, z0, x1, z1);
      buildingBox(cx - 9, z0, cx + 9, z0 + 14, 7, 'fac_shop_1', { tag: 'shop' });
      sign('ALIMENTARI PESCE', cx, 5, z0 - 0.05, Math.PI, 9, 1.5, '#1a4a2a', '#ffffff');
      W.landmarks.shop = { x: cx, z: z0 - 3 };
      buildingBox(x0, z1 - 15, x1, z1, 14, 'fac_brick_1');
      return true;
    }
    if (is(-520, -40) || is(520, 200)) { // STATIONS-SERVICE
      lotGround('asphaltLot', x0, z0, x1, z1);
      const can = new THREE.BoxGeometry(26, 0.8, 14); B.get('white', cx, cz).geo(can, new THREE.Matrix4().makeTranslation(cx, 6, cz));
      B.get('neonPink', cx, cz).geo(new THREE.BoxGeometry(26.2, 0.25, 14.2), new THREE.Matrix4().makeTranslation(cx, 5.5, cz));
      for (const [px, pz] of [[-11, -5], [11, -5], [-11, 5], [11, 5]]) { B.get('white', cx, cz).geo(new THREE.BoxGeometry(0.6, 6, 0.6), new THREE.Matrix4().makeTranslation(cx + px, 3, cz + pz)); col.addCircle(cx + px, cz + pz, 0.4, 6); }
      for (const px of [-5, 5]) { B.get('fac_shop_0', cx, cz).box(cx + px - 1, 0.14, cz - 0.6, cx + px + 1, 1.9, cz + 0.6, 2); col.addBox(cx + px - 1, cx + px + 1, cz - 0.6, cz + 0.6, 1.9); }
      buildingBox(x0 + 2, z1 - 14, x0 + 22, z1 - 2, 5, 'fac_shop_0');
      sign('FIAMMA CARBURANTI', cx, 7.4, cz + 7.1, 0, 12, 1.6, '#111', '#ff4fb0');
      return true;
    }
    return false;
  }

  // ---------- PLAGE & PROMENADE ----------
  {
    const bw = B.get('wood', -280, 412);
    bw.top(-570, 0.16, 409, 18, 416, 3);
    bw.walls(-570, -1, 409, 18, 0.16, 416, 3, 3, 0, 0, 1);
    for (let x = -560; x < 10; x += 26) { W.lampSpots.push({ x, z: 415.2, yaw: Math.PI }); }
    for (let x = -550; x < 0; x += 18) { const z = rand(424, 448); W.palmSpots.push({ x: x + rand(-4, 4), z: z - 6 }); }
    // parasols et transats
    for (let k = 0; k < 40; k++) {
      const x = rand(-540, -10), z = rand(428, 452); const h = terrainHeight(x, z);
      const m = new THREE.Matrix4().makeTranslation(x, h + 2.2, z);
      B.get(pick(['canvasA', 'canvasB', 'canvasC']), x, z).geo(new THREE.ConeGeometry(1.6, 0.6, 12, 1, true), m);
      B.get('white', x, z).geo(new THREE.CylinderGeometry(0.04, 0.04, 2.3, 5), new THREE.Matrix4().makeTranslation(x, h + 1.1, z));
      B.get('white', x, z).geo(new THREE.BoxGeometry(0.7, 0.15, 1.9), new THREE.Matrix4().makeRotationY(rand(-0.4, 0.4)).setPosition(x + 1.1, h + 0.35, z + 0.3));
    }
    // poste de secours
    { const x = -300, z = 438, h = terrainHeight(x, z);
      B.get('wood', x, z).box(x - 1.6, h + 2.4, z - 1.6, x + 1.6, h + 4.6, z + 1.6, 2);
      for (const [a, b] of [[-1.4, -1.4], [1.4, -1.4], [-1.4, 1.4], [1.4, 1.4]]) B.get('white', x, z).geo(new THREE.BoxGeometry(0.15, 2.6, 0.15), new THREE.Matrix4().makeTranslation(x + a, h + 1.2, z + b));
      B.get('redRoof', x, z).geo(new THREE.ConeGeometry(2.6, 1.2, 4).rotateY(Math.PI / 4), new THREE.Matrix4().makeTranslation(x, h + 5.2, z)); }
    // GRANDE ROUE
    const fw = new THREE.Group(); fw.position.set(-110, 0, 452);
    const hub = new THREE.Group(); hub.position.y = 24; fw.add(hub);
    const rimG = new THREE.TorusGeometry(20, 0.3, 8, 64);
    for (const zz of [-1.2, 1.2]) { const r = new THREE.Mesh(rimG, M.white); r.position.z = zz; hub.add(r); }
    const neon = new THREE.Mesh(new THREE.TorusGeometry(20.4, 0.12, 6, 96), M.neonPink); hub.add(neon);
    const cabins = [];
    for (let k = 0; k < 16; k++) {
      const a = k / 16 * Math.PI * 2;
      const sp = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 20, 4), M.white); sp.position.set(Math.cos(a) * 10, Math.sin(a) * 10, 0); sp.rotation.z = a - Math.PI / 2; hub.add(sp);
      const cab = new THREE.Group(); cab.position.set(Math.cos(a) * 20, Math.sin(a) * 20, 0);
      const box = new THREE.Mesh(new THREE.BoxGeometry(1.8, 1.8, 1.8), [M.canvasA, M.canvasB, M.canvasC][k % 3]); box.position.y = -1.4; cab.add(box);
      hub.add(cab); cabins.push(cab);
    }
    for (const s of [-1, 1]) for (const zz of [-2.5, 2.5]) { const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 0.6, 27, 8), M.white); leg.position.set(s * 6.5, 12.5, zz); leg.rotation.z = s * 0.27; fw.add(leg); }
    fw.traverse((o) => { o.castShadow = true; }); scene.add(fw);
    W.animated.push({ type: 'ferris', hub, cabins });
    col.addBox(-118, -102, 449, 455, 4);
  }

  // ---------- PORT ----------
  {
    const qx0 = 20, qx1 = 600, qz0 = 409, qz1 = 482;
    B.get('concrete', 300, 440).top(qx0, 0.02, qz0, qx1, qz1, 12);
    B.get('concrete', 300, 482).walls(qx0, -9, qz0, qx1, 0.02, qz1, 6, 6, 0, 0, 1 | 4);
    B.get('darktrim', 300, 482).walls(qx0, 0.02, qz1 - 0.6, qx1, 0.4, qz1, 4, 4);
    col.addBox(qx0, qx1, qz1 - 0.6, qz1, 0.4);
    for (let x = 30; x < 590; x += 12) B.get('darktrim', x, qz1).geo(new THREE.CylinderGeometry(0.25, 0.3, 0.7, 8), new THREE.Matrix4().makeTranslation(x, 0.4, qz1 - 1.2));
    // entrepôt du port
    buildingBox(240, 426, 330, 462, 13, 'fac_industrial_1', { y0: 0.02, tag: 'warehouse' });
    sign('MORRICONI SHIPPING', 285, 10, 425.95, Math.PI, 16, 2, '#1a1a1a', '#ff6a3a');
    W.landmarks.warehouse = { x: 285, z: 420 };
    buildingBox(380, 430, 420, 460, 9, 'fac_industrial_0', { y0: 0.02 });
    containerStack(60, 420, 6, 2); containerStack(130, 440, 5, 1); containerStack(450, 418, 4, 2); containerStack(200, 466, 1, 3);
    // grues portiques
    for (const gx of [120, 190, 470]) {
      const g = new THREE.Group(); g.position.set(gx, 0, 474);
      const legG = new THREE.BoxGeometry(1, 34, 1); const mat = STD({ color: 0xd9a020, roughness: 0.5, metalness: 0.6 });
      for (const [a, b] of [[-6, -6], [6, -6], [-6, 6], [6, 6]]) { const l = new THREE.Mesh(legG, mat); l.position.set(a, 17, b); g.add(l); col.addCircle(gx + a, 474 + b, 0.8, 34); }
      const boom = new THREE.Mesh(new THREE.BoxGeometry(2, 2, 60), mat); boom.position.set(0, 34, 12); g.add(boom);
      const cab = new THREE.Mesh(new THREE.BoxGeometry(4, 3, 4), STD({ color: 0x334455 })); cab.position.set(0, 31, 4); g.add(cab);
      const cable = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 20), M.darktrim); cable.position.set(0, 24, 26); g.add(cable);
      g.traverse((o) => { o.castShadow = true; }); scene.add(g);
    }
    // cargo à quai
    const hull = new THREE.Shape(); hull.moveTo(0, 0); hull.lineTo(120, 0); hull.quadraticCurveTo(140, 0, 150, 10); hull.lineTo(-6, 10); hull.lineTo(0, 0);
    const hg = new THREE.ExtrudeGeometry(hull, { depth: 22, bevelEnabled: false });
    const ship = new THREE.Mesh(hg, STD({ color: 0x8a1d1d, roughness: 0.6, metalness: 0.3 })); ship.position.set(140, -5, 492); ship.castShadow = true; scene.add(ship);
    const deck = new THREE.Mesh(new THREE.BoxGeometry(150, 0.6, 22), STD({ color: 0x3a4a3a })); deck.position.set(212, 5.1, 503); scene.add(deck);
    col.addBox(134, 290, 492, 514, 5.2, -9, 'ship');
    const bridge = new THREE.Mesh(new THREE.BoxGeometry(14, 12, 18), M.white); bridge.position.set(150, 11, 503); bridge.castShadow = true; scene.add(bridge);
    for (let k = 0; k < 8; k++) { const m = new THREE.Mesh(new THREE.BoxGeometry(12, 2.6, 2.4), M[pick(M.containerKeys)]); m.position.set(180 + (k % 4) * 13, 6.3 + Math.floor(k / 4) * 2.6, 498 + (k % 2) * 5); scene.add(m); }
    // PHARE
    const lh = new THREE.Group(); lh.position.set(560, 0, 470);
    const tw = new THREE.Mesh(new THREE.CylinderGeometry(2.2, 3.4, 26, 20), M.white); tw.position.y = 13; lh.add(tw);
    for (let k = 0; k < 3; k++) { const b = new THREE.Mesh(new THREE.CylinderGeometry(2.25 + (2 - k) * 0.4, 2.3 + (2 - k) * 0.4, 2.5, 20), M.redRoof); b.position.y = 5 + k * 8; lh.add(b); }
    const lamp = new THREE.Mesh(new THREE.SphereGeometry(1.4, 16, 12), M.neonGold); lamp.position.y = 27.5; lh.add(lamp);
    const cap = new THREE.Mesh(new THREE.ConeGeometry(2.5, 2.5, 20), M.redRoof); cap.position.y = 30; lh.add(cap);
    const beam = new THREE.Mesh(new THREE.ConeGeometry(6, 80, 24, 1, true), new THREE.MeshBasicMaterial({ color: 0xfff0b0, transparent: true, opacity: 0.12, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }));
    beam.rotation.z = Math.PI / 2; beam.position.set(40, 0, 0); const beamPivot = new THREE.Group(); beamPivot.position.y = 27.5; beamPivot.add(beam); lh.add(beamPivot);
    lh.traverse((o) => { if (o.isMesh && o !== beam) o.castShadow = true; }); scene.add(lh);
    col.addCircle(560, 470, 3.4, 26);
    W.animated.push({ type: 'lighthouse', pivot: beamPivot, beam });
  }

  // ---------- OBSERVATOIRE ----------
  {
    const x = 680, z = -352; const pad = B.get('concrete', x, z); pad.top(x - 30, 0.05, z - 28, x + 30, z + 26, 10);
    const base = new THREE.Mesh(new THREE.CylinderGeometry(13, 13, 12, 40), M.marble); base.position.set(x, 6, z); base.castShadow = base.receiveShadow = true; scene.add(base);
    const dome = new THREE.Mesh(new THREE.SphereGeometry(13.2, 40, 20, 0, Math.PI * 2, 0, Math.PI / 2), M.metal); dome.position.set(x, 12, z); dome.castShadow = true; scene.add(dome);
    const slit = new THREE.Mesh(new THREE.BoxGeometry(2.4, 13.5, 13.5), M.darktrim); slit.position.set(x, 18, z + 2); scene.add(slit);
    col.addCircle(x, z, 13.2, 25.2); col.circles[col.circles.length - 1].walkable = true;
    W.doors.push({ poi: 'observatory', x, z: z + 15.5, yaw: 0, interior: null, label: 'Observatoire' });
    sign('OSSERVATORIO KANDA', x, 9, z + 13.1, 0, 12, 1.8, '#0a0f2a', '#9fd8ff');
    W.landmarks.observatory = { x, z: z + 18, domeTop: 25.2 };
  }

  // ---------- VILLA VALCOURT ----------
  {
    const x = 0, z = -850, h = 47;
    const yb = h; const gbF = 'fac_classic_0';
    B.get('marble', x, z).top(x - 50, h + 0.06, z - 40, x + 50, z + 38, 6);
    buildingBox(x - 30, z - 30, x + 30, z - 8, 16, gbF, { y0: yb, tag: 'villa' });
    buildingBox(x - 42, z - 26, x - 30, z - 6, 11, gbF, { y0: yb }); buildingBox(x + 30, z - 26, x + 42, z - 6, 11, gbF, { y0: yb });
    for (let k = -5; k <= 5; k++) { const cx = x + k * 5; B.get('marble', cx, z).geo(new THREE.CylinderGeometry(0.6, 0.7, 14, 16), new THREE.Matrix4().makeTranslation(cx, yb + 7, z - 5)); col.addCircle(cx, z - 5, 0.7, yb + 14, yb - 1); }
    B.get('marble', x, z).box(x - 30, yb + 14, z - 8, x + 30, yb + 15, z - 3, 4);
    B.get('gold', x, z).geo(new THREE.BoxGeometry(61, 0.4, 0.4), new THREE.Matrix4().makeTranslation(x, yb + 15.2, z - 3));
    const pool = new THREE.Mesh(new THREE.PlaneGeometry(26, 9).rotateX(-Math.PI / 2), M.water); pool.position.set(x, yb + 0.1, z + 12); scene.add(pool);
    B.get('marble', x, z).walls(x - 13.5, yb - 0.5, z + 7, x + 13.5, yb + 0.35, z + 17, 4, 4);
    col.addBox(x - 13.5, x + 13.5, z + 7, z + 17, yb + 0.35, yb - 5, 'pool');
    // murs d'enceinte et portail
    const wl = B.get('fac_brick_1', x, z);
    wl.walls(x - 52, yb, z + 34, x - 7, yb + 3.2, z + 35, 6, 6); col.addBox(x - 52, x - 7, z + 34, z + 35, yb + 3.2, yb - 5);
    wl.walls(x + 7, yb, z + 34, x + 52, yb + 3.2, z + 35, 6, 6); col.addBox(x + 7, x + 52, z + 34, z + 35, yb + 3.2, yb - 5);
    wl.walls(x - 53, yb, z - 40, x - 52, yb + 3.2, z + 35, 6, 6); col.addBox(x - 53, x - 52, z - 40, z + 35, yb + 3.2, yb - 5);
    wl.walls(x + 52, yb, z - 40, x + 53, yb + 3.2, z + 35, 6, 6); col.addBox(x + 52, x + 53, z - 40, z + 35, yb + 3.2, yb - 5);
    for (const s of [-1, 1]) { B.get('marble', x, z).box(x + s * 7 - 1, yb, z + 33.5, x + s * 7 + 1, yb + 5, z + 35.5, 2); B.get('gold', x, z).geo(new THREE.SphereGeometry(0.7, 12, 8), new THREE.Matrix4().makeTranslation(x + s * 7, yb + 5.6, z + 34.5)); }
    for (let k = 0; k < 14; k++) { const a = k / 14; W.treeSpots.push({ x: x - 46 + a * 92, z: z + 30, kind: 'cypress', s: 1.2, y: yb }); }
    sign('VILLA VALCOURT', x, yb + 11, z - 7.9, 0, 14, 2, '#140010', '#ffcf4a');
    W.landmarks.villa = { x, y: yb, z: z + 24, arena: { x, z: z + 22 } };
  }

  // ---------- FEUX TRICOLORES (instanciés) ----------
  {
    const n = W.trafficLights.length;
    const poleM = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.09, 0.11, 4.6, 6), M.darktrim, n);
    const headM = new THREE.InstancedMesh(new THREE.BoxGeometry(0.45, 1.3, 0.4), M.darktrim, n);
    const lampG = new THREE.SphereGeometry(0.13, 8, 6);
    const lampMat = new THREE.MeshBasicMaterial({ color: 0xffffff });
    const lamps = new THREE.InstancedMesh(lampG, lampMat, n * 3);
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(1, 1, 1), e = new THREE.Euler();
    W.trafficLights.forEach((t, k) => {
      m.makeTranslation(t.x, 2.3, t.z); poleM.setMatrixAt(k, m);
      e.set(0, t.yaw, 0); q.setFromEuler(e);
      m.compose(new THREE.Vector3(t.x, 4.2, t.z), q, s); headM.setMatrixAt(k, m);
      for (let c = 0; c < 3; c++) {
        const off = new THREE.Vector3(0, 0.4 - c * 0.4, 0.22).applyQuaternion(q);
        m.makeTranslation(t.x + off.x, 4.2 + off.y, t.z + off.z); lamps.setMatrixAt(k * 3 + c, m);
        lamps.setColorAt(k * 3 + c, new THREE.Color(0x111111));
      }
      col.addCircle(t.x, t.z, 0.15, 4.6);
    });
    poleM.castShadow = headM.castShadow = true;
    scene.add(poleM, headM, lamps);
    W.trafficLampMesh = lamps;
  }

  const meshes = B.flush(scene, M);
  W.staticMeshes = meshes;
  return W;
}
