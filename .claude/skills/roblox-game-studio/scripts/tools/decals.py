#!/usr/bin/env python3
"""Anime face + tattoo decals (transparent PNG) for R6 heads/limbs (Roblox Decal, Face = Front).

  python3 decals.py face OUT.png [--style rell|flat] [--eyes sharp|round|angry|tired|closed] [--iris #hex]
                     [--brows angry|calm|thick|none] [--mouth smirk|grin|line|open|frown|teeth]
                     [--extra scar,patch_right,patch_left,marks,lightning,stubble,blush,nose]
                     [--hair #hex] [--skin #hex] [--line #hex]        (rell style only)
--style rell (default, v8 - matched on zoomed RELL movie frames, see references/images/face_rell_v8.jpg):
  EYES: big gradient iris (deep top, light bottom) CLIPPED by the upper lid - white only at the corners; pupil =
  dark shade of the iris (never pure black); ONE big glint upper-left (same side on both eyes); thick very-dark-
  BROWN upper line running past the outer corner and turning down; thin double-lid line; brown lower lash.
  BROWS: tapered, in the HAIR colour (--hair; white-haired elder = light brows).
  SKIN: painted shading tinted from --skin (eye sockets, nose side + tip + nostril, lower-lip shade, side/jaw
  darkening, light blush) -> the head reads as a painted face, not a sticker. Always pass --skin = head colour.
--style flat = the old flat cartoon face (refused as "too simple" next to RELL).
  python3 decals.py tattoo OUT.png [--style lightning|tribal|stripes|runes] [--color #hex] [--seed N]

Faces follow the reference avatars: thick black upper lash line, sharp almond eyes, coloured iris with a white
glint, angled brows, small expressive mouth. Drawn 4x then downsampled (clean anti-aliased lines).
Patch options draw the eye CLOSED under a 3D eyepatch (rbx_character.eyepatch) so nothing pokes through.
Tattoos: Decal on a limb/torso face (Front/Back/Left/Right) or bake into Classic Shirt templates.
"""
import sys, math, random
from PIL import Image, ImageDraw, ImageChops, ImageFilter

S = 512; K = 4; W = S * K
BLACK = (18, 14, 20, 255)

def hx(h, a=255):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)

def P(x, y): return (x * W, y * W)  # normalised coords (0..1) -> canvas

def eye(im, d, cx, cy, side, kind, iris):
    """side = +1 for the character's left eye (image right), -1 for its right eye (image left)."""
    w, h = .22, {'round': .17, 'sharp': .125, 'angry': .11, 'tired': .08, 'closed': 0}[kind]
    if kind == 'closed':
        d.line([P(cx - w / 2, cy), P(cx, cy + .025), P(cx + w / 2, cy)], fill=BLACK, width=int(.018 * W), joint='curve'); return
    slant = {'angry': .035, 'sharp': .02}.get(kind, 0) * side
    # white sclera (almond), iris, pupil, glint
    top = [P(cx - w / 2, cy + slant * -1), P(cx - w / 4, cy - h / 2), P(cx + w / 4, cy - h / 2 - slant / 2), P(cx + w / 2, cy - h / 3 + slant)]
    bot = [P(cx + w / 2, cy - h / 3 + slant), P(cx + w / 5, cy + h / 2), P(cx - w / 4, cy + h / 2.3), P(cx - w / 2, cy + slant * -1)]
    d.polygon(top + bot, fill=(255, 255, 255, 255))
    # iris/pupil/glint on their own layer, clipped to the sclera (never spill outside the eye)
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    mask = Image.new('L', im.size, 0); ImageDraw.Draw(mask).polygon(top + bot, fill=255)
    ir = h * .5 + .025
    ld.ellipse([P(cx - ir * .78, cy - ir), P(cx + ir * .78, cy + ir)], fill=hx(iris))
    ld.ellipse([P(cx - ir * .4, cy - ir * .5), P(cx + ir * .4, cy + ir * .7)], fill=BLACK)
    ld.ellipse([P(cx - ir * .55, cy - ir * .75), P(cx - ir * .1, cy - ir * .3)], fill=(255, 255, 255, 255))
    lay.putalpha(ImageChops.multiply(lay.getchannel('A'), mask)); im.alpha_composite(lay)
    # thick upper lash line (the anime look) + thin lower line
    d.line(top + [P(cx + w / 2 + .02, cy - h / 2.2 + slant)], fill=BLACK, width=int(.022 * W), joint='curve')
    d.line(bot[1:3], fill=BLACK, width=int(.007 * W))

def brow(d, cx, cy, side, kind):
    if kind == 'none':
        return
    tilt = {'angry': .05, 'thick': .03, 'calm': -.01}[kind]
    th = {'angry': .032, 'thick': .045, 'calm': .02}[kind]
    inner = (cx - .1 * side, cy + tilt); outer = (cx + .1 * side, cy - tilt * .3)
    d.polygon([P(*inner), P(outer[0], outer[1] - th * .6), P(outer[0], outer[1]), P(inner[0], inner[1] + th)], fill=BLACK)

def mouth(d, kind):
    cx, cy = .5, .76
    if kind == 'smirk':
        d.line([P(cx - .07, cy), P(cx + .03, cy + .008), P(cx + .09, cy - .03)], fill=BLACK, width=int(.014 * W), joint='curve')
    elif kind == 'line':
        d.line([P(cx - .06, cy), P(cx + .06, cy)], fill=BLACK, width=int(.012 * W))
    elif kind == 'frown':
        d.arc([P(cx - .08, cy), P(cx + .08, cy + .08)], 200, 340, fill=BLACK, width=int(.013 * W))
    elif kind in ('grin', 'teeth'):
        d.chord([P(cx - .11, cy - .05), P(cx + .11, cy + .07)], 0, 180, fill=BLACK)
        d.chord([P(cx - .095, cy - .035), P(cx + .095, cy + .045)], 0, 180, fill=(255, 255, 255, 255))
        if kind == 'teeth':
            for x in (-.05, 0, .05):
                d.line([P(cx + x, cy + .005), P(cx + x, cy + .035)], fill=BLACK, width=int(.006 * W))
    elif kind == 'open':
        d.ellipse([P(cx - .05, cy - .03), P(cx + .05, cy + .06)], fill=BLACK)
        d.ellipse([P(cx - .03, cy + .02), P(cx + .03, cy + .055)], fill=(190, 40, 60, 255))

def _extras(im, extra):
    d = ImageDraw.Draw(im)
    if 'scar' in extra:
        d.line([P(.62, .3), P(.76, .62)], fill=(150, 40, 50, 255), width=int(.02 * W))
        for t in (.3, .5, .7):
            x, y = .62 + .14 * t, .3 + .32 * t
            d.line([P(x - .03, y + .005), P(x + .03, y - .01)], fill=(150, 40, 50, 255), width=int(.01 * W))
    if 'marks' in extra:
        for side in (-1, 1):
            cx = .5 + .2 * side
            for k in range(2):
                d.polygon([P(cx - .05, .6 + k * .035), P(cx + .05, .6 + k * .035 - .01), P(cx + .05, .61 + k * .035)], fill=BLACK)
    if 'lightning' in extra:
        pts = [(.93, .22), (.86, .4), (.91, .42), (.83, .62), (.88, .64), (.8, .86)]
        d.line([P(*p) for p in pts], fill=BLACK, width=int(.022 * W), joint='curve')
    if 'stubble' in extra:
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).chord([P(.24, .5), P(.76, .98)], 0, 180, fill=(60, 40, 40, 70))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(W * .02))); d = ImageDraw.Draw(im)
    if 'blush' in extra:
        for cx in (.26, .74):
            d.ellipse([P(cx - .06, .6), P(cx + .06, .64)], fill=(255, 110, 130, 110))
    return im

def face(out, eyes='sharp', iris='#3d8bff', brows='angry', mouth_kind='smirk', extra=()):
    im = Image.new('RGBA', (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for side, cx in ((-1, .31), (1, .69)):
        patched = ('patch_right' in extra and side == -1) or ('patch_left' in extra and side == 1)
        eye(im, d, cx, .5, side, 'closed' if patched else eyes, iris)
        brow(d, cx, .36, side, brows)
    im = _extras(im, extra); d = ImageDraw.Draw(im)
    mouth(ImageDraw.Draw(im), mouth_kind)
    im.resize((S, S), Image.LANCZOS).save(out)

# ------------------------------------------------------------------ RELL painted face (round 7)
def _lerp(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(len(a)))

def _taper(d, pts, w0, w1, fill, mid=None):
    """Filled tapered stroke along pts (normalised), width w0 -> (mid) -> w1 (normalised)."""
    n = len(pts); L = []; R = []
    for i, (x, y) in enumerate(pts):
        a = pts[max(0, i - 1)]; b = pts[min(n - 1, i + 1)]; dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy) or 1; nx, ny = -dy / ln, dx / ln; t = i / (n - 1)
        w = (w0 + (mid - w0) * t * 2 if t < .5 else mid + (w1 - mid) * (t - .5) * 2) if mid is not None else w0 + (w1 - w0) * t
        L.append(P(x + nx * w / 2, y + ny * w / 2)); R.append(P(x - nx * w / 2, y - ny * w / 2))
    d.polygon(L + R[::-1], fill=fill)

def _curve(p0, p1, p2, n=12):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in [i / (n - 1) for i in range(n)]]

LINE = (34, 20, 22, 255)            # RELL lid line: very dark warm brown, never pure black

def _soft(im, draw_fn, blur):
    """Draw on a transparent layer, blur it, composite (painted shading)."""
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); draw_fn(ImageDraw.Draw(lay))
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(W * blur)))

EYE_W = .23                          # v9: RELL eyes are BIG on the R6 head (each ~1/4 of the face width)
EYE_H = {'round': .19, 'sharp': .155, 'angry': .14, 'tired': .1, 'closed': 0}

def _opening(cx, cy, side, kind):
    """Eye opening as (top, bottom) point lists from the inner corner (t=0) to the outer corner (t=1).
    RELL shape = tall rounded rectangle: flat-ish top lid, steep sides, round bottom; angry lowers the INNER lid."""
    w, h = EYE_W, EYE_H[kind]; ang = {'angry': .5, 'sharp': .22}.get(kind, 0)
    ix, ox = cx - side * w / 2, cx + side * w / 2; iy, oy = cy + h * .12, cy - h * .06
    top, bot = [], []
    for k in range(25):
        t = k / 24; x = ix + (ox - ix) * t; y = iy + (oy - iy) * t
        top.append((x, y - h * .58 * math.sin(math.pi * t) ** .32 + h * ang * (1 - t) ** 1.5 * math.sin(math.pi * min(1, t * 1.6)) ** .5))
        bot.append((x, y + h * .44 * math.sin(math.pi * t) ** .55))
    return top, bot[::-1]

def rell_eye(im, cx, cy, side, kind, iris, line=LINE, pupil='round'):
    """RELL Seas eye v9 (zoomed movie frames, checked on the R6 head with blender/face_check.py): BIG tall opening,
    huge iris (dark upper third, light lower crescent) clipped by a THICK upper lash line with an outer wing, white only
    at the corners, pupil = darkest iris shade (round or 'slit'), 1 big glint upper-left + 1 small lower-right, strong
    double-lid crease, thin brown lower lash on the outer half, grey-blue lid shadow on the white."""
    d = ImageDraw.Draw(im); w, h = EYE_W, EYE_H[kind]
    if kind == 'closed':
        _taper(d, _curve((cx - w / 2, cy), (cx, cy + .035), (cx + w / 2, cy - .006)), .006, .005, line, mid=.022); return
    top, bot = _opening(cx, cy, side, kind); poly = [P(*p) for p in top + bot]
    mask = Image.new('L', im.size, 0); ImageDraw.Draw(mask).polygon(poly, fill=255)
    base = Image.new('RGBA', im.size, (0, 0, 0, 0)); bd = ImageDraw.Draw(base)
    bd.polygon(poly, fill=(248, 246, 244, 255))
    ic = hx(iris); deep = _lerp(ic, (10, 6, 12, 255), .7); lite = _lerp(ic, (255, 255, 240, 255), .45)
    rx, ry = w * .29, h * .7; ix, iy = cx + side * w * .03, cy + h * .14
    il = Image.new('RGBA', im.size, (0, 0, 0, 0)); ild = ImageDraw.Draw(il)
    for k in range(60):                                   # deep top -> iris -> light crescent at the bottom
        t = k / 59; y0 = iy - ry + 2 * ry * t
        c = _lerp(deep, ic, min(1, t / .5)) if t < .5 else _lerp(ic, lite, ((t - .5) / .5) ** 1.4)
        ild.rectangle([P(ix - rx, y0), P(ix + rx, y0 + 2 * ry / 59 + .001)], fill=c)
    for a in range(0, 360, 30):                           # fine radial strokes (painted iris texture)
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        ild.line([P(ix + ca * rx * .45, iy + sa * ry * .45), P(ix + ca * rx * .9, iy + sa * ry * .9)], fill=deep[:3] + (38,), width=int(.0025 * W))
    cm = Image.new('L', im.size, 0); ImageDraw.Draw(cm).ellipse([P(ix - rx, iy - ry), P(ix + rx, iy + ry)], fill=255)
    base.paste(il, (0, 0), cm); bd = ImageDraw.Draw(base)
    bd.ellipse([P(ix - rx, iy - ry), P(ix + rx, iy + ry)], outline=deep, width=int(.006 * W))
    pd = _lerp(deep, (0, 0, 0, 255), .45)
    if pupil == 'slit':
        bd.ellipse([P(ix - rx * .16, iy - ry * .62), P(ix + rx * .16, iy + ry * .5)], fill=pd)
    else:
        bd.ellipse([P(ix - rx * .4, iy - ry * .48), P(ix + rx * .4, iy + ry * .36)], fill=pd)
    shd = Image.new('RGBA', im.size, (0, 0, 0, 0))        # lid shadow: grey-blue band under the lash line
    ImageDraw.Draw(shd).polygon([P(*p) for p in top] + [P(x, y + h * .32) for x, y in top[::-1]], fill=(70, 60, 90, 150))
    base.alpha_composite(shd.filter(ImageFilter.GaussianBlur(W * .008))); bd = ImageDraw.Draw(base)
    gx, gy = ix - rx * .38, iy - ry * .28                  # glints: same screen side on both eyes (one light)
    bd.ellipse([P(gx - rx * .3, gy - ry * .2), P(gx + rx * .3, gy + ry * .2)], fill=(255, 255, 255, 255))
    bd.ellipse([P(ix + rx * .42 - .007, iy + ry * .3 - .007), P(ix + rx * .42 + .007, iy + ry * .3 + .007)], fill=(255, 255, 255, 200))
    base.putalpha(ImageChops.multiply(base.getchannel('A'), mask)); im.alpha_composite(base)
    d = ImageDraw.Draw(im)
    o = top[-1]; wing = [(o[0] + side * .028, o[1] + .006), (o[0] + side * .05, o[1] + .016)]      # outer wing, slightly down
    _taper(d, top + wing, .006, .002, line, mid=.034)                                           # THICK upper lash line
    _taper(d, [(x, y + .006) for x, y in top[16:]] + [wing[0]], .01, .004, line, mid=.014)          # extra weight on the outer third
    _taper(d, [(x, y - .03 - h * .14 * math.sin(math.pi * k / 24)) for k, (x, y) in enumerate(top)][4:22],
           .002, .002, line[:3] + (190,), mid=.007)                                                 # double-lid crease
    _taper(d, bot[:12], .006, .0015, _lerp(line, (130, 80, 70, 255), .35)[:3] + (220,), mid=.0045)  # lower lash, outer half

def rell_brow(d, cx, cy, side, kind, col=None):
    """Thick tapered brow in the HAIR colour (darkened): heavy at the inner end, thin outer tail."""
    if kind == 'none':
        return
    c = _lerp(hx(col), (10, 6, 6, 255), .4) if col else LINE
    tilt = {'angry': .05, 'thick': .012, 'calm': -.012}[kind]; th = {'angry': .04, 'thick': .05, 'calm': .03}[kind]
    p0 = (cx - side * .11, cy + tilt); p2 = (cx + side * .13, cy + .012 - tilt * .3); p1 = (cx + side * .015, cy - .03 + tilt * .2)
    _taper(d, _curve(p0, p1, p2, 16), th, .004, c, mid=th * .9)

def rell_mouth(d, kind, cx=.5, cy=.775, line=LINE):
    if kind in ('grin', 'teeth', 'open', 'frown'):
        return mouth(d, kind)
    lc = line[:3] + (235,)
    if kind == 'smirk':
        _taper(d, _curve((cx - .07, cy + .004), (cx + .01, cy + .014), (cx + .08, cy - .02), 12), .004, .006, lc, mid=.011)
    else:
        _taper(d, _curve((cx - .065, cy), (cx, cy + .008), (cx + .065, cy), 12), .004, .004, lc, mid=.01)

def _skin_shading(im, skin, line):
    """Painted skin: eye-socket shadow, nose side + tip + nostril line, lower-lip shade, side/jaw darkening, blush."""
    sh = _lerp(hx(skin), (60, 20, 30, 255), .55) if skin else (110, 55, 50, 255)
    a = lambda c, al: c[:3] + (al,)
    def socket(dd):
        for cx in (.31, .69):
            dd.ellipse([P(cx - .15, .37), P(cx + .15, .6)], fill=a(sh, 55))
    _soft(im, socket, .022)
    def jaw(dd):
        dd.ellipse([P(-.16, .5), P(.06, 1.15)], fill=a(sh, 55)); dd.ellipse([P(.94, .5), P(1.16, 1.15)], fill=a(sh, 55))
    _soft(im, jaw, .035)
    def blush(dd):
        for cx in (.24, .76):
            dd.ellipse([P(cx - .07, .64), P(cx + .07, .7)], fill=(220, 110, 100, 40))
    _soft(im, blush, .02)
    def nose(dd):
        _taper(dd, _curve((.482, .56), (.47, .62), (.48, .665), 8), .004, .009, a(sh, 85))
        dd.ellipse([P(.465, .655), P(.535, .69)], fill=a(sh, 105))
    _soft(im, nose, .006)
    d = ImageDraw.Draw(im)
    _taper(d, _curve((.473, .676), (.5, .692), (.527, .676), 8), .002, .002, a(line, 160), mid=.006)
    def lips(dd):
        dd.ellipse([P(.455, .805), P(.545, .835)], fill=a(sh, 60))
    _soft(im, lips, .006)

def rell_face(out, eyes='sharp', iris='#3d8bff', brows='angry', mouth_kind='smirk', extra=(), hair=None, skin=None, line=None, pupil='round'):
    im = Image.new('RGBA', (W, W), (0, 0, 0, 0))
    ln = hx(line) if line else LINE
    _skin_shading(im, skin, ln)
    for side, cx in ((-1, .315), (1, .685)):
        patched = ('patch_right' in extra and side == -1) or ('patch_left' in extra and side == 1)
        rell_eye(im, cx, .5, side, 'closed' if patched else eyes, iris, ln, pupil)
        rell_brow(ImageDraw.Draw(im), cx, .335 + (.02 if eyes in ('tired', 'angry') else 0), side, brows, hair)
    flat_extra = tuple(e for e in extra if e in ('scar', 'marks', 'lightning', 'stubble', 'blush'))
    if flat_extra:                                   # reuse the flat extras on a transparent layer
        tmp = Image.new('RGBA', im.size, (0, 0, 0, 0)); _extras(tmp, flat_extra); im.alpha_composite(tmp)
    rell_mouth(ImageDraw.Draw(im), mouth_kind, line=ln)
    im.resize((S, S), Image.LANCZOS).save(out)

def tattoo(out, style='lightning', color='#141016', seed=2):
    rnd = random.Random(seed); im = Image.new('RGBA', (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = hx(color)
    if style == 'lightning':  # bold zigzag bolts running down the limb, with forks
        for k in range(3):
            x = .2 + .3 * k + rnd.uniform(-.05, .05); y = 0; pts = [(x, y)]
            while y < 1:
                y += rnd.uniform(.08, .14); x += rnd.choice((-1, 1)) * rnd.uniform(.05, .1); pts.append((x, y))
            d.line([P(*p) for p in pts], fill=c, width=int(rnd.uniform(.03, .045) * W), joint='curve')
            for i in range(1, len(pts) - 1, 2):
                fx, fy = pts[i]; d.line([P(fx, fy), P(fx + rnd.choice((-1, 1)) * .08, fy + .07)], fill=c, width=int(.018 * W))
    elif style == 'tribal':
        for k in range(4):
            y = .15 + k * .22
            d.polygon([P(.05, y), P(.5, y - .08), P(.95, y), P(.5, y + .05)], fill=c)
            d.polygon([P(.3, y + .02), P(.5, y + .12), P(.7, y + .02), P(.5, y + .06)], fill=c)
    elif style == 'stripes':
        for k in range(5):
            y = .1 + k * .18; d.polygon([P(0, y), P(1, y - .04), P(1, y + .03), P(0, y + .06)], fill=c)
    elif style == 'runes':
        for _ in range(14):
            x, y = rnd.uniform(.1, .9), rnd.uniform(.1, .9)
            for _ in range(3):
                d.line([P(x, y), P(x + rnd.uniform(-.06, .06), y + rnd.uniform(-.06, .06))], fill=c, width=int(.014 * W))
    im.resize((S, S), Image.LANCZOS).save(out)

if __name__ == '__main__':
    a = sys.argv[1:]
    def opt(k, dflt):
        return a[a.index(k) + 1] if k in a else dflt
    if not a or a[0] not in ('face', 'tattoo'):
        sys.exit(__doc__)
    if a[0] == 'face':
        args = (a[1], opt('--eyes', 'sharp'), opt('--iris', '#3d8bff'), opt('--brows', 'angry'), opt('--mouth', 'smirk'),
                tuple(x for x in opt('--extra', '').split(',') if x))
        if opt('--style', 'rell') == 'rell':
            rell_face(*args, hair=opt('--hair', None), skin=opt('--skin', None), line=opt('--line', None), pupil=opt('--pupil', 'round'))
        else:
            face(*args)
    else:
        tattoo(a[1], opt('--style', 'lightning'), opt('--color', '#141016'), int(opt('--seed', '2')))
    print('wrote', a[1])
