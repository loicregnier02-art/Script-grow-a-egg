// Constructeur de géométrie rapide : accumule des quads/boîtes/géométries dans des tableaux typés,
// pour produire un seul maillage fusionné par matériau (très peu d'appels de rendu).
import * as THREE from 'three';

export class GB {
  constructor(colors = false) { this.p = []; this.n = []; this.u = []; this.i = []; this.c = colors ? [] : null; this.v = 0; }
  _vert(x, y, z, nx, ny, nz, u, v, col) {
    this.p.push(x, y, z); this.n.push(nx, ny, nz); this.u.push(u, v);
    if (this.c) this.c.push(col ? col[0] : 1, col ? col[1] : 1, col ? col[2] : 1);
    return this.v++;
  }
  // a,b,c,d : coins CCW vus de face ; uv : [u0,v0,u1,v1]
  quad(a, b, c, d, uv = [0, 0, 1, 1], col = null) {
    const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2];
    const vx = d[0] - a[0], vy = d[1] - a[1], vz = d[2] - a[2];
    let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
    const l = Math.hypot(nx, ny, nz) || 1; nx /= l; ny /= l; nz /= l;
    const [u0, v0, u1, v1] = uv;
    const i0 = this._vert(...a, nx, ny, nz, u0, v0, col), i1 = this._vert(...b, nx, ny, nz, u1, v0, col);
    const i2 = this._vert(...c, nx, ny, nz, u1, v1, col), i3 = this._vert(...d, nx, ny, nz, u0, v1, col);
    this.i.push(i0, i1, i2, i0, i2, i3);
  }
  // murs d'une boîte avec UV à l'échelle du monde (uw,uh = mètres par répétition de texture)
  walls(x0, y0, z0, x1, y1, z1, uw = 1, uh = 1, uoff = 0, voff = 0, sides = 15, col = null) {
    const W = x1 - x0, D = z1 - z0, v0 = y0 / uh + voff, v1 = y1 / uh + voff;
    if (sides & 1) this.quad([x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], [uoff, v0, uoff + W / uw, v1], col);
    if (sides & 2) this.quad([x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0], [uoff + 0.5, v0, uoff + 0.5 + W / uw, v1], col);
    if (sides & 4) this.quad([x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], [uoff + 0.25, v0, uoff + 0.25 + D / uw, v1], col);
    if (sides & 8) this.quad([x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], [uoff + 0.75, v0, uoff + 0.75 + D / uw, v1], col);
  }
  top(x0, y, z0, x1, z1, us = 1, col = null) {
    this.quad([x0, y, z1], [x1, y, z1], [x1, y, z0], [x0, y, z0], [x0 / us, z1 / us, x1 / us, z0 / us], col);
  }
  box(x0, y0, z0, x1, y1, z1, us = 1, col = null) {
    this.walls(x0, y0, z0, x1, y1, z1, us, us, 0, 0, 15, col); this.top(x0, y1, z0, x1, z1, us, col);
  }
  // ajoute une géométrie THREE transformée par une matrice
  geo(g, m, col = null) {
    const pos = g.attributes.position, nor = g.attributes.normal, uv = g.attributes.uv;
    const v = new THREE.Vector3(), n = new THREE.Vector3(); const nm = new THREE.Matrix3().getNormalMatrix(m);
    const base = this.v; const gc = g.attributes.color;
    for (let k = 0; k < pos.count; k++) {
      v.fromBufferAttribute(pos, k).applyMatrix4(m); n.fromBufferAttribute(nor, k).applyMatrix3(nm).normalize();
      const cc = gc ? [gc.getX(k), gc.getY(k), gc.getZ(k)] : col;
      this._vert(v.x, v.y, v.z, n.x, n.y, n.z, uv ? uv.getX(k) : 0, uv ? uv.getY(k) : 0, cc);
    }
    if (g.index) { const ix = g.index.array; for (let k = 0; k < ix.length; k++) this.i.push(base + ix[k]); }
    else for (let k = 0; k < pos.count; k++) this.i.push(base + k);
  }
  get empty() { return this.v === 0; }
  build() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(this.n, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(this.u, 2));
    if (this.c) g.setAttribute('color', new THREE.Float32BufferAttribute(this.c, 3));
    g.setIndex(this.v > 65535 ? new THREE.Uint32BufferAttribute(this.i, 1) : new THREE.Uint16BufferAttribute(this.i, 1));
    g.computeBoundingSphere(); g.computeBoundingBox();
    return g;
  }
}

// Paniers par matériau + morceau spatial (pour le frustum culling)
export class Buckets {
  constructor(chunk = 200) { this.map = new Map(); this.chunk = chunk; }
  get(matKey, x = 0, z = 0, colors = false) {
    const k = matKey + '|' + Math.floor(x / this.chunk) + ',' + Math.floor(z / this.chunk);
    let b = this.map.get(k); if (!b) { b = { mat: matKey, gb: new GB(colors) }; this.map.set(k, b); }
    return b.gb;
  }
  flush(scene, mats, { cast = true, receive = true } = {}) {
    const meshes = [];
    for (const { mat, gb } of this.map.values()) {
      if (gb.empty) continue;
      const m = new THREE.Mesh(gb.build(), mats[mat]);
      m.castShadow = cast && !mats[mat].userData.noCast; m.receiveShadow = receive;
      m.matrixAutoUpdate = false; m.updateMatrix();
      scene.add(m); meshes.push(m);
    }
    this.map.clear();
    return meshes;
  }
}
