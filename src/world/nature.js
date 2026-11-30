// Végétation instanciée (arbres, palmiers, cyprès, forêts) avec balancement au vent, lampadaires et mobilier urbain.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { terrainHeight, districtAt, mountainRoadInfo, SEA_LEVEL } from './layout.js';
import { seed, rand, chance, fbm } from '../core/util.js';

function colorize(g, c) {
  const n = g.attributes.position.count; const a = new Float32Array(n * 3); const col = new THREE.Color(c);
  for (let i = 0; i < n; i++) { const v = 0.85 + Math.random() * 0.3; a[i * 3] = col.r * v; a[i * 3 + 1] = col.g * v; a[i * 3 + 2] = col.b * v; }
  g.setAttribute('color', new THREE.BufferAttribute(a, 3)); return g;
}
const nonIdx = (g) => (g.index ? g.toNonIndexed() : g);

function treeGeo(kind) {
  const parts = [];
  if (kind === 'broad' || kind === 'street') {
    const t = new THREE.CylinderGeometry(0.18, 0.32, 4, 7); t.translate(0, 2, 0); parts.push(colorize(nonIdx(t), 0x5a4030));
    const leaf = kind === 'street' ? 0x5f8f3a : 0x4f7f32;
    for (let k = 0; k < 6; k++) {
      const s = new THREE.IcosahedronGeometry(k === 0 ? 2.2 : 1.5 + Math.random() * 0.6, 1);
      const a = k / 6 * Math.PI * 2; s.translate(k === 0 ? 0 : Math.cos(a) * 1.4, k === 0 ? 5.6 : 4.6 + Math.random() * 1.6, k === 0 ? 0 : Math.sin(a) * 1.4);
      parts.push(colorize(nonIdx(s), leaf));
    }
  } else if (kind === 'pine') {
    const t = new THREE.CylinderGeometry(0.15, 0.3, 3, 6); t.translate(0, 1.5, 0); parts.push(colorize(nonIdx(t), 0x4a3426));
    for (let k = 0; k < 4; k++) { const c = new THREE.ConeGeometry(2.6 - k * 0.55, 3.2, 9); c.translate(0, 3 + k * 1.9, 0); parts.push(colorize(nonIdx(c), 0x2f5a2e)); }
  } else if (kind === 'cypress') {
    const t = new THREE.CylinderGeometry(0.12, 0.2, 1.5, 6); t.translate(0, 0.75, 0); parts.push(colorize(nonIdx(t), 0x4a3426));
    const c = new THREE.SphereGeometry(1, 10, 10); c.scale(1.1, 4.8, 1.1); c.translate(0, 5.4, 0); parts.push(colorize(nonIdx(c), 0x2c4f2a));
  } else if (kind === 'palm') {
    const pts = []; for (let k = 0; k <= 8; k++) pts.push(new THREE.Vector3(Math.sin(k / 8 * 1.2) * 1.1, k * 1.1, 0));
    const curve = new THREE.CatmullRomCurve3(pts); const t = new THREE.TubeGeometry(curve, 10, 0.22, 6); parts.push(colorize(nonIdx(t), 0x7a6247));
    const top = pts[pts.length - 1];
    for (let k = 0; k < 8; k++) {
      const leaf = new THREE.PlaneGeometry(0.9, 4.2, 1, 4); const p = leaf.attributes.position;
      for (let i = 0; i < p.count; i++) { const y = p.getY(i) + 2.1; p.setZ(i, -y * y * 0.07); p.setY(i, y); }
      leaf.rotateX(-1.0); leaf.rotateY(k / 8 * Math.PI * 2); leaf.translate(top.x, top.y, top.z);
      parts.push(colorize(nonIdx(leaf), 0x4f8a35));
    }
  }
  for (const p of parts) { if (p.attributes.uv) p.deleteAttribute('uv'); }
  return mergeGeometries(parts);
}

function windMaterial(uniforms) {
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.85, side: THREE.DoubleSide });
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = uniforms.uTime; sh.uniforms.uWind = uniforms.uWind;
    sh.vertexShader = 'uniform float uTime; uniform float uWind;\n' + sh.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      #ifdef USE_INSTANCING
        vec2 ip = vec2(instanceMatrix[3].x, instanceMatrix[3].z);
      #else
        vec2 ip = vec2(0.0);
      #endif
      float sw = max(0.0, position.y - 1.5) / 8.0;
      transformed.x += sin(uTime * 1.6 + ip.x * 0.13 + ip.y * 0.07) * sw * sw * (0.25 + uWind * 0.9);
      transformed.z += cos(uTime * 1.3 + ip.y * 0.11) * sw * sw * (0.15 + uWind * 0.6);`);
  };
  return m;
}

export function buildNature(scene, W, col, quality) {
  seed(777);
  const uniforms = { uTime: { value: 0 }, uWind: { value: 0.3 } };
  const mat = windMaterial(uniforms);
  const spots = { broad: [], street: [], pine: [], cypress: [], palm: [] };
  for (const t of W.treeSpots) spots[t.kind].push(t);
  for (const p of W.palmSpots) { spots.palm.push({ ...p, s: rand(0.9, 1.25) }); col.addCircle(p.x, p.z, 0.35, 8); }
  // forêts procédurales (collines et montagne)
  const density = [0.45, 0.7, 1, 1.3][quality];
  for (let k = 0; k < 9000 * density; k++) {
    const x = rand(-990, 990), z = rand(-1050, 400);
    const d = districtAt(x, z); if (d !== 'forest' && d !== 'mountain') continue;
    if (fbm(x * 0.01, z * 0.01, 3) < 0.42) continue;
    const h = terrainHeight(x, z); if (h < SEA_LEVEL + 0.5) continue;
    if (d === 'mountain' && x > -140 && x < 140 && z > -830) { if (mountainRoadInfo(x, z).d < 12) continue; }
    if (Math.hypot(x, z + 850) < 90) continue;
    if (Math.hypot(x - 680, z + 340) < 50 || (x > 560 && Math.abs(z + 320) < 14)) continue;
    if (x > -580 && x < 580 && z > -580) continue;
    const kind = h > 40 || chance(0.55) ? 'pine' : 'broad';
    spots[kind].push({ x, z, s: rand(0.8, 1.6), y: h });
    if (Math.hypot(x, z) < 1200) col.addCircle(x, z, 0.45, h + 8, h - 2);
  }
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), s = new THREE.Vector3(), p = new THREE.Vector3();
  const meshes = [];
  for (const kind of Object.keys(spots)) {
    const list = spots[kind]; if (!list.length) continue;
    const im = new THREE.InstancedMesh(treeGeo(kind), mat, list.length);
    list.forEach((t, i) => {
      const y = t.y ?? (terrainHeight(t.x, t.z));
      e.set(0, rand(0, 6.28), 0); q.setFromEuler(e); s.setScalar(t.s || 1); s.y *= rand(0.9, 1.15); p.set(t.x, y, t.z);
      m4.compose(p, q, s); im.setMatrixAt(i, m4);
    });
    im.castShadow = true; im.receiveShadow = true; im.computeBoundingSphere();
    scene.add(im); meshes.push(im);
  }

  // LAMPADAIRES
  const lampGeo = (() => {
    const pole = new THREE.CylinderGeometry(0.08, 0.13, 6, 6); pole.translate(0, 3, 0);
    const arm = new THREE.BoxGeometry(0.08, 0.08, 1.6); arm.translate(0, 5.9, 0.75);
    const base = new THREE.CylinderGeometry(0.22, 0.26, 0.5, 8); base.translate(0, 0.25, 0);
    return mergeGeometries([pole, arm, base].map((g) => { g.deleteAttribute('uv'); return nonIdx(g); }));
  })();
  const headGeo = new THREE.BoxGeometry(0.35, 0.16, 0.7); headGeo.translate(0, 5.82, 1.4);
  const n = W.lampSpots.length;
  const poles = new THREE.InstancedMesh(lampGeo, new THREE.MeshStandardMaterial({ color: 0x2c3036, roughness: 0.5, metalness: 0.7 }), n);
  const headMat = new THREE.MeshStandardMaterial({ color: 0xfff4d6, emissive: 0xffd9a0, emissiveIntensity: 0 });
  const heads = new THREE.InstancedMesh(headGeo, headMat, n);
  W.lampSpots.forEach((l, i) => {
    e.set(0, l.yaw || 0, 0); q.setFromEuler(e); s.setScalar(l.tall ? 1.25 : 1); p.set(l.x, l.y ?? 0.14, l.z);
    m4.compose(p, q, s); poles.setMatrixAt(i, m4); heads.setMatrixAt(i, m4);
    const fx = Math.sin(l.yaw || 0), fz = Math.cos(l.yaw || 0);
    l.lx = l.x + fx * 1.4 * (l.tall ? 1.25 : 1); l.lz = l.z + fz * 1.4 * (l.tall ? 1.25 : 1); l.ly = (l.y ?? 0.14) + 5.6 * (l.tall ? 1.25 : 1);
    col.addCircle(l.x, l.z, 0.15, 6, -2 + (l.y || 0));
  });
  poles.castShadow = true; scene.add(poles, heads);
  W.lampHeadMat = headMat;

  // BANCS
  const benchGeo = (() => {
    const seat = new THREE.BoxGeometry(1.8, 0.08, 0.5); seat.translate(0, 0.46, 0);
    const back = new THREE.BoxGeometry(1.8, 0.45, 0.06); back.rotateX(-0.15); back.translate(0, 0.78, -0.24);
    const l1 = new THREE.BoxGeometry(0.08, 0.46, 0.45); l1.translate(-0.8, 0.23, 0);
    const l2 = l1.clone(); l2.translate(1.6, 0, 0);
    return mergeGeometries([seat, back, l1, l2].map((g) => nonIdx(g)));
  })();
  const benches = new THREE.InstancedMesh(benchGeo, new THREE.MeshStandardMaterial({ color: 0x7a4f2e, roughness: 0.7 }), W.benchSpots.length);
  W.benchSpots.forEach((b, i) => { e.set(0, b.yaw, 0); q.setFromEuler(e); p.set(b.x, 0.14, b.z); s.setScalar(1); m4.compose(p, q, s); benches.setMatrixAt(i, m4); b.taken = false; });
  benches.castShadow = true; scene.add(benches);

  // tables de terrasse
  for (const pr of W.props) {
    if (pr.type === 'cafeTable') {
      const g = new THREE.Group(); g.position.set(pr.x, 0.14, pr.z);
      const top = new THREE.Mesh(new THREE.CylinderGeometry(0.45, 0.45, 0.04, 16), new THREE.MeshStandardMaterial({ color: 0xeeeeee, metalness: 0.6, roughness: 0.3 })); top.position.y = 0.74; g.add(top);
      const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 0.72, 6), new THREE.MeshStandardMaterial({ color: 0x222222 })); leg.position.y = 0.36; g.add(leg);
      for (const a of [0, Math.PI]) { const ch = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.06, 0.42), new THREE.MeshStandardMaterial({ color: 0x8a2a2a })); ch.position.set(Math.cos(a) * 0.7, 0.45, Math.sin(a) * 0.7); g.add(ch); }
      g.traverse((o) => { o.castShadow = true; }); scene.add(g);
      col.addCircle(pr.x, pr.z, 0.5, 0.8);
    }
  }
  return { uniforms, meshes, update(t, wind) { uniforms.uTime.value = t; uniforms.uWind.value = wind; } };
}
