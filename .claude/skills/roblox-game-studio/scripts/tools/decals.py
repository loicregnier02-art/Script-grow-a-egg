#!/usr/bin/env python3
"""Anime face + tattoo decals (transparent PNG) for R6 heads/limbs (Roblox Decal, Face = Front).

  python3 decals.py face OUT.png [--style rell|flat] [--eyes sharp|round|angry|tired|closed] [--iris #hex]
                     [--brows angry|calm|thick|none] [--mouth smirk|grin|line|open|frown|teeth]
                     [--extra scar,patch_right,patch_left,marks,lightning,stubble,blush,nose]
--style rell (default, round 7): the painted RELL Seas face - almond eyes with a GRADIENT iris (dark top, bright
bottom, dark rim, small pupil, 2 glints), thick TAPERED upper lash with an outer flick, eyelid crease, lash
shadow on the white, thin lower lash, tapered brows, a soft nose shadow and a tapered mouth. --style flat = the
old flat cartoon face (refused as "too simple" next to RELL).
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

def rell_eye(im, cx, cy, side, kind, iris):
    d = ImageDraw.Draw(im)
    w = .2; h = {'round': .14, 'sharp': .105, 'angry': .095, 'tired': .07, 'closed': 0}[kind]
    if kind == 'closed':
        _taper(d, _curve((cx - w / 2, cy), (cx, cy + .03), (cx + w / 2, cy - .005)), .006, .004, BLACK, mid=.016); return
    sl = {'angry': .03, 'sharp': .018}.get(kind, 0)
    inner, outer = (cx - side * w / 2, cy + .01), (cx + side * w / 2, cy - .012 - sl)      # outer corner higher
    top = _curve(inner, (cx - side * .01, cy - h * .95 - sl * .6), outer, 16)
    bot = _curve(outer, (cx + side * .015, cy + h * .62), inner, 16)
    poly = [P(*p) for p in top + bot]
    mask = Image.new('L', im.size, 0); ImageDraw.Draw(mask).polygon(poly, fill=255)
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    ld.polygon(poly, fill=(246, 244, 248, 255))
    ic = hx(iris); dark = _lerp(ic, (10, 8, 16, 255), .7); light = _lerp(ic, (255, 255, 255, 255), .45)
    ir = h * .7; ix, iy = cx + side * .004, cy - h * .02
    for k in range(40):                                                                  # vertical gradient iris
        t = k / 39; y0 = iy - ir + 2 * ir * t; c = _lerp(dark, ic, min(1, t * 1.8)) if t < .55 else _lerp(ic, light, (t - .55) / .45)
        ld.rectangle([P(ix - ir * .8, y0), P(ix + ir * .8, y0 + 2 * ir / 39 + .001)], fill=c)
    im_mask = Image.new('L', im.size, 0); ImageDraw.Draw(im_mask).ellipse([P(ix - ir * .8, iy - ir), P(ix + ir * .8, iy + ir)], fill=255)
    irl = Image.new('RGBA', im.size, (0, 0, 0, 0)); irl.paste(lay, (0, 0), im_mask)
    base = Image.new('RGBA', im.size, (0, 0, 0, 0)); bd = ImageDraw.Draw(base)
    bd.polygon(poly, fill=(246, 244, 248, 255))
    base.alpha_composite(irl); bd = ImageDraw.Draw(base)
    shd = Image.new('RGBA', im.size, (0, 0, 0, 0))                                       # soft lash shadow (top band)
    ImageDraw.Draw(shd).polygon([P(*p) for p in top] + [P(outer[0], outer[1] + h * .12), P(cx, cy - h * .45), P(inner[0], inner[1] + h * .05)],
                                fill=(60, 50, 80, 110))
    base.alpha_composite(shd.filter(ImageFilter.GaussianBlur(W * .004))); bd = ImageDraw.Draw(base)
    bd.ellipse([P(ix - ir * .8, iy - ir), P(ix + ir * .8, iy + ir)], outline=dark, width=int(.006 * W))   # iris rim
    for a in range(0, 360, 30):                                                          # fine radial strokes
        r0, r1 = ir * .45, ir * .78; ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        bd.line([P(ix + ca * r0 * .8, iy + sa * r0), P(ix + ca * r1 * .8, iy + sa * r1)], fill=dark[:3] + (90,), width=int(.002 * W))
    pr = ir * .36
    bd.ellipse([P(ix - pr * .75, iy - pr * 1.05), P(ix + pr * .75, iy + pr * .95)], fill=BLACK)
    bd.ellipse([P(ix - side * ir * .45 - .02, iy - ir * .38 - .018), P(ix - side * ir * .45 + .012, iy - ir * .38 + .012)], fill=(255, 255, 255, 255))
    bd.ellipse([P(ix + side * ir * .35 - .008, iy + ir * .4 - .008), P(ix + side * ir * .35 + .008, iy + ir * .4 + .008)], fill=(255, 255, 255, 230))
    base.putalpha(ImageChops.multiply(base.getchannel('A'), mask)); im.alpha_composite(base)
    d = ImageDraw.Draw(im)
    # thick tapered upper lash: thin at the inner corner, thick at the outer third, flick past the corner
    flick = (outer[0] + side * .035, outer[1] - .012 - sl * .5)
    _taper(d, top + [flick], .004, .006, BLACK, mid=.024)
    _taper(d, _curve((inner[0] + side * .03, cy - h * .85 - .02), (cx, cy - h * 1.05 - .03 - sl * .5), (outer[0] - side * .01, outer[1] - .03), 10),
           .002, .002, (40, 26, 30, 200), mid=.006)                                        # eyelid crease
    _taper(d, _curve((cx - side * .02, cy + h * .52), (cx + side * .05, cy + h * .5), (outer[0] - side * .004, outer[1] + .004), 10),
           .002, .006, (30, 20, 26, 230))                                                   # lower lash (outer 2/3)

def rell_brow(d, cx, cy, side, kind):
    if kind == 'none':
        return
    tilt = {'angry': .045, 'thick': .02, 'calm': -.012}[kind]; th = {'angry': .03, 'thick': .04, 'calm': .022}[kind]
    p0 = (cx - side * .11, cy + tilt); p2 = (cx + side * .12, cy - tilt * .2 + .012); p1 = (cx + side * .02, cy - .03)
    _taper(d, _curve(p0, p1, p2, 14), th, .004, BLACK, mid=th * .9)

def rell_mouth(d, kind, cx=.5, cy=.78):
    if kind in ('grin', 'teeth', 'open', 'frown'):
        return mouth(d, kind)
    if kind == 'smirk':
        _taper(d, _curve((cx - .07, cy + .004), (cx + .02, cy + .014), (cx + .08, cy - .022), 12), .004, .006, BLACK, mid=.012)
    else:
        _taper(d, _curve((cx - .06, cy), (cx, cy + .008), (cx + .06, cy), 12), .003, .003, BLACK, mid=.011)
    d.line([P(cx - .025, cy + .045), P(cx + .025, cy + .045)], fill=(60, 30, 30, 70), width=int(.008 * W))   # lower lip shade

def rell_face(out, eyes='sharp', iris='#3d8bff', brows='angry', mouth_kind='smirk', extra=()):
    im = Image.new('RGBA', (W, W), (0, 0, 0, 0))
    for side, cx in ((-1, .3), (1, .7)):
        patched = ('patch_right' in extra and side == -1) or ('patch_left' in extra and side == 1)
        rell_eye(im, cx, .52, side, 'closed' if patched else eyes, iris)
        rell_brow(ImageDraw.Draw(im), cx, .37, side, brows)
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    _taper(sd, _curve((.515, .58), (.54, .64), (.515, .675), 8), .004, .012, (90, 45, 35, 120))   # nose shadow
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(W * .003)))
    flat_extra = tuple(e for e in extra if e in ('scar', 'marks', 'lightning', 'stubble', 'blush'))
    if flat_extra:                                   # reuse the flat extras on a transparent layer
        tmp = Image.new('RGBA', im.size, (0, 0, 0, 0)); _extras(tmp, flat_extra); im.alpha_composite(tmp)
    rell_mouth(ImageDraw.Draw(im), mouth_kind)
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
        (rell_face if opt('--style', 'rell') == 'rell' else face)(a[1], opt('--eyes', 'sharp'), opt('--iris', '#3d8bff'), opt('--brows', 'angry'), opt('--mouth', 'smirk'),
             tuple(x for x in opt('--extra', '').split(',') if x))
    else:
        tattoo(a[1], opt('--style', 'lightning'), opt('--color', '#141016'), int(opt('--seed', '2')))
    print('wrote', a[1])
