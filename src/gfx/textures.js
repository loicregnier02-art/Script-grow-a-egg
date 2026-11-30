// Générateurs de textures procédurales (Canvas 2D) : façades, routes, sols, eau, enseignes...
// Tout est produit à l'exécution : aucun fichier image externe n'est nécessaire.
import * as THREE from 'three';
import { mulberry32, fbm } from '../core/util.js';

const cache = new Map();
let maxAniso = 8;
export function setAnisotropy(a) { maxAniso = a; }

function canvas(w, h) { const c = document.createElement('canvas'); c.width = w; c.height = h; return [c, c.getContext('2d')]; }
function tex(c, { srgb = true, repeat = true } = {}) {
  const t = new THREE.CanvasTexture(c);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = maxAniso;
  t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter;
  return t;
}
function cached(key, fn) { if (!cache.has(key)) cache.set(key, fn()); return cache.get(key); }

function noiseFill(ctx, w, h, base, amp, seed = 1, scale = 0.05, alpha = 1) {
  const img = ctx.getImageData(0, 0, w, h); const d = img.data; const r = mulberry32(seed);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const n = (fbm(x * scale, y * scale, 3) - 0.5) * amp + (r() - 0.5) * amp * 0.5;
    const i = (y * w + x) * 4;
    d[i] = base[0] + n; d[i + 1] = base[1] + n; d[i + 2] = base[2] + n; d[i + 3] = 255 * alpha;
  }
  ctx.putImageData(img, 0, 0);
}

// ---------- FAÇADES ----------
// Chaque style décrit une "tuile" de 4 étages x 4 colonnes de fenêtres.
export const FACADE_STYLES = {
  glass: { floorH: 3.6, colW: 3.0, wall: '#2b3b4c', frame: '#9aa8b6', win: ['#5d7f9e', '#3e5f80', '#7896b0'], spandrel: 0.18, metal: 0.85, rough: 0.12 },
  office: { floorH: 3.5, colW: 3.2, wall: '#b9b3a7', frame: '#6e6a63', win: ['#4b5d6e', '#56697a', '#3c4c5c'], spandrel: 0.42, metal: 0.1, rough: 0.7 },
  classic: { floorH: 3.4, colW: 3.0, wall: '#d9c8a6', frame: '#f1e8d6', win: ['#3a4651', '#2f3a44'], spandrel: 0.5, metal: 0.0, rough: 0.85, balcony: true, shutters: '#4f6e5a' },
  pastel: { floorH: 3.2, colW: 3.0, wall: '#e8a87c', frame: '#f6efe2', win: ['#38434c', '#2b343c'], spandrel: 0.5, metal: 0.0, rough: 0.9, shutters: '#2e6d7a', pastel: true },
  brick: { floorH: 3.3, colW: 3.0, wall: '#8b4a37', frame: '#d8d0c2', win: ['#2f3a44', '#38444f'], spandrel: 0.5, metal: 0.0, rough: 0.9, brick: true },
  shop: { floorH: 3.8, colW: 3.0, wall: '#efe6d3', frame: '#3b3b3b', win: ['#46525c', '#3b4650'], spandrel: 0.45, metal: 0.0, rough: 0.85, shutters: '#a8423a', pastel: true },
  industrial: { floorH: 4.0, colW: 4.0, wall: '#7d8187', frame: '#55595e', win: ['#3a444d'], spandrel: 0.75, metal: 0.4, rough: 0.6, corrugated: true },
};
const PASTELS = ['#e8a87c', '#f2d491', '#d9867a', '#c9d6a3', '#f0c6a8', '#e9d8b4', '#b8cfd8', '#e3b5a4', '#f1e1a6'];

export function facade(styleName, variant = 0) {
  return cached('fac_' + styleName + variant, () => {
    const st = FACADE_STYLES[styleName];
    const W = 512, H = 512, cols = 4, floors = 4;
    const [c, x] = canvas(W, H);
    const [ce, xe] = canvas(W, H);
    const [cr, xr] = canvas(W, H);
    const r = mulberry32(styleName.length * 997 + variant * 131);
    let wall = st.wall;
    if (st.pastel) wall = PASTELS[(variant * 3 + styleName.length) % PASTELS.length];
    x.fillStyle = wall; x.fillRect(0, 0, W, H);
    // grain du mur
    const img = x.getImageData(0, 0, W, H); const d = img.data;
    for (let i = 0; i < d.length; i += 4) {
      const px = (i / 4) % W, py = Math.floor(i / 4 / W);
      const n = (fbm(px * 0.03 + variant, py * 0.03, 3) - 0.5) * 34 + (r() - 0.5) * 14;
      d[i] += n; d[i + 1] += n; d[i + 2] += n;
    }
    x.putImageData(img, 0, 0);
    xe.fillStyle = '#000'; xe.fillRect(0, 0, W, H);
    xr.fillStyle = `rgb(${Math.round(st.rough * 255)},${Math.round(st.rough * 255)},${Math.round(st.rough * 255)})`; xr.fillRect(0, 0, W, H);
    if (st.brick) {
      x.strokeStyle = 'rgba(220,210,190,0.35)'; x.lineWidth = 1;
      for (let yy = 0; yy < H; yy += 8) {
        x.beginPath(); x.moveTo(0, yy); x.lineTo(W, yy); x.stroke();
        for (let xx = (yy / 8) % 2 ? 0 : 10; xx < W; xx += 20) { x.beginPath(); x.moveTo(xx, yy); x.lineTo(xx, yy + 8); x.stroke(); }
      }
    }
    if (st.corrugated) {
      for (let xx = 0; xx < W; xx += 6) { x.fillStyle = xx % 12 ? 'rgba(255,255,255,0.08)' : 'rgba(0,0,0,0.12)'; x.fillRect(xx, 0, 3, H); }
    }
    const cw = W / cols, fh = H / floors;
    for (let f = 0; f < floors; f++) {
      // bandeau d'étage
      x.fillStyle = 'rgba(0,0,0,0.12)'; x.fillRect(0, f * fh + fh - 4, W, 4);
      x.fillStyle = 'rgba(255,255,255,0.10)'; x.fillRect(0, f * fh + fh - 6, W, 2);
      for (let k = 0; k < cols; k++) {
        const isGlass = styleName === 'glass';
        const mw = isGlass ? 4 : cw * 0.22, mh = isGlass ? 4 : fh * st.spandrel * 0.5;
        const wx = k * cw + mw, wy = f * fh + mh, ww = cw - mw * 2, wh = fh - mh * 2 - (isGlass ? fh * st.spandrel : 0);
        if (st.corrugated && (f % 2 === 0 || r() < 0.5)) continue;
        // cadre
        x.fillStyle = st.frame; x.fillRect(wx - 3, wy - 3, ww + 6, wh + 6);
        // vitre avec reflet de ciel en dégradé
        const g = x.createLinearGradient(wx, wy, wx + ww, wy + wh);
        const wc = st.win[Math.floor(r() * st.win.length)];
        g.addColorStop(0, '#9fb6c8'); g.addColorStop(0.35, wc); g.addColorStop(1, '#1d262e');
        x.fillStyle = g; x.fillRect(wx, wy, ww, wh);
        // rideaux intérieurs aléatoires
        if (!isGlass && r() < 0.5) { x.fillStyle = `rgba(${200 + r() * 55},${180 + r() * 60},${150 + r() * 70},0.35)`; x.fillRect(wx, wy, ww * (0.2 + r() * 0.3), wh); }
        // croisillons
        x.fillStyle = st.frame;
        if (!isGlass) { x.fillRect(wx + ww / 2 - 1.5, wy, 3, wh); x.fillRect(wx, wy + wh * 0.38, ww, 3); }
        else { x.fillRect(wx, wy + wh - 2, ww, 2); }
        // volets
        if (st.shutters) {
          x.fillStyle = st.shutters; x.fillRect(wx - 3 - ww * 0.28, wy - 3, ww * 0.26, wh + 6); x.fillRect(wx + ww + 5, wy - 3, ww * 0.26, wh + 6);
          x.fillStyle = 'rgba(0,0,0,0.25)';
          for (let s = wy; s < wy + wh; s += 5) { x.fillRect(wx - 3 - ww * 0.28, s, ww * 0.26, 1); x.fillRect(wx + ww + 5, s, ww * 0.26, 1); }
        }
        // balcon
        if (st.balcony && f % 2 === 1) {
          x.fillStyle = '#2b2b2b'; x.fillRect(wx - 8, wy + wh - 2, ww + 16, 3);
          for (let s = wx - 8; s < wx + ww + 8; s += 5) x.fillRect(s, wy + wh - 14, 1.5, 14);
          x.fillRect(wx - 8, wy + wh - 15, ww + 16, 2);
        }
        // appui de fenêtre
        if (!isGlass) { x.fillStyle = 'rgba(255,255,255,0.35)'; x.fillRect(wx - 5, wy + wh + 2, ww + 10, 3); }
        // lumières nocturnes (émissif)
        if (r() < (isGlass ? 0.55 : 0.42)) {
          const warm = r();
          const col = warm < 0.6 ? `rgb(255,${200 + Math.floor(r() * 40)},${120 + Math.floor(r() * 50)})` : warm < 0.85 ? 'rgb(210,230,255)' : 'rgb(255,170,90)';
          xe.fillStyle = col; xe.globalAlpha = 0.5 + r() * 0.5; xe.fillRect(wx, wy, ww, wh); xe.globalAlpha = 1;
          if (!isGlass) { xe.fillStyle = '#000'; xe.fillRect(wx + ww / 2 - 1.5, wy, 3, wh); }
        }
        // rugosité : vitres lisses
        xr.fillStyle = 'rgb(18,18,18)'; xr.fillRect(wx, wy, ww, wh);
      }
    }
    // salissures verticales
    for (let i = 0; i < 40; i++) { x.fillStyle = `rgba(30,25,20,${0.02 + r() * 0.05})`; x.fillRect(r() * W, r() * H, 2 + r() * 6, 30 + r() * 120); }
    return { map: tex(c), emissive: tex(ce), rough: tex(cr, { srgb: false }), floorH: st.floorH, colW: st.colW, cols, floors, metal: st.metal, roughV: st.rough };
  });
}

// ---------- ROUTES ----------
export function roadTex(kind = 'city') {
  return cached('road_' + kind, () => {
    const W = 256, H = 512; const [c, x] = canvas(W, H);
    noiseFill(x, W, H, [58, 60, 63], 26, 7, 0.08);
    // fissures et taches
    const r = mulberry32(5);
    for (let i = 0; i < 60; i++) { x.fillStyle = `rgba(0,0,0,${0.05 + r() * 0.1})`; x.beginPath(); x.ellipse(r() * W, r() * H, 4 + r() * 18, 3 + r() * 10, r() * 3, 0, 7); x.fill(); }
    x.strokeStyle = 'rgba(20,20,20,0.5)';
    for (let i = 0; i < 8; i++) { x.beginPath(); let px = r() * W, py = r() * H; x.moveTo(px, py); for (let k = 0; k < 6; k++) { px += (r() - 0.5) * 30; py += r() * 20; x.lineTo(px, py); } x.stroke(); }
    // marquages
    if (kind === 'city') {
      x.fillStyle = '#e8d36a'; for (let y = 0; y < H; y += 64) { x.fillRect(W / 2 - 3, y, 6, 36); }
      x.fillStyle = '#ddd'; x.fillRect(8, 0, 4, H); x.fillRect(W - 12, 0, 4, H);
    } else if (kind === 'highway') {
      x.fillStyle = '#eee'; x.fillRect(W / 2 - 5, 0, 4, H); x.fillRect(W / 2 + 1, 0, 4, H);
      for (let y = 0; y < H; y += 80) { x.fillRect(W * 0.25 - 2, y, 4, 40); x.fillRect(W * 0.75 - 2, y, 4, 40); }
      x.fillRect(6, 0, 5, H); x.fillRect(W - 11, 0, 5, H);
    } else if (kind === 'mountain') {
      x.fillStyle = '#e8d36a'; for (let y = 0; y < H; y += 48) x.fillRect(W / 2 - 3, y, 6, 24);
    }
    return tex(c);
  });
}
export function intersectionTex() {
  return cached('inter', () => {
    const W = 512, H = 512; const [c, x] = canvas(W, H);
    noiseFill(x, W, H, [56, 58, 61], 26, 9, 0.06);
    x.fillStyle = '#e6e6e6';
    // passages piétons sur les 4 côtés
    const band = 46, m = 6;
    for (let i = 0; i < 9; i++) {
      const p = 60 + i * 44;
      x.fillRect(p, m, 22, band); x.fillRect(p, H - band - m, 22, band);
      x.fillRect(m, p, band, 22); x.fillRect(W - band - m, p, band, 22);
    }
    return tex(c, { repeat: false });
  });
}
export function sidewalkTex() {
  return cached('sidewalk', () => {
    const W = 256, H = 256; const [c, x] = canvas(W, H);
    noiseFill(x, W, H, [168, 163, 154], 22, 3, 0.1);
    x.strokeStyle = 'rgba(70,65,60,0.55)'; x.lineWidth = 2;
    for (let i = 0; i <= 4; i++) { x.beginPath(); x.moveTo(i * 64, 0); x.lineTo(i * 64, H); x.stroke(); x.beginPath(); x.moveTo(0, i * 64); x.lineTo(W, i * 64); x.stroke(); }
    return tex(c);
  });
}
export function plazaTex() {
  return cached('plaza', () => {
    const W = 512, H = 512; const [c, x] = canvas(W, H);
    noiseFill(x, W, H, [190, 178, 158], 18, 4, 0.05);
    const r = mulberry32(11);
    for (let yy = 0; yy < H; yy += 32) for (let xx = 0; xx < W; xx += 32) {
      x.fillStyle = `rgba(${120 + r() * 60},${100 + r() * 50},${80 + r() * 40},0.25)`; x.fillRect(xx + 1, yy + 1, 30, 30);
    }
    x.strokeStyle = 'rgba(80,70,60,0.4)';
    for (let i = 0; i <= 16; i++) { x.beginPath(); x.moveTo(i * 32, 0); x.lineTo(i * 32, H); x.stroke(); x.beginPath(); x.moveTo(0, i * 32); x.lineTo(W, i * 32); x.stroke(); }
    return tex(c);
  });
}
export function groundDetail() {
  return cached('gdetail', () => {
    const W = 512, H = 512; const [c, x] = canvas(W, H);
    noiseFill(x, W, H, [200, 200, 200], 60, 12, 0.04);
    const r = mulberry32(3);
    for (let i = 0; i < 4000; i++) { x.fillStyle = `rgba(${r() < 0.5 ? 0 : 255},${r() < 0.5 ? 0 : 255},0,${r() * 0.08})`; x.fillRect(r() * W, r() * H, 1 + r() * 3, 1 + r() * 3); }
    return tex(c);
  });
}
export function roofTex() {
  return cached('roof', () => {
    const W = 256, H = 256; const [c, x] = canvas(W, H);
    noiseFill(x, W, H, [95, 92, 88], 40, 21, 0.2);
    x.strokeStyle = 'rgba(0,0,0,0.25)'; for (let i = 0; i < W; i += 64) { x.beginPath(); x.moveTo(i, 0); x.lineTo(i, H); x.stroke(); }
    return tex(c);
  });
}
export function tileRoofTex() {
  return cached('tileroof', () => {
    const W = 256, H = 256; const [c, x] = canvas(W, H);
    x.fillStyle = '#a4472f'; x.fillRect(0, 0, W, H);
    const r = mulberry32(8);
    for (let yy = 0; yy < H; yy += 16) for (let xx = (yy / 16) % 2 ? -8 : 0; xx < W; xx += 16) {
      const s = 140 + r() * 60; x.fillStyle = `rgb(${s},${s * 0.42},${s * 0.28})`;
      x.beginPath(); x.ellipse(xx + 8, yy + 10, 8, 9, 0, 0, Math.PI); x.fill();
      x.fillStyle = 'rgba(0,0,0,0.25)'; x.fillRect(xx, yy + 14, 16, 2);
    }
    return tex(c);
  });
}
export function woodTex() {
  return cached('wood', () => {
    const W = 512, H = 512; const [c, x] = canvas(W, H);
    const r = mulberry32(31);
    for (let yy = 0; yy < H; yy += 32) {
      const s = 110 + r() * 50; x.fillStyle = `rgb(${s},${s * 0.66},${s * 0.4})`; x.fillRect(0, yy, W, 32);
      for (let k = 0; k < 30; k++) { x.strokeStyle = `rgba(50,30,15,${0.1 + r() * 0.2})`; x.beginPath(); const py = yy + r() * 32; x.moveTo(0, py); x.bezierCurveTo(W * 0.3, py + (r() - 0.5) * 6, W * 0.6, py + (r() - 0.5) * 6, W, py); x.stroke(); }
      x.fillStyle = 'rgba(0,0,0,0.4)'; x.fillRect(0, yy, W, 1.5);
      x.fillRect(r() * W, yy, 1.5, 32);
    }
    return tex(c);
  });
}
export function tileFloorTex(c1 = '#e8e1d3', c2 = '#2b2b2b') {
  return cached('tilef' + c1 + c2, () => {
    const W = 256, H = 256; const [c, x] = canvas(W, H);
    for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) { x.fillStyle = (i + j) % 2 ? c1 : c2; x.fillRect(i * 32, j * 32, 32, 32); }
    const img = x.getImageData(0, 0, W, H); const d = img.data; const r = mulberry32(2);
    for (let i = 0; i < d.length; i += 4) { const n = (r() - 0.5) * 12; d[i] += n; d[i + 1] += n; d[i + 2] += n; }
    x.putImageData(img, 0, 0);
    return tex(c);
  });
}
export function plasterTex(col = '#d8cbb5') {
  return cached('plaster' + col, () => {
    const W = 256, H = 256; const [c, x] = canvas(W, H);
    x.fillStyle = col; x.fillRect(0, 0, W, H);
    const img = x.getImageData(0, 0, W, H); const d = img.data;
    for (let i = 0; i < d.length; i += 4) { const px = (i / 4) % W, py = Math.floor(i / 4 / W); const n = (fbm(px * 0.05, py * 0.05, 4) - 0.5) * 30; d[i] += n; d[i + 1] += n; d[i + 2] += n; }
    x.putImageData(img, 0, 0);
    return tex(c);
  });
}
export function containerTex(color) {
  return cached('cont' + color, () => {
    const W = 256, H = 128; const [c, x] = canvas(W, H);
    x.fillStyle = color; x.fillRect(0, 0, W, H);
    for (let xx = 0; xx < W; xx += 8) { x.fillStyle = 'rgba(0,0,0,0.18)'; x.fillRect(xx, 0, 3, H); x.fillStyle = 'rgba(255,255,255,0.1)'; x.fillRect(xx + 4, 0, 2, H); }
    const r = mulberry32(color.length);
    for (let i = 0; i < 30; i++) { x.fillStyle = `rgba(90,50,20,${r() * 0.25})`; x.fillRect(r() * W, r() * H, 3 + r() * 20, 2 + r() * 10); }
    x.strokeStyle = 'rgba(0,0,0,0.5)'; x.lineWidth = 3; x.strokeRect(2, 2, W - 4, H - 4);
    return tex(c);
  });
}

// ---------- EAU (carte de normales) ----------
export function waterNormal() {
  return cached('waternrm', () => {
    const W = 256, H = 256; const [c, x] = canvas(W, H);
    const img = x.createImageData(W, H); const d = img.data;
    const hgt = (px, py) => {
      const u = (px / W) * Math.PI * 2, v = (py / H) * Math.PI * 2;
      return Math.sin(u * 3 + v * 2) * 0.5 + Math.sin(u * 7 - v * 5) * 0.25 + Math.sin(u * 13 + v * 11) * 0.12 + Math.cos(v * 9 - u * 4) * 0.2;
    };
    for (let py = 0; py < H; py++) for (let px = 0; px < W; px++) {
      const dx = hgt(px + 1, py) - hgt(px - 1, py), dy = hgt(px, py + 1) - hgt(px, py - 1);
      let nx = -dx * 2.5, ny = -dy * 2.5, nz = 1; const l = Math.hypot(nx, ny, nz); nx /= l; ny /= l; nz /= l;
      const i = (py * W + px) * 4; d[i] = (nx * 0.5 + 0.5) * 255; d[i + 1] = (ny * 0.5 + 0.5) * 255; d[i + 2] = (nz * 0.5 + 0.5) * 255; d[i + 3] = 255;
    }
    x.putImageData(img, 0, 0);
    return tex(c, { srgb: false });
  });
}

// ---------- ENSEIGNES / TEXTE ----------
export function signTex(text, bg = '#1d1d1d', fg = '#ffcf4a', font = 'bold 64px Impact, Anton, sans-serif', w = 512, h = 128) {
  return cached('sign' + text + bg + fg + w + h, () => {
    const [c, x] = canvas(w, h);
    x.fillStyle = bg; x.fillRect(0, 0, w, h);
    x.strokeStyle = fg; x.lineWidth = 6; x.strokeRect(6, 6, w - 12, h - 12);
    x.fillStyle = fg; x.font = font; x.textAlign = 'center'; x.textBaseline = 'middle';
    x.shadowColor = fg; x.shadowBlur = 12;
    x.fillText(text, w / 2, h / 2 + 4, w - 30);
    return tex(c, { repeat: false });
  });
}
export function menaceTex(ch = 'ゴ') {
  return cached('menace' + ch, () => {
    const [c, x] = canvas(128, 128);
    x.font = 'bold 104px "Noto Sans JP", "Hiragino Kaku Gothic Pro", "Yu Gothic", sans-serif';
    x.textAlign = 'center'; x.textBaseline = 'middle';
    x.lineWidth = 10; x.strokeStyle = '#1a0024'; x.strokeText(ch, 64, 68);
    const g = x.createLinearGradient(0, 0, 128, 128); g.addColorStop(0, '#ff5cf0'); g.addColorStop(1, '#7a1cff');
    x.fillStyle = g; x.fillText(ch, 64, 68);
    return tex(c, { repeat: false });
  });
}
export function sparkTex() {
  return cached('spark', () => {
    const [c, x] = canvas(64, 64);
    const g = x.createRadialGradient(32, 32, 0, 32, 32, 32);
    g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.25, 'rgba(255,240,200,0.8)'); g.addColorStop(1, 'rgba(255,200,80,0)');
    x.fillStyle = g; x.fillRect(0, 0, 64, 64);
    return tex(c, { repeat: false });
  });
}
export function smokeTex() {
  return cached('smoke', () => {
    const [c, x] = canvas(128, 128);
    const img = x.createImageData(128, 128); const d = img.data;
    for (let py = 0; py < 128; py++) for (let px = 0; px < 128; px++) {
      const dx = (px - 64) / 64, dy = (py - 64) / 64; const r = Math.sqrt(dx * dx + dy * dy);
      const n = fbm(px * 0.06, py * 0.06, 4);
      const a = Math.max(0, 1 - r) * (0.4 + n * 0.8);
      const i = (py * 128 + px) * 4; d[i] = d[i + 1] = d[i + 2] = 255; d[i + 3] = Math.min(255, a * 255);
    }
    x.putImageData(img, 0, 0);
    return tex(c, { repeat: false });
  });
}
export function cloudTex() {
  return cached('clouds', () => {
    const W = 512, H = 512; const [c, x] = canvas(W, H);
    const img = x.createImageData(W, H); const d = img.data;
    for (let py = 0; py < H; py++) for (let px = 0; px < W; px++) {
      // bruit périodique : on échantillonne sur un tore
      const u = px / W * Math.PI * 2, v = py / H * Math.PI * 2;
      const n = fbm(Math.cos(u) * 2 + 10, Math.sin(u) * 2 + Math.cos(v) * 2, 5) * 0.6 + fbm(Math.sin(v) * 3 + 4, Math.cos(u) * 3 + Math.sin(u) * 1.5, 4) * 0.4;
      const a = Math.max(0, (n - 0.45) * 3.2);
      const i = (py * W + px) * 4; const s = 255 - a * 40; d[i] = s; d[i + 1] = s; d[i + 2] = s + 4; d[i + 3] = Math.min(255, a * 255);
    }
    x.putImageData(img, 0, 0);
    return tex(c);
  });
}
export function headlightTex() {
  return cached('hl', () => {
    const [c, x] = canvas(128, 128);
    const g = x.createRadialGradient(64, 64, 0, 64, 64, 64);
    g.addColorStop(0, 'rgba(255,250,230,0.9)'); g.addColorStop(0.4, 'rgba(255,240,200,0.35)'); g.addColorStop(1, 'rgba(255,240,200,0)');
    x.fillStyle = g; x.fillRect(0, 0, 128, 128);
    return tex(c, { repeat: false });
  });
}
export function faceTex(skin, eyes = '#2a1a10', female = false, lips = '#b0625a') {
  return cached('face' + skin + eyes + female, () => {
    const [c, x] = canvas(128, 128);
    x.fillStyle = skin; x.fillRect(0, 0, 128, 128);
    // yeux (style manga : grands, contour épais)
    for (const ex of [44, 84]) {
      x.fillStyle = '#fff'; x.beginPath(); x.ellipse(ex, 62, 9, female ? 7 : 5.5, 0, 0, 7); x.fill();
      x.fillStyle = eyes; x.beginPath(); x.arc(ex, 62, 4.5, 0, 7); x.fill();
      x.fillStyle = '#000'; x.beginPath(); x.arc(ex, 62, 2, 0, 7); x.fill();
      x.strokeStyle = '#120a05'; x.lineWidth = female ? 3 : 2.5; x.beginPath(); x.ellipse(ex, 62, 9.5, female ? 7.5 : 6, 0, Math.PI * 1.05, Math.PI * 1.95); x.stroke();
      // sourcils marqués façon manga
      x.lineWidth = female ? 2.5 : 4.5; x.beginPath(); x.moveTo(ex - 11, 50 + (ex < 64 ? 2 : -1)); x.lineTo(ex + 10, 48 + (ex < 64 ? -2 : 2)); x.stroke();
    }
    // nez et bouche
    x.strokeStyle = 'rgba(60,30,20,0.6)'; x.lineWidth = 2; x.beginPath(); x.moveTo(64, 66); x.lineTo(61, 80); x.lineTo(66, 81); x.stroke();
    x.strokeStyle = lips; x.lineWidth = female ? 3.5 : 2.5; x.beginPath(); x.moveTo(54, 94); x.quadraticCurveTo(64, 98, 74, 94); x.stroke();
    // ombrage façon encre sur les joues
    x.strokeStyle = 'rgba(40,20,10,0.25)'; x.lineWidth = 1.5;
    for (let i = 0; i < 3; i++) { x.beginPath(); x.moveTo(30 + i * 4, 78); x.lineTo(34 + i * 4, 86); x.stroke(); x.beginPath(); x.moveTo(94 - i * 4, 78); x.lineTo(90 - i * 4, 86); x.stroke(); }
    const t = tex(c, { repeat: false });
    return t;
  });
}
