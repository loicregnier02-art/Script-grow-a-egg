// Intérieurs visitables (appartement, café, restaurant, commissariat, maison du grand-père, galerie marchande).
// Ils sont construits hors-carte (au-dessus de la mer) et rejoints par fondu, comme dans les grands mondes ouverts.
import * as THREE from 'three';
import * as TX from '../gfx/textures.js';

const STD = (o) => new THREE.MeshStandardMaterial(o);
export const INTERIORS = {};

export function buildInteriors(G) {
  const { scene, col } = G;
  const Y = 400; let ox = -1600;
  const make = (key, w, d, h, o) => {
    const cx = ox, cz = 2400; ox += Math.max(w, 30) + 30;
    const g = new THREE.Group(); scene.add(g);
    const floorMat = o.floor; const wallMat = o.wall;
    const fl = new THREE.Mesh(new THREE.PlaneGeometry(w, d).rotateX(-Math.PI / 2), floorMat); fl.position.set(cx, Y, cz); fl.receiveShadow = true; g.add(fl);
    const ce = new THREE.Mesh(new THREE.PlaneGeometry(w, d).rotateX(Math.PI / 2), STD({ color: 0xe8e2d6, roughness: 0.9 })); ce.position.set(cx, Y + h, cz); g.add(ce);
    const wallG = (W, H) => new THREE.PlaneGeometry(W, H);
    const walls = [[0, -d / 2, 0, w], [0, d / 2, Math.PI, w], [-w / 2, 0, Math.PI / 2, d], [w / 2, 0, -Math.PI / 2, d]];
    for (const [x, z, ry, W] of walls) { const m = new THREE.Mesh(wallG(W, h), wallMat); m.position.set(cx + x, Y + h / 2, cz + z); m.rotation.y = ry; m.receiveShadow = true; g.add(m); }
    // plinthes
    const trim = STD({ color: 0x3a2a1e, roughness: 0.6 });
    for (const [x, z, ry, W] of walls) { const m = new THREE.Mesh(new THREE.BoxGeometry(W, 0.15, 0.04), trim); m.position.set(cx + x, Y + 0.075, cz + z); m.rotation.y = ry; g.add(m); }
    col.addBox(cx - w / 2 - 2, cx + w / 2 + 2, cz - d / 2 - 2, cz + d / 2 + 2, Y, Y - 5);
    col.addBox(cx - w / 2 - 1, cx - w / 2, cz - d / 2, cz + d / 2, Y + h, Y - 1); col.addBox(cx + w / 2, cx + w / 2 + 1, cz - d / 2, cz + d / 2, Y + h, Y - 1);
    col.addBox(cx - w / 2, cx + w / 2, cz - d / 2 - 1, cz - d / 2, Y + h, Y - 1); col.addBox(cx - w / 2, cx + w / 2, cz + d / 2, cz + d / 2 + 1, Y + h, Y - 1);
    const I = { key, cx, cz, y: Y, w, d, h, group: g, lights: [], spawn: new THREE.Vector3(cx, Y, cz + d / 2 - 1.5), exitYaw: Math.PI, label: o.label };
    // éléments
    I.box = (x, y, z, bw, bh, bd, mat, solid = true, ry = 0) => { const m = new THREE.Mesh(new THREE.BoxGeometry(bw, bh, bd), mat); m.position.set(cx + x, Y + y + bh / 2, cz + z); m.rotation.y = ry; m.castShadow = m.receiveShadow = true; g.add(m); if (solid) { const hw = ry ? bd / 2 : bw / 2, hd = ry ? bw / 2 : bd / 2; col.addBox(cx + x - hw, cx + x + hw, cz + z - hd, cz + z + hd, Y + y + bh, Y - 1); } return m; };
    I.cyl = (x, y, z, r, hh, mat, solid = true) => { const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, hh, 20), mat); m.position.set(cx + x, Y + y + hh / 2, cz + z); m.castShadow = true; g.add(m); if (solid) col.addCircle(cx + x, cz + z, r, Y + y + hh, Y - 1); return m; };
    I.light = (x, y, z, color = 0xffe2b0, intensity = 14) => { I.lights.push({ pos: new THREE.Vector3(cx + x, Y + y, cz + z), color, intensity }); const b = new THREE.Mesh(new THREE.SphereGeometry(0.18, 12, 8), STD({ color: 0xffffff, emissive: color, emissiveIntensity: 3 })); b.position.set(cx + x, Y + y, cz + z); g.add(b); };
    I.sign = (text, x, y, z, ry, sw = 3, sh = 0.8, bg, fg) => { const t = TX.signTex(text, bg, fg); const m = new THREE.Mesh(new THREE.PlaneGeometry(sw, sh), STD({ map: t, emissiveMap: t, emissive: 0xffffff, emissiveIntensity: 0.6 })); m.position.set(cx + x, Y + y, cz + z); m.rotation.y = ry; g.add(m); return m; };
    I.at = (x, z, y = 0) => new THREE.Vector3(cx + x, Y + y, cz + z);
    // porte de sortie
    I.box(0, 0, d / 2 - 0.05, 1.6, 2.5, 0.1, STD({ color: 0x5a3a22, roughness: 0.6 }), false);
    INTERIORS[key] = I; o.fill && o.fill(I);
    G.interactables.push({ pos: new THREE.Vector3(cx, Y, cz + d / 2 - 0.8), label: 'Sortir', radius: 0.8, onUse: () => G.leaveInterior(), interior: key });
    return I;
  };
  const wood = STD({ map: TX.woodTex(), roughness: 0.6 });
  const darkWood = STD({ color: 0x4a2e1c, roughness: 0.5 });
  const fabric = (c) => STD({ color: c, roughness: 0.95 });
  const metal = STD({ color: 0xc0c4c8, metalness: 0.9, roughness: 0.25 });
  const white = STD({ color: 0xf4f0e8, roughness: 0.5 });
  const plaster = (c) => STD({ map: TX.plasterTex(c), roughness: 0.95 });
  const mirror = STD({ color: 0xffffff, metalness: 1, roughness: 0.02, envMapIntensity: 2.5 });

  make('apartment', 10, 12, 3.2, { floor: wood, wall: plaster('#d9c9b0'), label: 'Appartement',
    fill: (I) => {
      I.box(-3.4, 0, -4.2, 2.2, 0.5, 3.4, fabric('#2a3a6a')); I.box(-3.4, 0.5, -5.6, 2.2, 0.3, 0.6, white, false);
      I.box(2.5, 0, -5.2, 3, 0.9, 0.9, darkWood); I.box(3.6, 0.9, -5.4, 0.8, 0.5, 0.1, STD({ color: 0x111111, emissive: 0x2a4aaa, emissiveIntensity: 0.6 }), false);
      I.box(-3.6, 0, 1.5, 1.4, 0.8, 3.4, fabric('#7a2a2a')); I.box(0, 0, 1.5, 1.6, 0.45, 1, darkWood);
      I.box(4.4, 0, 1.5, 0.6, 1.8, 3, darkWood); I.box(4.68, 1.0, 1.5, 0.02, 0.8, 1.4, STD({ color: 0x000000, emissive: 0x334466, emissiveIntensity: 0.5 }), false);
      I.sign('GO GO GO', -4.95, 2, -1, Math.PI / 2, 2, 0.9, '#1a0a2a', '#ff5fd2'); I.sign('PORTO FIAMMA FC', 4.95, 2, -3, -Math.PI / 2, 2.4, 0.7, '#0a3a1a', '#ffffff');
      I.box(0, 0, -5.6, 2, 2.2, 0.2, STD({ color: 0xbfe4ff, emissive: 0x9fd0ff, emissiveIntensity: 0.9 }), false); // fenêtre lumineuse
      I.light(0, 3, -1); I.light(-3, 2.9, 3, 0xffd0a0, 8);
      I.letter = I.at(2.2, -5.2, 0.95);
    } });
  make('cafe', 16, 12, 3.6, { floor: STD({ map: TX.tileFloorTex('#e9e0cf', '#3b2a22'), roughness: 0.35 }), wall: plaster('#a8463a'), label: 'Café Bizzarro',
    fill: (I) => {
      I.box(0, 0, -4.2, 9, 1.1, 0.9, darkWood); I.box(0, 1.1, -4.2, 9.2, 0.06, 1.0, STD({ color: 0x2a2a2a, roughness: 0.2, metalness: 0.4 }), false);
      I.box(-2.5, 1.16, -4.4, 0.8, 0.6, 0.5, metal, false); I.box(-5.9, 0, -5.6, 2.6, 2.6, 0.5, darkWood);
      for (let k = 0; k < 4; k++) I.box(-3 + k * 2, 1.6, -5.8, 1.6, 0.05, 0.3, darkWood, false);
      for (const [x, z] of [[-5, 0], [-1.5, 1], [2, 0], [5, 1.5], [-4, 3.5], [3, 3.6]]) { I.cyl(x, 0, z, 0.55, 0.76, STD({ color: 0xf0f0f0, roughness: 0.25, metalness: 0.3 })); I.box(x + 0.8, 0, z, 0.45, 0.45, 0.45, fabric('#3a1010'), false); I.box(x - 0.8, 0, z, 0.45, 0.45, 0.45, fabric('#3a1010'), false); }
      I.sign('CAFÉ BIZZARRO', 0, 2.8, -5.95, 0, 4, 0.9, '#2a0a12', '#ffcf4a');
      I.light(-4, 3.3, 0); I.light(2, 3.3, 0); I.light(0, 3.3, -3.5, 0xffb070, 10);
      I.spawn.set(I.cx, I.y, I.cz + 4.5);
    } });
  make('restaurant', 18, 14, 3.8, { floor: STD({ map: TX.tileFloorTex('#1a3a24', '#0e1a12'), roughness: 0.3 }), wall: plaster('#3a2a20'), label: 'Ristorante La Serpe',
    fill: (I) => {
      for (const [x, z] of [[-5, -2], [0, -2], [5, -2], [-5, 2.5], [5, 2.5]]) { I.box(x, 0, z, 2.2, 0.76, 1.2, STD({ color: 0xf4f0e8, roughness: 0.9 })); }
      I.box(0, 0, -5.4, 5, 0.8, 1.8, darkWood); I.box(0, 0, -6.4, 1.2, 1.6, 0.7, fabric('#5a0f0f'));
      I.sign('LA SERPE', 0, 3, -6.95, 0, 4, 1, '#0e2a1a', '#7dff9a');
      I.light(-5, 3.4, 0, 0x9affb0, 10); I.light(5, 3.4, 0, 0x9affb0, 10); I.light(0, 3.4, -4, 0xffd0a0, 12);
    } });
  make('police', 18, 14, 3.6, { floor: STD({ map: TX.tileFloorTex('#c8c8c4', '#9a9a96'), roughness: 0.4 }), wall: plaster('#c9d2d8'), label: 'Commissariat',
    fill: (I) => {
      I.box(0, 0, -1, 7, 1.1, 0.8, STD({ color: 0x2a3a5a })); for (const x of [-6, -3, 3, 6]) { I.box(x, 0, 3, 1.6, 0.76, 0.9, darkWood); }
      for (let k = 0; k < 8; k++) I.box(-8.5 + k * 0.35, 0, -5.2, 0.06, 3.2, 0.06, metal);
      I.sign('POLIZIA', 0, 2.8, -6.95, 0, 4, 1, '#0b2a5a', '#ffffff');
      I.light(-4, 3.3, 0, 0xe0f0ff); I.light(4, 3.3, 0, 0xe0f0ff);
    } });
  make('grandpa', 14, 12, 3.4, { floor: wood, wall: plaster('#8a7a5a'), label: 'Maison Jourdain',
    fill: (I) => {
      I.box(-5, 0, -5.4, 3, 2.6, 0.6, darkWood); I.box(5, 0, -5.4, 3, 2.6, 0.6, darkWood);
      I.box(0, 0, -5.6, 2.2, 1.4, 0.6, STD({ color: 0x5a5048, roughness: 0.95 })); I.box(0, 0.1, -5.25, 1.2, 0.8, 0.1, STD({ color: 0x110500, emissive: 0xff6a1a, emissiveIntensity: 1.5 }), false);
      I.box(-4.5, 0, 1.5, 1.8, 1.0, 0.8, STD({ color: 0x111111, roughness: 0.2, metalness: 0.3 })); // piano
      I.box(2, 0, 1, 1.8, 0.8, 1.2, fabric('#5a3a2a')); I.box(3.5, 0, 3, 1.2, 0.76, 1.2, darkWood);
      I.light(0, 3.1, 0, 0xffc890, 10); I.light(0, 1.2, -4.8, 0xff7a2a, 6);
      I.photo = I.at(-5, -5, 1.2); I.musicbox = I.at(3.5, 3, 0.8); I.key = I.at(-4.5, 1.5, 1.0); I.vault = I.at(0, -5.2, 0);
    } });
  make('mall', 44, 34, 9, { floor: STD({ map: TX.tileFloorTex('#f2eee6', '#c9c2b6'), roughness: 0.15, metalness: 0.1 }), wall: plaster('#e8e4dc'), label: 'Galleria Specchio',
    fill: (I) => {
      for (const [x, z] of [[-12, -8], [12, -8], [-12, 6], [12, 6], [0, -12]]) I.cyl(x, 0, z, 0.9, 9, white);
      for (let k = 0; k < 6; k++) { const x = -18 + k * 7.2; I.box(x, 0, -16.6, 5, 4, 0.3, STD({ color: [0xff6a8a, 0x6ad0ff, 0xffd06a, 0x9aff8a, 0xc07aff, 0xff9a4a][k], emissive: [0xff6a8a, 0x6ad0ff, 0xffd06a, 0x9aff8a, 0xc07aff, 0xff9a4a][k], emissiveIntensity: 0.35 }), false); }
      for (const [x, z, ry] of [[-21.9, -6, Math.PI / 2], [-21.9, 6, Math.PI / 2], [21.9, -6, -Math.PI / 2], [21.9, 6, -Math.PI / 2], [-8, -16.9, 0], [8, -16.9, 0]]) { const m = new THREE.Mesh(new THREE.PlaneGeometry(6, 6), mirror); m.position.set(I.cx + x, I.y + 3.2, I.cz + z); m.rotation.y = ry; I.group.add(m); }
      I.cyl(0, 0, 0, 3, 0.6, STD({ color: 0xffffff, roughness: 0.2 })); const w = new THREE.Mesh(new THREE.CircleGeometry(2.7, 32).rotateX(-Math.PI / 2), STD({ color: 0x3aa0d0, roughness: 0.05, metalness: 0.2 })); w.position.set(I.cx, I.y + 0.62, I.cz); I.group.add(w);
      I.sign('GALLERIA SPECCHIO', 0, 7, -16.9, 0, 10, 1.6, '#120a1f', '#ff7af0');
      I.light(-10, 8, 0, 0xffffff, 40); I.light(10, 8, 0, 0xffffff, 40); I.light(0, 8, -10, 0xffe0f0, 30);
      I.spawn.set(I.cx, I.y, I.cz + 14);
    } });
  return INTERIORS;
}
