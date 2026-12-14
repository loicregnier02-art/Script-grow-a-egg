"""Goblin shaman face decal: glowing slanted eyes, huge laughing mouth with fangs, painted green skin shading."""
import sys
from PIL import Image, ImageDraw, ImageFilter
S = 512; K = 4; W = S * K
P = lambda x, y: (x * W, y * W)
out = sys.argv[1]
im = Image.new('RGBA', (W, W), (0, 0, 0, 0))

def layer(draw_fn, blur=0):
    l = Image.new('RGBA', (W, W), (0, 0, 0, 0)); draw_fn(ImageDraw.Draw(l))
    if blur: l = l.filter(ImageFilter.GaussianBlur(blur * K))
    im.alpha_composite(l)

# painted skin shading (transparent elsewhere): dark sockets, cheek hollows, jaw/side darkening
def shade(d):
    for sx in (.3, .7):
        d.ellipse([P(sx - .16, .33), P(sx + .16, .55)], fill=(40, 52, 14, 120))
    for sx in (.2, .8):
        d.polygon([P(sx - .06, .56), P(sx + .04, .58), P(sx, .8)], fill=(50, 60, 16, 90))
    d.polygon([P(0, .3), P(.08, .3), P(.12, 1), P(0, 1)], fill=(44, 54, 14, 110))
    d.polygon([P(1, .3), P(.92, .3), P(.88, 1), P(1, 1)], fill=(44, 54, 14, 110))
layer(shade, blur=6)

LINE = (22, 18, 10, 255)
def eye(d, cx, side, glow):
    # slanted angry almond: inner corner low, outer corner high
    pts = [P(cx - side * .15, .455), P(cx - side * .05, .395), P(cx + side * .1, .365), P(cx + side * .16, .395),
           P(cx + side * .08, .47), P(cx - side * .06, .49)]
    if glow:
        d.polygon(pts, fill=(255, 70, 20, 255))
    else:
        d.polygon(pts, fill=(255, 120, 40, 255))
        d.polygon([P(cx - side * .08, .45), P(cx, .405), P(cx + side * .09, .4), P(cx + side * .04, .455)], fill=(255, 210, 90, 255))
        d.line(pts + [pts[0]], fill=LINE, width=int(.022 * W), joint='curve')
        d.line([pts[0], pts[1], pts[2], pts[3]], fill=LINE, width=int(.04 * W), joint='curve')  # heavy upper lid
        # brow ridge: thick angry wedge
        d.polygon([P(cx - side * .17, .37), P(cx + side * .18, .3), P(cx + side * .19, .335), P(cx - side * .14, .405)], fill=(30, 40, 10, 255))
for g in (True, False):
    layer(lambda d: [eye(d, cx, s, g) for cx, s in ((.31, -1), (.69, 1))], blur=10 if g else 0)

def mouth(d):
    m = [P(.22, .6), P(.36, .585), P(.5, .6), P(.64, .585), P(.78, .6), P(.72, .76), P(.6, .88), P(.5, .9),
         P(.4, .88), P(.28, .76)]
    d.polygon(m, fill=(70, 14, 20, 255))
    d.polygon([P(.34, .78), P(.5, .73), P(.66, .78), P(.6, .87), P(.5, .89), P(.4, .87)], fill=(196, 92, 110, 255))  # tongue
    d.line([P(.5, .76), P(.5, .86)], fill=(140, 50, 70, 255), width=int(.01 * W))
    # upper teeth row + 2 big fangs, lower fangs
    for x in (.3, .37, .44, .56, .63, .7):
        d.polygon([P(x - .035, .597), P(x + .035, .597), P(x, .64)], fill=(236, 230, 210, 255))
    for x in (.27, .73):
        d.polygon([P(x - .045, .6), P(x + .045, .6), P(x + (.01 if x < .5 else -.01), .7)], fill=(244, 240, 222, 255))
    for x in (.36, .64):
        d.polygon([P(x - .035, .84), P(x + .035, .84), P(x, .77)], fill=(236, 230, 210, 255))
    d.line(m + [m[0]], fill=LINE, width=int(.02 * W), joint='curve')
    # laugh lines + pointed chin
    for s in (-1, 1):
        d.line([P(.5 + s * .3, .55), P(.5 + s * .34, .62), P(.5 + s * .31, .72)], fill=(30, 40, 10, 200), width=int(.012 * W))
    d.line([P(.44, .96), P(.5, .99), P(.56, .96)], fill=(30, 40, 10, 200), width=int(.012 * W))
layer(mouth)
im.resize((S, S), Image.LANCZOS).save(out); print('wrote', out)
