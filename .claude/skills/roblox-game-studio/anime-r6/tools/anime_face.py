# Anime face decal for the R6 head (transparent PNG, the R6 skin shows through: no second skin patch).
# Follows the style guide (fiche p. 8-9): big readable eyes, upper lash silhouette, visible white, iris highlight,
# brows in the hair colour, small nose and mouth, all checked later on the 3D head (head_check.py).
# Usage:
#   python -I anime_face.py OUT.png --iris "#8a5cc8" --hair "#e8c46a" [--eyes soft|sharp|round|narrow|tired|closed]
#        [--lashes female|male] [--lid 0.25] [--brows calm|stern|raised|angry|none] [--mouth line|smile|frown|smirk|open|grin]
#        [--gaze 0.0] [--pupil round|slit] [--blush] [--mole x,y] [--line "#2a1a1e"] [--skin "#f4c9a8"] [--size 1024]
#        [--style rell|anime]
# --style rell (default) = RELL Seas look (matched on RELL movie / in-game close-ups, see the vault note): BIG tall eyes,
#   deep iris (dark upper half, light crescent at the bottom, radial strokes), THICK dark lash band with an outer wing,
#   strong double-lid crease, cool lid shadow, thick brows, painted skin shading (eye sockets, nose, jaw sides, lip).
#   --style anime = the thinner, lighter v11 eye (closer to a TV-anime cel face).
# --lid 0..0.6 = how much the upper lid covers the top of the iris (resting face ~0.25, stern ~0.35).
# --gaze -1..1 moves both irises sideways (screen units of the eye width; + = to the viewer's right).
# --mole x,y = beauty mark in face coords (0..1, viewer's view), e.g. 0.70,0.60 under the viewer-right eye.
# The PNG maps to the whole front face of the R6 head (x: viewer left -> right, y: top -> bottom).
import sys, math, argparse
from PIL import Image, ImageDraw, ImageFilter, ImageChops

K = 4  # supersampling

def hx(h, a=255):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)

def mix(a, b, t): return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(len(a)))

class Canvas:
    def __init__(self, size):
        self.W = size * K; self.size = size
        self.im = Image.new('RGBA', (self.W, self.W), (0, 0, 0, 0))
    def P(self, x, y): return (x * self.W, y * self.W)
    def layer(self): return Image.new('RGBA', self.im.size, (0, 0, 0, 0))
    def taper(self, d, pts, w0, wm, w1, fill):
        """Filled stroke along pts (face coords) with width w0 -> wm (middle) -> w1."""
        n = len(pts); L = []; R = []
        for i, (x, y) in enumerate(pts):
            a = pts[max(0, i - 1)]; b = pts[min(n - 1, i + 1)]; dx, dy = b[0] - a[0], b[1] - a[1]
            ln = math.hypot(dx, dy) or 1; nx, ny = -dy / ln, dx / ln; t = i / max(1, n - 1)
            w = w0 + (wm - w0) * (t * 2) if t < .5 else wm + (w1 - wm) * (t - .5) * 2
            L.append(self.P(x + nx * w / 2, y + ny * w / 2)); R.append(self.P(x - nx * w / 2, y - ny * w / 2))
        d.polygon(L + R[::-1], fill=fill)

def bez(p0, p1, p2, n=16):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in [i / (n - 1) for i in range(n)]]

# eye shapes: width, opening height, outer-corner lift, top-lid peak position (0 inner .. 1 outer), lower-lid depth
SHAPES = {
    'soft':   dict(w=.205, h=.150, lift=.012, peak=.42, low=.42),
    'round':  dict(w=.200, h=.175, lift=.004, peak=.48, low=.50),
    'sharp':  dict(w=.215, h=.125, lift=.026, peak=.38, low=.36),
    'narrow': dict(w=.215, h=.095, lift=.022, peak=.40, low=.30),
    'tired':  dict(w=.205, h=.090, lift=.000, peak=.50, low=.38),
}

def opening(cx, cy, side, s, lid):
    """Top and bottom lid curves, inner corner (t=0) -> outer corner (t=1)."""
    w, h = s['w'], s['h']; ix, ox = cx - side * w / 2, cx + side * w / 2
    iy, oy = cy + h * .10, cy + h * .10 - s['lift'] - h * .08
    top, bot = [], []
    for k in range(33):
        t = k / 32; x = ix + (ox - ix) * t; y = iy + (oy - iy) * t
        # asymmetric arch: rises fast from the inner corner, peaks at `peak`, rolls down to the outer corner
        u = t / s['peak'] if t < s['peak'] else 1 - (t - s['peak']) / (1 - s['peak'])
        arch = math.sin(math.pi / 2 * max(0, min(1, u))) ** (1.15 if t < s['peak'] else .5)   # gentle rise from the pointed inner corner, full roll at the outer corner
        top.append((x, y - h * .72 * arch * (1 - lid * .55)))
        bot.append((x, y + h * s['low'] * .62 * math.sin(math.pi * t) ** .8))
    return top, bot

def eye(c, cx, cy, side, a):
    shape = 'tired' if a.eyes == 'tired' else a.eyes
    line = hx(a.line); d = ImageDraw.Draw(c.im)
    if a.eyes == 'closed':
        s = SHAPES['soft']; pts = bez((cx - side * s['w'] / 2, cy + .004), (cx, cy + .03), (cx + side * s['w'] / 2, cy - .006))
        c.taper(d, pts, .005, .016, .004, line); return
    s = dict(SHAPES[shape]); rell = a.style == 'rell'
    if rell: s['w'] *= 1.08; s['h'] *= 1.22; s['lift'] *= .8          # RELL: bigger, taller opening
    w, h = s['w'], s['h']
    top, bot = opening(cx, cy, side, s, a.lid)
    poly = [c.P(*p) for p in top + bot[::-1]]
    mask = Image.new('L', c.im.size, 0); ImageDraw.Draw(mask).polygon(poly, fill=255)
    base = c.layer(); bd = ImageDraw.Draw(base)
    bd.polygon(poly, fill=(250, 248, 247, 255))
    # iris: tall oval, top clipped by the lid; gradient deep (top) -> iris -> light (bottom)
    ic = hx(a.iris); deep = mix(ic, (12, 6, 18, 255), .74 if rell else .62); lite = mix(ic, (255, 250, 255, 255), .42)
    if rell: ic = mix(ic, (20, 10, 30, 255), .12)                    # a touch deeper: RELL irises read dark at game distance
    rx, ry = (w * .32, h * .74) if rell else (w * .30, h * .66); gx = cx + a.gaze * w * .18; gy = cy + h * .10
    il = c.layer(); ild = ImageDraw.Draw(il)
    for k in range(64):
        t = k / 63; y0 = gy - ry + 2 * ry * t
        col = mix(deep, ic, min(1, t / .48)) if t < .48 else mix(ic, lite, ((t - .48) / .52) ** 1.3)
        ild.rectangle([c.P(gx - rx, y0), c.P(gx + rx, y0 + 2 * ry / 63 + .002)], fill=col)
    cm = Image.new('L', c.im.size, 0); ImageDraw.Draw(cm).ellipse([c.P(gx - rx, gy - ry), c.P(gx + rx, gy + ry)], fill=255)
    base.paste(il, (0, 0), cm); bd = ImageDraw.Draw(base)
    bd.ellipse([c.P(gx - rx, gy - ry), c.P(gx + rx, gy + ry)], outline=mix(deep, (0, 0, 0, 255), .3), width=max(1, int(.005 * c.W)))
    if rell:                                              # painted radial strokes instead of a ring
        st = c.layer(); sd_ = ImageDraw.Draw(st)              # own layer: a translucent line drawn in place would punch the alpha
        for ang in range(0, 360, 24):
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            sd_.line([c.P(gx + ca * rx * .42, gy + sa * ry * .42), c.P(gx + ca * rx * .9, gy + sa * ry * .9)], fill=deep[:3] + (90,), width=max(1, int(.0028 * c.W)))
        st.putalpha(ImageChops.multiply(st.getchannel('A'), cm)); base.alpha_composite(st); bd = ImageDraw.Draw(base)
        bd.ellipse([c.P(gx - rx, gy - ry), c.P(gx + rx, gy + ry)], outline=mix(deep, (0, 0, 0, 255), .4), width=max(1, int(.008 * c.W)))
    else:
        ring = mix(ic, (255, 255, 255, 255), .25)        # thin inner ring (Rudeus' iris pattern), very light touch
        bd.ellipse([c.P(gx - rx * .62, gy - ry * .62), c.P(gx + rx * .62, gy + ry * .62)], outline=ring[:3] + (55,), width=max(1, int(.003 * c.W)))
    pd = mix(deep, (0, 0, 0, 255), .5)
    if a.pupil == 'slit':
        bd.ellipse([c.P(gx - rx * .14, gy - ry * .6), c.P(gx + rx * .14, gy + ry * .5)], fill=pd)
    else:
        bd.ellipse([c.P(gx - rx * .36, gy - ry * .42), c.P(gx + rx * .36, gy + ry * .34)], fill=pd)
    # lid shadow on the white + iris top (soft, cool)
    sh = c.layer(); ImageDraw.Draw(sh).polygon([c.P(*p) for p in top] + [c.P(x, y + h * (.36 if rell else .30)) for x, y in top[::-1]], fill=(60, 50, 90, 160 if rell else 120))
    base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(c.W * .007))); bd = ImageDraw.Draw(base)
    # highlights: same screen side on both eyes (one light), big upper-left + small lower-right
    hx0, hy0 = gx - rx * .38, gy - ry * .32
    bd.ellipse([c.P(hx0 - rx * .26, hy0 - ry * .2), c.P(hx0 + rx * .26, hy0 + ry * .2)], fill=(255, 255, 255, 255))
    bd.ellipse([c.P(gx + rx * .36 - .008, gy + ry * .34 - .008), c.P(gx + rx * .36 + .008, gy + ry * .34 + .008)], fill=(255, 255, 255, 215))
    base.putalpha(ImageChops.multiply(base.getchannel('A'), mask)); c.im.alpha_composite(base)
    d = ImageDraw.Draw(c.im)
    # upper lash line: thick, heaviest on the outer half, running past the outer corner
    o = top[-1]; fem = a.lashes == 'female'
    tail = [(o[0] + side * .02, o[1] + .002), (o[0] + side * .038, o[1] - (.006 if fem else -.004))]
    if rell and not fem: tail = [(o[0] + side * .026, o[1] + .006), (o[0] + side * .046, o[1] + .016)]   # wing slightly down
    c.taper(d, top[2:] + tail, .007 if rell else .006, (.042 if fem else .036) if rell else (.030 if fem else .024), .003, line)
    c.taper(d, [top[0], top[1], top[2]], .002, .005, .007 if rell else .006, line)   # thin inner start
    if rell:                                                                    # extra weight on the outer third (RELL lash band)
        c.taper(d, [(x, y + .007) for x, y in top[20:]] + [tail[0]], .008, .016, .005, line)
    if fem:                                                                     # solid outer lash flare (one wedge), not thin curls
        p0, p1 = top[22], top[-1]
        flare = [c.P(*p0), c.P(p1[0] + side * .05, p1[1] - .022), c.P(p1[0] + side * .03, p1[1] + .004), c.P(*top[27])]
        d.polygon(flare, fill=line)
        q = top[-3]; c.taper(d, bez(q, (q[0] + side * .02, q[1] - .02), (q[0] + side * .036, q[1] - .03), 8), .006, .004, .001, line)
    crease = [(x, y - .016 - h * .05 * math.sin(math.pi * k / 32)) for k, (x, y) in enumerate(top)][10:27]
    if rell: crease = [(x, y - .012 - h * .08 * math.sin(math.pi * k / 32)) for k, (x, y) in enumerate(top)][6:28]
    c.taper(d, crease, .001, .0065 if rell else .004, .001, line[:3] + (195 if rell else 140,))   # double-lid crease
    low = bot[14:31]                                                             # lower lash: outer half, thin, warm
    c.taper(d, low, .0015, .005, .002, mix(line, (150, 90, 90, 255), .35)[:3] + (215,))
    if fem:
        p = bot[29]; c.taper(d, bez(p, (p[0] + side * .01, p[1] + .006), (p[0] + side * .02, p[1] + .004), 6), .004, .002, .001, line[:3] + (200,))

def brow(c, cx, cy, side, a):
    if a.brows == 'none':
        return
    col = mix(hx(a.hair), (40, 18, 14, 255), .66 if a.style == 'rell' else .55) if a.hair else hx(a.line)   # hair colour, darkened enough to read on skin
    d = ImageDraw.Draw(c.im)
    tilt = {'calm': -.006, 'stern': .022, 'raised': -.03, 'angry': .045}[a.brows]
    th = (.022 if a.lashes == 'female' else .032) * (1.4 if a.style == 'rell' else 1)
    p0 = (cx - side * .10, cy + tilt); p2 = (cx + side * .13, cy + .018 - tilt * .2)
    p1 = (cx + side * .02, cy - .026 + tilt * .25)
    c.taper(d, bez(p0, p1, p2, 18), th * .8, th, .003, col)

def skin_paint(c, a):
    """RELL painted skin (transparent shading over the R6 skin): eye sockets, jaw sides, nose side, under-lip."""
    skin = hx(a.skin) if a.skin else (244, 200, 170, 255); sh = mix(skin, (70, 20, 35, 255), .55)
    def soft(fn, blur):
        lay = c.layer(); fn(ImageDraw.Draw(lay)); c.im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(c.W * blur)))
    soft(lambda d: [d.ellipse([c.P(x - .15, a.eye_y - .17), c.P(x + .15, a.eye_y + .04)], fill=sh[:3] + (36,)) for x in (a.eye_x, 1 - a.eye_x)], .022)
    soft(lambda d: (d.ellipse([c.P(-.16, .5), c.P(.06, 1.15)], fill=sh[:3] + (55,)), d.ellipse([c.P(.94, .5), c.P(1.16, 1.15)], fill=sh[:3] + (55,))), .035)
    soft(lambda d: d.ellipse([c.P(.46, .775), c.P(.54, .8)], fill=sh[:3] + (55,)), .006)

def nose_mouth(c, a):
    line = hx(a.line); skin = hx(a.skin) if a.skin else (244, 200, 170, 255)
    sh = mix(skin, (120, 40, 50, 255), .45)
    lay = c.layer(); ld = ImageDraw.Draw(lay)                     # nose: soft side shadow + tiny tip tick
    c.taper(ld, bez((.505, .575), (.512, .62), (.502, .652), 10), .002, .012, .006, sh[:3] + (110,))
    c.im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(c.W * .004)))
    d = ImageDraw.Draw(c.im)
    c.taper(d, bez((.488, .66), (.5, .667), (.512, .658), 6), .002, .005, .002, sh[:3] + (200,))
    m = a.mouth; lc = line[:3] + (230,); cy = .745
    if m == 'line':
        c.taper(d, bez((.455, cy), (.5, cy + .006), (.545, cy - .001), 14), .003, .008, .003, lc)
    elif m == 'smile':
        c.taper(d, bez((.445, cy - .01), (.5, cy + .026), (.555, cy - .01), 14), .003, .009, .003, lc)
    elif m == 'frown':
        c.taper(d, bez((.45, cy + .012), (.5, cy - .01), (.55, cy + .012), 14), .003, .008, .003, lc)
    elif m == 'smirk':
        c.taper(d, bez((.455, cy + .004), (.51, cy + .01), (.56, cy - .016), 14), .003, .009, .003, lc)
    else:   # open / grin: small open mouth with a dark fill, tongue tint, teeth line for grin
        poly = bez((.45, cy - .006), (.5, cy + (.05 if m == 'open' else .035)), (.55, cy - .006), 16)
        d.polygon([c.P(*p) for p in poly], fill=(90, 30, 40, 255))
        if m == 'grin':
            d.polygon([c.P(*p) for p in bez((.452, cy - .004), (.5, cy + .014), (.548, cy - .004), 12)], fill=(250, 250, 250, 255))
        c.taper(d, bez((.445, cy - .008), (.5, cy - .002), (.555, cy - .008), 12), .003, .006, .003, lc)
    if a.blush:
        lay = c.layer(); ld = ImageDraw.Draw(lay)
        for x in (.27, .73):
            ld.ellipse([c.P(x - .065, .615), c.P(x + .065, .66)], fill=(235, 120, 120, 70))
        c.im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(c.W * .012)))
    if a.mole:
        x, y = a.mole; d.ellipse([c.P(x - .006, y - .006), c.P(x + .006, y + .006)], fill=line[:3] + (230,))

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--iris', default='#4a7ad0'); ap.add_argument('--hair', default=None)
    ap.add_argument('--eyes', default='soft', choices=['soft', 'round', 'sharp', 'narrow', 'tired', 'closed'])
    ap.add_argument('--lashes', default='male', choices=['female', 'male']); ap.add_argument('--lid', type=float, default=.2)
    ap.add_argument('--brows', default='calm', choices=['calm', 'stern', 'raised', 'angry', 'none'])
    ap.add_argument('--mouth', default='line', choices=['line', 'smile', 'frown', 'smirk', 'open', 'grin'])
    ap.add_argument('--gaze', type=float, default=0.0); ap.add_argument('--pupil', default='round', choices=['round', 'slit'])
    ap.add_argument('--blush', action='store_true'); ap.add_argument('--mole', default=None)
    ap.add_argument('--line', default='#2a1a1e'); ap.add_argument('--skin', default=None); ap.add_argument('--size', type=int, default=1024)
    ap.add_argument('--eye-y', type=float, default=.52, help='eye line height on the face (0 top .. 1 bottom)')
    ap.add_argument('--eye-x', type=float, default=.30, help='viewer-left eye centre x (the other is mirrored)')
    ap.add_argument('--style', default='rell', choices=['rell', 'anime'])
    a = ap.parse_args(argv)
    a.mole = tuple(float(v) for v in a.mole.split(',')) if a.mole else None
    c = Canvas(a.size)
    if a.style == 'rell': skin_paint(c, a)
    for side, cx in ((-1, a.eye_x), (1, 1 - a.eye_x)):
        eye(c, cx, a.eye_y, side, a)
        brow(c, cx, a.eye_y - .135 - (.012 if a.brows in ('stern', 'angry') else 0), side, a)
    nose_mouth(c, a)
    c.im.resize((a.size, a.size), Image.LANCZOS).save(a.out)
    print('FACE', a.out)

if __name__ == '__main__':
    main()
