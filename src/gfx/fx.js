// Effets : particules GPU (étincelles, fumée, poussière, aura), poings fantômes du barrage, ondes de choc,
// onomatopées manga et symboles de menace (overlay HTML projeté en 3D).
import * as THREE from 'three';
import { sparkTex, smokeTex } from './textures.js';
import { frand, clamp } from '../core/util.js';

class Particles {
  constructor(scene, max, map, additive) {
    this.max = max; this.n = 0;
    const g = new THREE.BufferGeometry();
    this.pos = new Float32Array(max * 3); this.col = new Float32Array(max * 4); this.size = new Float32Array(max);
    g.setAttribute('position', new THREE.BufferAttribute(this.pos, 3));
    g.setAttribute('color', new THREE.BufferAttribute(this.col, 4));
    g.setAttribute('size', new THREE.BufferAttribute(this.size, 1));
    this.p = [];
    for (let i = 0; i < max; i++) this.p.push({ life: 0, max: 1, x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, g: 0, drag: 0, s0: 1, s1: 1, r: 1, gg: 1, b: 1, a: 1 });
    const m = new THREE.ShaderMaterial({
      uniforms: { map: { value: map }, scale: { value: innerHeight / 2 } },
      vertexShader: `attribute float size; attribute vec4 color; varying vec4 vC; void main(){ vC=color; vec4 mv=modelViewMatrix*vec4(position,1.0); gl_PointSize=size*${(innerHeight / 2).toFixed(1)}/-mv.z; gl_Position=projectionMatrix*mv; }`,
      fragmentShader: `uniform sampler2D map; varying vec4 vC; void main(){ vec4 t=texture2D(map,gl_PointCoord); gl_FragColor=vec4(vC.rgb*t.rgb, t.a*vC.a); if(gl_FragColor.a<0.01) discard; }`,
      transparent: true, depthWrite: false, blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending,
    });
    this.mesh = new THREE.Points(g, m); this.mesh.frustumCulled = false; scene.add(this.mesh);
    this.cursor = 0;
  }
  spawn(o) {
    const p = this.p[this.cursor]; this.cursor = (this.cursor + 1) % this.max;
    p.life = p.max = o.life || 1; p.x = o.x; p.y = o.y; p.z = o.z; p.vx = o.vx || 0; p.vy = o.vy || 0; p.vz = o.vz || 0;
    p.g = o.g ?? 0; p.drag = o.drag ?? 1; p.s0 = o.s0 ?? 0.3; p.s1 = o.s1 ?? p.s0; p.r = o.r ?? 1; p.gg = o.gg ?? 1; p.b = o.b ?? 1; p.a = o.a ?? 1;
  }
  update(dt) {
    for (let i = 0; i < this.max; i++) {
      const p = this.p[i];
      if (p.life <= 0) { this.size[i] = 0; this.col[i * 4 + 3] = 0; continue; }
      p.life -= dt; const u = 1 - p.life / p.max;
      p.vy -= p.g * dt; const d = Math.exp(-p.drag * dt); p.vx *= d; p.vy *= d; p.vz *= d;
      p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt;
      this.pos[i * 3] = p.x; this.pos[i * 3 + 1] = p.y; this.pos[i * 3 + 2] = p.z;
      this.size[i] = p.s0 + (p.s1 - p.s0) * u;
      this.col[i * 4] = p.r; this.col[i * 4 + 1] = p.gg; this.col[i * 4 + 2] = p.b; this.col[i * 4 + 3] = p.a * (1 - u) * Math.min(1, u * 8 + 0.2);
    }
    const g = this.mesh.geometry; g.attributes.position.needsUpdate = true; g.attributes.color.needsUpdate = true; g.attributes.size.needsUpdate = true;
  }
}

export class FX {
  constructor(G) {
    this.G = G; const scene = G.scene;
    this.add = new Particles(scene, 1400, sparkTex(), true);
    this.smoke = new Particles(scene, 600, smokeTex(), false);
    // poings fantômes
    this.fistMat = new THREE.MeshStandardMaterial({ color: 0xffd36a, emissive: 0xffa21a, emissiveIntensity: 1.6, transparent: true, opacity: 0.75, roughness: 0.3, metalness: 0.6 });
    const fg = new THREE.SphereGeometry(0.11, 10, 8); fg.scale(1, 0.85, 1.3);
    this.fists = new THREE.InstancedMesh(fg, this.fistMat, 48); this.fists.frustumCulled = false; this.fists.count = 0; scene.add(this.fists);
    this.fistT = 0;
    // ondes de choc
    this.rings = [];
    const rg = new THREE.RingGeometry(0.85, 1, 48);
    for (let i = 0; i < 8; i++) { const m = new THREE.Mesh(rg, new THREE.MeshBasicMaterial({ color: 0xffe08a, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending })); m.visible = false; scene.add(m); this.rings.push({ m, t: 0, d: 0.4, s: 6 }); }
    this.ri = 0;
    // overlay HTML
    this.layer = document.getElementById('fx-layer');
    this.pops = [];
    this.v = new THREE.Vector3();
  }
  spark(p, n = 12, col = [1, 0.85, 0.4], speed = 6) {
    for (let i = 0; i < n; i++) this.add.spawn({ x: p.x, y: p.y, z: p.z, vx: frand(-1, 1) * speed, vy: frand(-0.3, 1) * speed, vz: frand(-1, 1) * speed, g: 9, drag: 2, life: frand(0.2, 0.45), s0: frand(0.12, 0.3), s1: 0.02, r: col[0], gg: col[1], b: col[2] });
    this.add.spawn({ x: p.x, y: p.y, z: p.z, life: 0.12, s0: 1.4, s1: 2.2, r: col[0], gg: col[1], b: col[2], a: 0.9 });
  }
  dust(p, n = 6, col = [0.75, 0.7, 0.62]) {
    for (let i = 0; i < n; i++) this.smoke.spawn({ x: p.x + frand(-0.3, 0.3), y: p.y + 0.1, z: p.z + frand(-0.3, 0.3), vx: frand(-1.5, 1.5), vy: frand(0.3, 1.5), vz: frand(-1.5, 1.5), drag: 2.5, life: frand(0.6, 1.2), s0: 0.5, s1: 1.8, r: col[0], gg: col[1], b: col[2], a: 0.45 });
  }
  smokePuff(p, dark = 0.3, size = 1.5) {
    this.smoke.spawn({ x: p.x + frand(-0.3, 0.3), y: p.y, z: p.z + frand(-0.3, 0.3), vx: frand(-0.4, 0.4), vy: frand(1, 2.5), vz: frand(-0.4, 0.4), drag: 0.6, life: frand(1.5, 2.5), s0: size * 0.5, s1: size * 2.5, r: dark, gg: dark, b: dark, a: 0.5 });
  }
  fire(p) {
    this.add.spawn({ x: p.x + frand(-0.5, 0.5), y: p.y, z: p.z + frand(-0.5, 0.5), vy: frand(1.5, 3.5), drag: 0.5, life: frand(0.3, 0.7), s0: 0.9, s1: 0.1, r: 1, gg: frand(0.35, 0.6), b: 0.1 });
  }
  explosion(p) {
    for (let i = 0; i < 60; i++) this.add.spawn({ x: p.x, y: p.y, z: p.z, vx: frand(-1, 1) * 12, vy: frand(0, 1) * 12, vz: frand(-1, 1) * 12, g: 6, drag: 2.2, life: frand(0.4, 1), s0: frand(0.8, 2.2), s1: 0.1, r: 1, gg: frand(0.4, 0.8), b: 0.15 });
    for (let i = 0; i < 25; i++) this.smoke.spawn({ x: p.x, y: p.y, z: p.z, vx: frand(-1, 1) * 5, vy: frand(1, 6), vz: frand(-1, 1) * 5, drag: 1.2, life: frand(2, 4), s0: 2, s1: 7, r: 0.15, gg: 0.14, b: 0.13, a: 0.6 });
    this.ring(p, 14, 0.5, [1, 0.6, 0.2]);
  }
  aura(p, col = [1, 0.8, 0.3], n = 2, r = 0.6) {
    for (let i = 0; i < n; i++) this.add.spawn({ x: p.x + frand(-r, r), y: p.y + frand(0, 1.8), z: p.z + frand(-r, r), vy: frand(0.5, 1.6), drag: 1, life: frand(0.5, 1), s0: frand(0.08, 0.2), s1: 0, r: col[0], gg: col[1], b: col[2], a: 0.9 });
  }
  ring(p, size = 6, dur = 0.35, col = [1, 0.88, 0.55], vertical = false, yaw = 0) {
    const R = this.rings[this.ri]; this.ri = (this.ri + 1) % this.rings.length;
    R.m.position.set(p.x, p.y, p.z); R.t = 0; R.d = dur; R.s = size; R.m.visible = true; R.m.material.color.setRGB(...col);
    if (vertical) R.m.rotation.set(0, yaw, 0); else R.m.rotation.set(-Math.PI / 2, 0, 0);
  }
  // poings du barrage autour d'un point devant le Stand
  barrage(origin, fwd, active) {
    if (!active) { this.fists.count = 0; return; }
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3();
    const yaw = Math.atan2(fwd.x, fwd.z); q.setFromEuler(new THREE.Euler(0, yaw, 0));
    const right = new THREE.Vector3(fwd.z, 0, -fwd.x);
    const n = 28;
    for (let i = 0; i < n; i++) {
      const d = frand(0.3, 1.5);
      p.copy(origin).addScaledVector(fwd, d).addScaledVector(right, frand(-0.65, 0.65)); p.y += frand(-0.45, 0.45);
      s.setScalar(frand(0.8, 1.4)); s.z *= 1 + d;
      m.compose(p, q, s); this.fists.setMatrixAt(i, m);
    }
    this.fists.count = n; this.fists.instanceMatrix.needsUpdate = true;
    this.fistMat.opacity = frand(0.45, 0.85);
  }
  // onomatopée manga projetée dans la scène
  pop(text, pos, cls = 'pop', life = 0.9, scale = 1) {
    const el = document.createElement('div'); el.className = 'fx-pop ' + cls; el.textContent = text;
    el.style.setProperty('--rot', frand(-14, 14) + 'deg'); el.style.setProperty('--sc', scale);
    this.layer.appendChild(el);
    this.pops.push({ el, pos: pos.clone ? pos.clone() : new THREE.Vector3(pos.x, pos.y, pos.z), t: 0, life, ox: frand(-30, 30), oy: frand(-20, 10) });
  }
  menace(pos, n = 3) { const chars = ['ゴ', 'ゴ', 'ド', 'ゴ']; for (let i = 0; i < n; i++) setTimeout(() => this.pop(chars[i % chars.length], pos, 'menace', 1.6, 1 + i * 0.2), i * 140); }
  update(dt) {
    this.add.update(dt); this.smoke.update(dt);
    for (const R of this.rings) {
      if (!R.m.visible) continue; R.t += dt; const u = R.t / R.d;
      if (u >= 1) { R.m.visible = false; continue; }
      R.m.scale.setScalar(0.2 + u * R.s); R.m.material.opacity = (1 - u) * 0.8;
    }
    const cam = this.G.camera; const w = innerWidth, h = innerHeight;
    for (let i = this.pops.length - 1; i >= 0; i--) {
      const P = this.pops[i]; P.t += dt;
      if (P.t > P.life) { P.el.remove(); this.pops.splice(i, 1); continue; }
      this.v.copy(P.pos).project(cam);
      if (this.v.z > 1) { P.el.style.display = 'none'; continue; }
      P.el.style.display = '';
      const x = (this.v.x * 0.5 + 0.5) * w + P.ox, y = (-this.v.y * 0.5 + 0.5) * h + P.oy - P.t * 40;
      P.el.style.transform = `translate(${x}px, ${y}px) translate(-50%,-50%)`;
      P.el.style.opacity = clamp((P.life - P.t) * 4, 0, 1);
    }
  }
  clearPops() { for (const P of this.pops) P.el.remove(); this.pops.length = 0; }
}
