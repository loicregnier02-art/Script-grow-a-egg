// Relief (collines, montagne, plage) et mer.
import * as THREE from 'three';
import { terrainHeight, SEA_LEVEL, districtAt } from './layout.js';
import { fbm, smoothstep } from '../core/util.js';
import * as TX from '../gfx/textures.js';

export function buildTerrain(scene) {
  const X0 = -1000, X1 = 1000, Z0 = -1060, Z1 = 760, NX = 250, NZ = 228;
  const g = new THREE.PlaneGeometry(X1 - X0, Z1 - Z0, NX, NZ); g.rotateX(-Math.PI / 2);
  g.translate((X0 + X1) / 2, 0, (Z0 + Z1) / 2);
  const pos = g.attributes.position; const cols = new Float32Array(pos.count * 3);
  const c = new THREE.Color();
  const grass = new THREE.Color(0x5f8c3e), dry = new THREE.Color(0xa59a5a), forest = new THREE.Color(0x3b6a30), rock = new THREE.Color(0x7d766c), sand = new THREE.Color(0xe2cf9c), wetSand = new THREE.Color(0xb59f72), seabed = new THREE.Color(0x6c8f86);
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), z = pos.getZ(i);
    let h = terrainHeight(x, z);
    const inCity = x > -578 && x < 578 && z > -578 && z < 409;
    if (inCity) h = -0.06;
    pos.setY(i, h);
    const n = fbm(x * 0.02, z * 0.02, 3);
    // pente approximative
    const s = Math.abs(terrainHeight(x + 4, z) - terrainHeight(x - 4, z)) + Math.abs(terrainHeight(x, z + 4) - terrainHeight(x, z - 4));
    const d = districtAt(x, z);
    if (z > 409 && x < 20) { c.copy(sand).lerp(wetSand, smoothstep(-0.2, -1.2, h)); if (h < SEA_LEVEL - 0.5) c.copy(seabed); }
    else if (h < SEA_LEVEL - 0.3) c.copy(seabed);
    else if (d === 'mountain') { c.copy(forest).lerp(dry, n * 0.8).lerp(rock, smoothstep(2, 8, s)); }
    else if (d === 'forest') { c.copy(forest).lerp(grass, n).lerp(rock, smoothstep(3, 9, s)); }
    else c.copy(grass).lerp(dry, n * 0.7);
    cols[i * 3] = c.r; cols[i * 3 + 1] = c.g; cols[i * 3 + 2] = c.b;
  }
  g.setAttribute('color', new THREE.BufferAttribute(cols, 3));
  g.computeVertexNormals();
  const det = TX.groundDetail().clone(); det.needsUpdate = true; det.repeat.set(220, 200);
  const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.97, map: det });
  const mesh = new THREE.Mesh(g, mat); mesh.receiveShadow = true; mesh.matrixAutoUpdate = false; mesh.updateMatrix();
  scene.add(mesh);

  // MER
  const wn = TX.waterNormal();
  const n1 = wn.clone(); n1.needsUpdate = true; n1.repeat.set(220, 220);
  const n2 = wn.clone(); n2.needsUpdate = true; n2.repeat.set(90, 90);
  const sea = new THREE.Mesh(new THREE.PlaneGeometry(9000, 9000).rotateX(-Math.PI / 2), new THREE.MeshPhysicalMaterial({
    color: 0x0d4f6e, roughness: 0.06, metalness: 0.0, normalMap: n1, normalScale: new THREE.Vector2(0.55, 0.55),
    clearcoat: 1, clearcoatRoughness: 0.04, clearcoatNormalMap: n2, clearcoatNormalScale: new THREE.Vector2(0.35, 0.35),
    transparent: true, opacity: 0.9, envMapIntensity: 1.3,
  }));
  sea.position.set(0, SEA_LEVEL, 2500); sea.receiveShadow = true;
  scene.add(sea);
  return { mesh, sea, update(t) { n1.offset.set(t * 0.004, t * 0.0025); n2.offset.set(-t * 0.0021, t * 0.0035); } };
}
