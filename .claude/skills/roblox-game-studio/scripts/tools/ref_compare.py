"""ref_compare.py — look HARD at a reference image, then compare it with your render (numpy + Pillow only).

Why: "make it look like this image" fails when the model is built from a vague impression. This tool turns the
reference into numbers you must write down BEFORE modeling (references/reference-analysis.md), and after the
build puts reference and previews side by side with the same measurements so the differences become a list.

  python3 ref_compare.py analyze REF.png [--crop x0,y0,x1,y1] [--colors 8] [-o OUT.png]
      -> zoomed crop + 3x3 grid (read details per cell), k-means PALETTE with hex + share, value (dark/mid/light)
         split, saturation, and, if the background is plain, the SILHOUETTE width profile (width / height at 10
         heights = proportions: hat brim, shoulders, waist, hem...).
  python3 ref_compare.py compare REF.png PREVIEW.png [PREVIEW2.png ...] [--crop ...] [--colors 8] -o SHEET.png
      -> side-by-side sheet at the same height + both palettes with the nearest-colour distance per swatch +
         both silhouette profiles overlaid + a printed DIFF list (palette colours missing in the render, values
         too dark / too light, silhouette wider / narrower at which height, aspect ratio).
  python3 ref_compare.py look VIDEO.mp4|FRAME.png ... [--fps 2] [-o LOOK.png]
      -> LOOK GATE for a cinematic / gameplay capture: flags every frame that is TINT_WASH (the whole image
         dyed one hue: purple fog, blue grade), FLAT (no tonal range: fog / haze / grey), TOO_DARK, BLOWN,
         DULL, and prints the medians next to the RELL Seas baseline (45 frames from RELL videos).
Previews from rbx_blender.preview() have a plain #2b2b2b background, so their silhouette is always measured.
"""
import sys, argparse, colorsys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = None
def font(sz=14):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(p, sz)
        except OSError:
            pass
    return ImageFont.load_default()

def load(path, crop=None):
    im = Image.open(path).convert('RGB')
    if crop:
        im = im.crop(tuple(int(v) for v in crop.split(',')))
    return im

# ------------------------------------------------------------------ colour
def _srgb_to_lab(rgb):
    c = rgb / 255.0; c = np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]])
    xyz = c @ M.T / np.array([.95047, 1.0, 1.08883])
    f = np.where(xyz > .008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)

def background(im):
    """Plain background colour (median of the border) and whether it is plain enough to segment."""
    a = np.asarray(im).astype(float); b = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    med = np.median(b, 0); plain = np.mean(np.linalg.norm(b - med, axis=1) < 18) > .85
    return med, plain

def mask(im):
    med, plain = background(im)
    if not plain:
        return None
    a = np.asarray(im).astype(float); m = np.linalg.norm(a - med, axis=2) > 22
    if m.mean() < .01:
        return None
    col = m.any(0); runs = []; x = 0; W = len(col)           # a preview sheet holds several views side by side:
    while x < W:                                              # keep the FIRST figure (front view) only
        if col[x]:
            x0 = x
            while x < W and (col[x] or col[x:x + max(3, W // 40)].any()):
                x += 1
            runs.append((x0, x))
        x += 1
    if len(runs) > 1:
        keep = np.zeros_like(m); x0, x1 = runs[0]
        keep[:, x0:x1] = m[:, x0:x1]; m = keep
    return m

def palette(im, k=8, m=None, seed=0):
    """k-means in Lab on the subject pixels (mask) -> [(hex, share, lab)] sorted by share."""
    a = np.asarray(im).reshape(-1, 3).astype(float)
    if m is not None:
        a = a[m.reshape(-1)]
    rng = np.random.default_rng(seed); a = a[rng.choice(len(a), min(len(a), 20000), replace=False)]
    L = _srgb_to_lab(a); C = L[rng.choice(len(L), k, replace=False)]
    for _ in range(25):
        d = ((L[:, None] - C[None]) ** 2).sum(-1); lab = d.argmin(1)
        C = np.array([L[lab == i].mean(0) if np.any(lab == i) else C[i] for i in range(k)])
    out = []
    for i in range(k):
        sel = lab == i
        if sel.sum() == 0:
            continue
        rgb = np.median(a[sel], 0).astype(int)
        out.append(('#%02x%02x%02x' % tuple(rgb), sel.mean(), C[i]))
    return sorted(out, key=lambda t: -t[1])

def tone(pal):
    """Value split (dark < 35 L, light > 70 L) and mean saturation, weighted by share."""
    dk = sum(s for h, s, l in pal if l[0] < 35); lt = sum(s for h, s, l in pal if l[0] > 70)
    sat = sum(s * colorsys.rgb_to_hsv(*[int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])[1] for h, s, l in pal)
    return dk, 1 - dk - lt, lt, sat

# ------------------------------------------------------------------ silhouette
def profile(m, n=10):
    """Width of the subject / its height at n heights (top -> bottom) + aspect (bbox w / h)."""
    ys, xs = np.nonzero(m)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max(); H = max(1, y1 - y0)
    w = []
    for i in range(n):
        y = int(y0 + (i + .5) / n * H); row = np.nonzero(m[y])[0]
        w.append((row.max() - row.min()) / H if len(row) else 0.0)
    return np.array(w), (x1 - x0) / H, (x0, y0, x1, y1)

# ------------------------------------------------------------------ drawing
def swatches(pal, w, ref_pal=None):
    h = 26 * len(pal) + 8; im = Image.new('RGB', (w, h), (24, 24, 26)); d = ImageDraw.Draw(im); F = font(13)
    for i, (hx, sh, lab) in enumerate(pal):
        y = 4 + 26 * i; d.rectangle([6, y, 6 + 60, y + 22], fill=hx)
        txt = f'{hx}  {sh * 100:4.1f}%'
        if ref_pal is not None:
            dE = min(np.linalg.norm(lab - r[2]) for r in ref_pal); txt += f'  dE {dE:4.0f}'
        d.text((74, y + 3), txt, fill=(230, 230, 230), font=F)
    return im

def grid(im, n=3):
    im = im.copy(); d = ImageDraw.Draw(im); W, H = im.size
    for i in range(1, n):
        d.line([(W * i // n, 0), (W * i // n, H)], fill=(255, 60, 160), width=1)
        d.line([(0, H * i // n), (W, H * i // n)], fill=(255, 60, 160), width=1)
    return im

def fit(im, h):
    return im.resize((max(1, int(im.width * h / im.height)), h), Image.LANCZOS)

def profile_plot(profs, w=300, h=260):
    im = Image.new('RGB', (w, h), (24, 24, 26)); d = ImageDraw.Draw(im); F = font(12)
    cols = [(255, 200, 60), (90, 200, 255), (140, 255, 140), (255, 120, 120)]
    mx = max(max(p) for p, _ in profs) or 1
    for k, (p, lbl) in enumerate(profs):
        pts = [(10 + p[i] / mx * (w - 20), 20 + i * (h - 40) / (len(p) - 1)) for i in range(len(p))]
        d.line(pts, fill=cols[k % 4], width=2); d.text((10, 2 + 0 * k), '', font=F)
        d.text((w - 120, h - 16 - 14 * k), lbl, fill=cols[k % 4], font=F)
    d.text((6, 4), 'width/height, top->bottom', fill=(180, 180, 180), font=F)
    return im

# ------------------------------------------------------------------ commands
def analyze(a):
    im = load(a.ref, a.crop); m = mask(im); pal = palette(im, a.colors, m)
    dk, md, lt, sat = tone(pal)
    print(f'REFERENCE {a.ref}  {im.width}x{im.height}  background {"plain -> silhouette measured" if m is not None else "busy -> crop / no silhouette"}')
    print('palette (subject):'); [print(f'  {h}  {s * 100:5.1f}%  L{l[0]:3.0f}') for h, s, l in pal]
    print(f'values: dark {dk:.0%}  mid {md:.0%}  light {lt:.0%}   saturation {sat:.2f}')
    if m is not None:
        p, asp, _ = profile(m)
        print(f'silhouette aspect w/h {asp:.2f}; width/height top->bottom: ' + ' '.join(f'{v:.2f}' for v in p))
    big = fit(grid(im), 700); sw = swatches(pal, 300)
    out = Image.new('RGB', (big.width + 310, max(big.height, sw.height + 270)), (24, 24, 26))
    out.paste(big, (0, 0)); out.paste(sw, (big.width + 5, 0))
    if m is not None:
        out.paste(profile_plot([(p, 'ref')]), (big.width + 5, sw.height + 5))
    out.save(a.out or 'ref_analysis.png'); print('->', a.out or 'ref_analysis.png')

def compare(a):
    ref = load(a.ref, a.crop); rm = mask(ref); rp = palette(ref, a.colors, rm)
    prevs = [load(p) for p in a.previews]; H = 600
    row = [fit(ref, H)] + [fit(p, H) for p in prevs]
    W = sum(r.width for r in row) + 5 * len(row)
    pp = palette(prevs[0], a.colors, mask(prevs[0]))
    sw_r, sw_p = swatches(rp, 300), swatches(pp, 300, rp)
    profs = []
    if rm is not None:
        profs.append((profile(rm)[0], 'reference'))
    pm = mask(prevs[0])
    if pm is not None:
        profs.append((profile(pm)[0], 'render'))
    sheet = Image.new('RGB', (max(W, 930), H + 30 + max(sw_r.height, sw_p.height, 260)), (24, 24, 26))
    x = 0
    for r in row:
        sheet.paste(r, (x, 0)); x += r.width + 5
    d = ImageDraw.Draw(sheet); F = font(14)
    d.text((6, H + 6), 'reference palette', fill=(230, 230, 230), font=F); d.text((316, H + 6), 'render palette (dE to nearest ref)', fill=(230, 230, 230), font=F)
    sheet.paste(sw_r, (0, H + 26)); sheet.paste(sw_p, (310, H + 26))
    if profs:
        sheet.paste(profile_plot(profs), (620, H + 26))
    sheet.save(a.out); print('->', a.out)
    # ---- diff list
    print('DIFF (fix these, then render again):')
    for hx, sh, lab in rp:
        dE = min(np.linalg.norm(lab - q[2]) for q in pp)
        if sh > .04 and dE > 18:
            print(f'  - colour {hx} ({sh:.0%} of the reference) is missing in the render (nearest dE {dE:.0f})')
    t_r, t_p = tone(rp), tone(pp)
    for nm, i in (('dark', 0), ('light', 2)):
        if abs(t_r[i] - t_p[i]) > .12:
            print(f'  - {nm} values: reference {t_r[i]:.0%} vs render {t_p[i]:.0%}')
    if abs(t_r[3] - t_p[3]) > .12:
        print(f'  - saturation: reference {t_r[3]:.2f} vs render {t_p[3]:.2f}')
    if rm is not None and pm is not None:
        pr, ar, _ = profile(rm); pq, aq, _ = profile(pm)
        if abs(ar - aq) > .08:
            print(f'  - silhouette aspect w/h: reference {ar:.2f} vs render {aq:.2f} ({"wider" if aq > ar else "narrower"} render)')
        for i, (u, v) in enumerate(zip(pr, pq)):
            if abs(u - v) > .07:
                print(f'  - at {int((i + .5) * 10)}% of the height: render {"wider" if v > u else "narrower"} ({v:.2f} vs {u:.2f})')
    else:
        print('  (reference background is busy: silhouette not measured; crop it or compare by eye with the grid)')

# ------------------------------------------------------------------ look gate (video / frames)
# Medians measured on 45 frames of RELL Seas videos (trailers, movies, showcases), round 7:
#   chromatic pixels 61 %, dominant hue family 55 % of them, L spread (p95-p5) 72, median L 27, local contrast 9.9
# eveil_v7 (refused "pas assez RELL"): chromatic 98 %, dominant hue 61 %, spread 46 -> purple fog everywhere.
RELL = dict(chroma=.61, top=.55, spread=72.0, L50=27.0, lc=9.9)

def look_stats(im):
    im = im.convert('RGB'); im = im.crop((0, im.height // 10, im.width, im.height * 9 // 10)).resize((320, 180))
    a = np.asarray(im).reshape(-1, 3).astype(float); L = _srgb_to_lab(a)
    C = np.hypot(L[:, 1], L[:, 2]); h = (np.degrees(np.arctan2(L[:, 2], L[:, 1])) + 360) % 360
    ch = C > 12; hist = np.histogram(h[ch], bins=12, range=(0, 360))[0]
    top = hist.max() / max(1, hist.sum()); hue = (hist.argmax() + .5) * 30
    p5, p50, p95 = np.percentile(L[:, 0], [5, 50, 95])
    g = np.asarray(im.convert('L')).astype(float)
    lc = np.mean(np.abs(np.diff(g, axis=1))) + np.mean(np.abs(np.diff(g, axis=0)))
    return dict(chroma=ch.mean(), top=top, hue=hue, spread=p95 - p5, L50=p50, hi=np.mean(L[:, 0] > 97),
                C=C.mean(), lc=lc)

HUES = ['magenta-red', 'red', 'orange', 'yellow-orange', 'yellow', 'green', 'green', 'teal', 'cyan-blue',
        'blue', 'blue-violet', 'purple']

def look_flags(s):
    f = []
    if s['chroma'] > .85 and s['top'] > .45:
        f.append(f"TINT_WASH({HUES[int(s['hue'] // 30) % 12]})")
    if s['spread'] < 45:
        f.append('FLAT')
    if s['L50'] < 12 and s['spread'] < 55:          # dark with bright accents (torches, eyes) is fine
        f.append('TOO_DARK')
    if s['hi'] > .25:
        f.append('BLOWN')
    if s['C'] < 6 and s['spread'] < 60:             # a punchy black/white impact frame is fine
        f.append('DULL')
    return f

def frames_of(paths, fps):
    import subprocess, tempfile, glob, os
    out = []
    for p in paths:
        if p.lower().endswith(('.mp4', '.mov', '.webm', '.mkv', '.avi')):
            d = tempfile.mkdtemp()
            subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-vf', f'fps={fps},scale=480:-1', f'{d}/%04d.jpg'], check=True)
            out += [(f'{os.path.basename(p)} {i / fps:5.1f}s', Image.open(f).convert('RGB'))
                    for i, f in enumerate(sorted(glob.glob(d + '/*.jpg')))]
        else:
            out.append((os.path.basename(p), Image.open(p).convert('RGB')))
    return out

def look(a):
    fr = frames_of(a.inputs, a.fps); rows = []; bad = 0
    for name, im in fr:
        s = look_stats(im); fl = look_flags(s); rows.append((name, im, s, fl)); bad += bool(fl)
        print(f"  {name:28s} chroma {s['chroma']:.0%}  hue {s['top']:.0%}  spread {s['spread']:3.0f}  L50 {s['L50']:3.0f}  "
              + (' '.join(fl) if fl else 'ok'))
    med = {k: float(np.median([r[2][k] for r in rows])) for k in ('chroma', 'top', 'spread', 'L50', 'lc')}
    print('median  ' + '  '.join(f'{k} {v:.2f}' for k, v in med.items()))
    print('RELL    ' + '  '.join(f'{k} {v:.2f}' for k, v in RELL.items()))
    share = bad / max(1, len(rows))
    print(f'LOOK: {bad}/{len(rows)} frames flagged ({share:.0%}) -> ' + ('OK' if share <= .25 else
          'NOT RELL: fix the lighting (references/lighting-look.md), not the VFX'))
    if a.out:
        n = min(len(rows), 24); step = max(1, len(rows) // n); sel = rows[::step][:n]; W, H = 320, 180
        sheet = Image.new('RGB', (W * 4, (H + 20) * ((len(sel) + 3) // 4)), (20, 20, 22)); d = ImageDraw.Draw(sheet)
        for i, (name, im, s, fl) in enumerate(sel):
            x, y = (i % 4) * W, (i // 4) * (H + 20); sheet.paste(im.resize((W, H)), (x, y))
            d.text((x + 4, y + H + 3), f"{name.split()[-1]} {' '.join(fl) or 'ok'}", font=font(12),
                   fill=(255, 90, 90) if fl else (140, 230, 140))
        sheet.save(a.out); print('->', a.out)

def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest='cmd', required=True)
    p1 = sub.add_parser('analyze'); p1.add_argument('ref'); p1.add_argument('--crop'); p1.add_argument('--colors', type=int, default=8); p1.add_argument('-o', '--out')
    p2 = sub.add_parser('compare'); p2.add_argument('ref'); p2.add_argument('previews', nargs='+'); p2.add_argument('--crop')
    p2.add_argument('--colors', type=int, default=8); p2.add_argument('-o', '--out', required=True)
    p3 = sub.add_parser('look'); p3.add_argument('inputs', nargs='+'); p3.add_argument('--fps', type=float, default=2)
    p3.add_argument('-o', '--out')
    a = ap.parse_args(); {'analyze': analyze, 'compare': compare, 'look': look}[a.cmd](a)

if __name__ == '__main__':
    main()
