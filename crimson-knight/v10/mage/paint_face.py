# Hand-painted face decal for the shadow mage (v10), from the character photo: narrow sharp eyes with a heavy
# upper lash line, dark blue-grey irises with one cel highlight, thin straight brows angled down toward the nose,
# small nose shadow, short calm mouth. Transparent PNG; the build maps it on a thin shell in front of the R6 head
# (U = -62..+62 deg around the head, V = z 2.0..3.0). Eyes sit just under the middle (head z ~2.45).
# Usage: python3 paint_face.py OUT.png
import sys
from PIL import Image, ImageDraw, ImageFilter

S = 4; N = 512 * S                                   # paint big, downsample (smooth anti-aliased cel edges)
img = Image.new("RGBA", (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
LINE = (18, 16, 24, 255); IRIS = (52, 66, 104, 255); IRIS_D = (24, 28, 48, 255); WHITE = (250, 250, 252, 255)
SKIN_SH = (222, 168, 140, 255); MOUTH = (120, 70, 66, 255); HI = (235, 240, 255, 255)
def P(pts): return [(x * N, y * N) for x, y in pts]

for side in (-1, 1):                                  # side -1 = screen-left eye (his right)
    cx = 0.5 + side * 0.155; ey = 0.575               # image y grows downward; V up => y = 1 - v
    def X(dx): return cx + side * dx                  # dx > 0 = toward the outer corner
    # white of the eye: narrow almond, outer corner higher (sharp look)
    d.polygon(P([(X(-0.085), ey + 0.012), (X(-0.03), ey - 0.03), (X(0.05), ey - 0.036), (X(0.095), ey - 0.022),
                 (X(0.07), ey + 0.018), (X(0.0), ey + 0.026)]), fill=WHITE)
    # iris: tall oval clipped by the lids, pupil, one highlight
    ix = X(0.0); d.ellipse(P([(ix - 0.033, ey - 0.042), (ix + 0.033, ey + 0.03)]), fill=IRIS)
    d.ellipse(P([(ix - 0.02, ey - 0.03), (ix + 0.02, ey + 0.004)]), fill=IRIS_D)
    d.ellipse(P([(ix - 0.011 - side * 0.006, ey - 0.03), (ix + 0.004 - side * 0.006, ey - 0.015)]), fill=HI)
    # clip the iris above/below the lids by repainting outside the almond with transparency
    mask_top = P([(X(-0.12), ey - 0.1), (X(0.13), ey - 0.1), (X(0.13), ey - 0.022), (X(0.095), ey - 0.022),
                  (X(0.05), ey - 0.036), (X(-0.03), ey - 0.03), (X(-0.085), ey + 0.012), (X(-0.12), ey + 0.012)])
    mask_bot = P([(X(-0.12), ey + 0.012), (X(-0.085), ey + 0.012), (X(0.0), ey + 0.026), (X(0.07), ey + 0.018),
                  (X(0.13), ey + 0.018), (X(0.13), ey + 0.08), (X(-0.12), ey + 0.08)])
    d.polygon(mask_top, fill=(0, 0, 0, 0)); d.polygon(mask_bot, fill=(0, 0, 0, 0))
    # heavy upper lash line, thicker at the outer corner, with a short flick
    d.polygon(P([(X(-0.092), ey + 0.014), (X(-0.035), ey - 0.036), (X(0.05), ey - 0.046), (X(0.115), ey - 0.03),
                 (X(0.125), ey - 0.012), (X(0.095), ey - 0.018), (X(0.05), ey - 0.033), (X(-0.03), ey - 0.027),
                 (X(-0.08), ey + 0.012)]), fill=LINE)
    # thin lower lid, outer two thirds only
    d.line(P([(X(0.0), ey + 0.027), (X(0.05), ey + 0.024), (X(0.078), ey + 0.016)]), fill=LINE, width=int(0.006 * N))
    # double-lid crease
    d.line(P([(X(-0.02), ey - 0.058), (X(0.05), ey - 0.062), (X(0.09), ey - 0.05)]), fill=SKIN_SH, width=int(0.006 * N))
    # brow: thin, straight, lower toward the nose (calm, serious)
    d.polygon(P([(X(-0.075), ey - 0.085), (X(0.0), ey - 0.112), (X(0.11), ey - 0.118), (X(0.115), ey - 0.108),
                 (X(0.0), ey - 0.098), (X(-0.07), ey - 0.074)]), fill=LINE)
# nose: a small shadow tick on one side + base line
d.polygon(P([(0.505, 0.62), (0.52, 0.665), (0.5, 0.672), (0.498, 0.664), (0.51, 0.66)]), fill=SKIN_SH)
d.line(P([(0.488, 0.676), (0.512, 0.676)]), fill=SKIN_SH, width=int(0.005 * N))
# mouth: short, slightly asymmetric line
d.line(P([(0.462, 0.742), (0.5, 0.745), (0.538, 0.739)]), fill=MOUTH, width=int(0.007 * N))
img = img.filter(ImageFilter.GaussianBlur(S * 0.4)).resize((512, 512), Image.LANCZOS)
img.save(sys.argv[1]); print("face", sys.argv[1])
