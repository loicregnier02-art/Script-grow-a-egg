// Monde physique statique : boîtes (bâtiments, conteneurs, murs) et cylindres (arbres, lampadaires)
// indexés dans une grille spatiale. Fournit : collision cercle, hauteur du sol (toits inclus), raycast.
import { terrainHeight } from './layout.js';

const CELL = 32;
export class CollisionWorld {
  constructor() { this.grid = new Map(); this.boxes = []; this.circles = []; this.qid = 0; }
  key(i, j) { return i * 73856093 ^ j * 19349663; }
  _insert(obj, minX, maxX, minZ, maxZ) {
    const i0 = Math.floor(minX / CELL), i1 = Math.floor(maxX / CELL), j0 = Math.floor(minZ / CELL), j1 = Math.floor(maxZ / CELL);
    for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) {
      const k = this.key(i, j); let c = this.grid.get(k); if (!c) this.grid.set(k, c = []); c.push(obj);
    }
  }
  // boîte alignée (minY..maxY) ; tag optionnel
  addBox(minX, maxX, minZ, maxZ, maxY, minY = -50, tag = null) {
    const b = { t: 0, minX, maxX, minZ, maxZ, minY, maxY, tag, q: 0 };
    this.boxes.push(b); this._insert(b, minX, maxX, minZ, maxZ); return b;
  }
  addCircle(x, z, r, maxY = 6, minY = -50) {
    const c = { t: 1, x, z, r, minY, maxY, q: 0 };
    this.circles.push(c); this._insert(c, x - r, x + r, z - r, z + r); return c;
  }
  remove(obj) {
    obj.dead = true;
  }
  query(minX, maxX, minZ, maxZ, out = []) {
    const q = ++this.qid;
    const i0 = Math.floor(minX / CELL), i1 = Math.floor(maxX / CELL), j0 = Math.floor(minZ / CELL), j1 = Math.floor(maxZ / CELL);
    for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) {
      const c = this.grid.get(this.key(i, j)); if (!c) continue;
      for (const o of c) { if (o.q !== q && !o.dead) { o.q = q; out.push(o); } }
    }
    return out;
  }
  // hauteur du sol sous (x,z) pour un objet dont les pieds sont à y (permet de marcher sur les toits)
  groundAt(x, z, y = 1e9, stepUp = 0.6) {
    let g = terrainHeight(x, z);
    const list = this.query(x, x, z, z, this._tmp || (this._tmp = []));
    for (const o of list) {
      if (o.maxY > g && o.maxY <= y + stepUp) {
        if (o.t === 0) { if (x >= o.minX && x <= o.maxX && z >= o.minZ && z <= o.maxZ) g = o.maxY; }
        else if ((x - o.x) ** 2 + (z - o.z) ** 2 < o.r * o.r && o.walkable) g = o.maxY;
      }
    }
    list.length = 0;
    return g;
  }
  // repousse un cercle hors des obstacles ; renvoie la normale de contact (ou null)
  resolveCircle(p, r, yFeet, height = 1.8) {
    const list = this.query(p.x - r, p.x + r, p.z - r, p.z + r, this._tmp2 || (this._tmp2 = []));
    let hit = null;
    for (const o of list) {
      if (yFeet >= o.maxY - 0.45 || yFeet + height < o.minY) continue;
      if (o.t === 0) {
        const cx = Math.max(o.minX, Math.min(p.x, o.maxX)), cz = Math.max(o.minZ, Math.min(p.z, o.maxZ));
        let dx = p.x - cx, dz = p.z - cz; const d2 = dx * dx + dz * dz;
        if (d2 < r * r) {
          if (d2 > 1e-8) { const d = Math.sqrt(d2); dx /= d; dz /= d; p.x = cx + dx * r; p.z = cz + dz * r; hit = { nx: dx, nz: dz, obj: o }; }
          else {
            // centre à l'intérieur : sortie par le côté le plus proche
            const l = p.x - o.minX, rr = o.maxX - p.x, t = p.z - o.minZ, b = o.maxZ - p.z; const m = Math.min(l, rr, t, b);
            if (m === l) { p.x = o.minX - r; hit = { nx: -1, nz: 0, obj: o }; } else if (m === rr) { p.x = o.maxX + r; hit = { nx: 1, nz: 0, obj: o }; }
            else if (m === t) { p.z = o.minZ - r; hit = { nx: 0, nz: -1, obj: o }; } else { p.z = o.maxZ + r; hit = { nx: 0, nz: 1, obj: o }; }
          }
        }
      } else {
        let dx = p.x - o.x, dz = p.z - o.z; const d2 = dx * dx + dz * dz; const R = r + o.r;
        if (d2 < R * R && d2 > 1e-8) { const d = Math.sqrt(d2); dx /= d; dz /= d; p.x = o.x + dx * R; p.z = o.z + dz * R; hit = { nx: dx, nz: dz, obj: o }; }
      }
    }
    list.length = 0;
    return hit;
  }
  // raycast segment (ax,ay,az)->(bx,by,bz) ; renvoie la fraction t du premier impact (1 = aucun)
  raycast(ax, ay, az, bx, by, bz) {
    const list = this.query(Math.min(ax, bx), Math.max(ax, bx), Math.min(az, bz), Math.max(az, bz), this._tmp3 || (this._tmp3 = []));
    let tmin = 1;
    const dx = bx - ax, dy = by - ay, dz = bz - az;
    for (const o of list) {
      if (o.t !== 0) continue;
      let t0 = 0, t1 = tmin;
      const slab = (a, d, mn, mx) => {
        if (Math.abs(d) < 1e-9) return a >= mn && a <= mx;
        let u0 = (mn - a) / d, u1 = (mx - a) / d; if (u0 > u1) { const s = u0; u0 = u1; u1 = s; }
        t0 = Math.max(t0, u0); t1 = Math.min(t1, u1); return t0 <= t1;
      };
      if (slab(ax, dx, o.minX, o.maxX) && slab(ay, dy, o.minY, o.maxY) && slab(az, dz, o.minZ, o.maxZ)) { if (t0 < tmin) tmin = t0; }
    }
    list.length = 0;
    // relief
    const steps = 8;
    for (let i = 1; i <= steps; i++) { const t = (i / steps) * tmin; const h = terrainHeight(ax + dx * t, az + dz * t); if (ay + dy * t < h + 0.2) { tmin = Math.max(0, t - 1 / steps * tmin); break; } }
    return tmin;
  }
  lineOfSight(a, b) { return this.raycast(a.x, a.y, a.z, b.x, b.y, b.z) >= 0.999; }
}
