# Hand-painted face decal for the swordswoman (v10), from the character photo: large calm eyes with violet irises,
# a heavy upper lash line with a flick at the outer corner and two small lash points, one bright cel highlight,
# thin soft brows (blonde-brown), tiny nose shadow, small closed mouth with a light pink tint.
# Transparent PNG; the build maps it on a thin shell in front of the R6 head (U = -62..+62 deg around the head,
# V = z 2.0..3.0). Eyes sit just under the middle (head z ~2.44). Started from the mage's paint_face.py.
# Usage: python3 paint_face.py OUT.png
import sys
from PIL import Image, ImageDraw, ImageFilter

S = 4; N = 512 * S                                   # paint big, downsample (smooth anti-aliased cel edges)
img = Image.new("RGBA", (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
LINE = (40, 22, 30, 255); IRIS = (128, 84, 178, 255); IRIS_D = (62, 34, 96, 255); IRIS_L = (182, 150, 222, 255)
WHITE = (252, 250, 252, 255); SKIN_SH = (232, 176, 156, 255); MOUTH = (196, 104, 106, 255); BROW = (150, 108, 62, 255)
HI = (255, 255, 255, 255); BLUSH = (246, 170, 160, 90)
def P(pts): return [(x * N, y * N) for x, y in pts]

for side in (-1, 1):                                  # side -1 = screen-left eye (her right)
    cx = 0.5 + side * 0.15; ey = 0.585                # image y grows downward; V up => y = 1 - v
    def X(dx): return cx + side * dx                  # dx > 0 = toward the outer corner
    eye = [(X(-0.075), ey + 0.012), (X(-0.03), ey - 0.042), (X(0.04), ey - 0.05), (X(0.088), ey - 0.03),
           (X(0.075), ey + 0.02), (X(0.0), ey + 0.034)]
    d.polygon(P(eye), fill=WHITE)
    # iris: tall oval, darker top half (lid shadow), lighter lower rim, pupil, two highlights
    ix = X(0.008); d.ellipse(P([(ix - 0.04, ey - 0.056), (ix + 0.04, ey + 0.036)]), fill=IRIS)
    d.ellipse(P([(ix - 0.03, ey - 0.0), (ix + 0.03, ey + 0.032)]), fill=IRIS_L)
    d.ellipse(P([(ix - 0.036, ey - 0.054), (ix + 0.036, ey - 0.012)]), fill=IRIS_D)
    d.ellipse(P([(ix - 0.016, ey - 0.03), (ix + 0.016, ey + 0.006)]), fill=(36, 16, 52, 255))
    d.ellipse(P([(ix - 0.026 - side * 0.004, ey - 0.042), (ix - 0.006 - side * 0.004, ey - 0.02)]), fill=HI)
    d.ellipse(P([(ix + 0.012, ey + 0.012), (ix + 0.022, ey + 0.022)]), fill=HI)
    # clip the iris outside the almond
    mask_top = P([(X(-0.12), ey - 0.12), (X(0.14), ey - 0.12), (X(0.14), ey - 0.03), (X(0.088), ey - 0.03),
                  (X(0.04), ey - 0.05), (X(-0.03), ey - 0.042), (X(-0.075), ey + 0.012), (X(-0.12), ey + 0.012)])
    mask_bot = P([(X(-0.12), ey + 0.012), (X(-0.075), ey + 0.012), (X(0.0), ey + 0.034), (X(0.075), ey + 0.02),
                  (X(0.14), ey + 0.02), (X(0.14), ey + 0.09), (X(-0.12), ey + 0.09)])
    d.polygon(mask_top, fill=(0, 0, 0, 0)); d.polygon(mask_bot, fill=(0, 0, 0, 0))
    # heavy upper lash line, thick at the outer corner, flick + two lash points
    d.polygon(P([(X(-0.082), ey + 0.014), (X(-0.035), ey - 0.05), (X(0.04), ey - 0.062), (X(0.1), ey - 0.044),
                 (X(0.128), ey - 0.03), (X(0.118), ey - 0.02), (X(0.088), ey - 0.026), (X(0.04), ey - 0.046),
                 (X(-0.03), ey - 0.04), (X(-0.072), ey + 0.012)]), fill=LINE)
    for bx, by, tx, ty in ((0.075, -0.045, 0.1, -0.068), (0.098, -0.036, 0.124, -0.052)):
        d.polygon(P([(X(bx - 0.008), ey + by), (X(tx), ey + ty), (X(bx + 0.008), ey + by + 0.004)]), fill=LINE)
    # thin lower lash, outer half, + a tiny lower lash point
    d.line(P([(X(0.01), ey + 0.035), (X(0.05), ey + 0.031), (X(0.078), ey + 0.02)]), fill=LINE, width=int(0.005 * N))
    # lid crease
    d.line(P([(X(-0.02), ey - 0.07), (X(0.04), ey - 0.078), (X(0.085), ey - 0.064)]), fill=SKIN_SH, width=int(0.005 * N))
    # brow: thin, soft arch, light blonde-brown
    d.polygon(P([(X(-0.06), ey - 0.105), (X(0.02), ey - 0.128), (X(0.1), ey - 0.12), (X(0.104), ey - 0.112),
                 (X(0.02), ey - 0.118), (X(-0.056), ey - 0.096)]), fill=BROW)
    # light blush under the eye
    bx0, bx1 = sorted((X(0.0), X(0.09))); d.ellipse(P([(bx0, ey + 0.06), (bx1, ey + 0.085)]), fill=BLUSH)
# nose: small shadow tick
d.polygon(P([(0.505, 0.65), (0.516, 0.682), (0.5, 0.688), (0.498, 0.682), (0.508, 0.678)]), fill=SKIN_SH)
# mouth: small, closed, soft pink with a darker centre line
d.line(P([(0.474, 0.752), (0.5, 0.756), (0.526, 0.751)]), fill=MOUTH, width=int(0.007 * N))
d.line(P([(0.488, 0.765), (0.512, 0.765)]), fill=(236, 170, 160, 200), width=int(0.004 * N))
img = img.filter(ImageFilter.GaussianBlur(S * 0.4)).resize((512, 512), Image.LANCZOS)
img.save(sys.argv[1]); print("face", sys.argv[1])
