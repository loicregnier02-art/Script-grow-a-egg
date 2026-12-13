"""Post-traitement de la cinématique ARISE v10 (remplace le compositeur Blender, dont l'API a changé en 5.x).
  python3 post.py FRAMES_IN FRAMES_OUT
Lit FRAMES_IN/markers.json (écrit par arise.py). Par image :
- étalonnage : saturation et exposition qui baissent pendant l'aspiration (froid, tendu), chute au flash SOMBRE de
  l'arise, puis remontée (la salle reprend ses couleurs : pas de lavis violet permanent, lighting-look.md) ;
- impact frames à l'arise : 1 image silhouettes noires sur violet pâle, 1 image inversée (cinematics.md : un accent
  de quelques images, pas un flash blanc long) ;
- bloom léger sur les hautes lumières (yeux, fenêtres, braises), vignette douce.
"""
import sys, os, json
import numpy as np
from PIL import Image, ImageFilter

src, dst = sys.argv[1], sys.argv[2]; os.makedirs(dst, exist_ok=True)
mk = json.load(open(os.path.join(src, 'markers.json')))
fG, fA, fE, F1 = mk['Gather'], mk['Arise'], mk['EyesGlow'], mk['frames']
SAT = [(1, 1.0), (fG - 2, 1.0), (fG + 8, .72), (fA - 1, .62), (fA, .35), (fA + 3, .5), (fA + 10, .7), (fA + 19, .92), (F1, .95)]
EXP = [(1, 0), (fG - 2, 0), (fG + 8, -.2), (fA - 1, -.3), (fA, -1.4), (fA + 3, -.8), (fA + 10, -.35), (fA + 19, -.08), (F1, -.05)]
def curve(K, f): return float(np.interp(f, [k[0] for k in K], [k[1] for k in K]))
def lin(c): return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)

names = sorted(n for n in os.listdir(src) if n.startswith('f_') and n.endswith('.png'))
vig = None
for n in names:
    f = int(n[2:6]); im = Image.open(os.path.join(src, n)).convert('RGB'); a = np.asarray(im, np.float32) / 255
    h, w, _ = a.shape
    if vig is None:
        yy, xx = np.mgrid[0:h, 0:w]; r = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2))
        vig = (1 - .28 * np.clip(r - .55, 0, 1) ** 1.5)[..., None]
    L = lin(a) * 2 ** curve(EXP, f)
    Y = (L * [.2126, .7152, .0722]).sum(-1, keepdims=True); L = Y + (L - Y) * curve(SAT, f)
    o = srgb(L)
    # bloom : passe des hautes lumières, flou large, ajout doux
    hi = np.clip((o - .72) / .28, 0, 1); hi = (hi * o * 255).astype(np.uint8)
    small = Image.fromarray(hi).resize((w // 4, h // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6))
    bl = np.asarray(small.resize((w, h), Image.BILINEAR), np.float32) / 255
    o = 1 - (1 - o) * (1 - .55 * bl)
    o = o * vig
    if f in (fA, fA + 1):                                    # impact frames (silhouettes)
        lum = (o * [.299, .587, .114]).sum(-1)
        dark = lum < .26
        pale, ink = np.array([.84, .80, 1.0]), np.array([.03, .02, .05])
        o = np.where(dark[..., None], ink, pale) if f == fA else np.where(dark[..., None], pale, ink)
    Image.fromarray((np.clip(o, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(dst, n))
print('post', len(names), 'images ->', dst)
