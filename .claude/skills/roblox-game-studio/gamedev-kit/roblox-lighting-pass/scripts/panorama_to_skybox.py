"""panorama_to_skybox.py - step 9: cut a 360 (equirectangular, 2:1) sky panorama into Roblox's 6 skybox faces.

  python panorama_to_skybox.py pano.png OUTDIR [--size 1024] [--yaw 0] [--prefix sky]
Writes <prefix>_bk/dn/ft/lf/rt/up.png (Roblox Sky: SkyboxBk, SkyboxDn, SkyboxFt, SkyboxLf, SkyboxRt, SkyboxUp).
--yaw turns the panorama (degrees) so its painted sun sits where Lighting's sun is (Lighting:GetSunDirection()).
Panorama: u = 0.5 looks -Z (north), turning right (+X, east) increases u; v = 0.5 is the horizon.
Face table = the one checked in Studio on 2026-11-06 with colour-coded debug faces:
Ft looks -Z, Bk +Z, Lf +X, Rt -X (image-up +Y); Up +Y with image-up +X; Dn -Y with image-up -Z;
right = look x image-up. Trap: an earlier version of this script had Lf/Rt swapped and Up turned 90 degrees
against that check. Dn's turn was never checked in Studio (a debug face with no direction content), so keep anything
far below the horizon one flat colour, or check Dn once before trusting it. Proof of the fix: on a synthetic compass
panorama this script's faces match another implementation of the same table within bilinear rounding.
Max 1024 px per face (Roblox texture cap).
"""
import os, sys
import numpy as np
from PIL import Image

src, out = sys.argv[1], sys.argv[2]
def opt(n, d): return type(d)(sys.argv[sys.argv.index(n) + 1]) if n in sys.argv else d
N, YAW, PRE = opt("--size", 1024), opt("--yaw", 0.0), opt("--prefix", "sky")
os.makedirs(out, exist_ok=True)
pano = np.array(Image.open(src).convert("RGB")).astype(float); H, W, _ = pano.shape
a = (np.arange(N) + 0.5) / N * 2 - 1
x, y = np.meshgrid(a, -a)          # x right, y up on the face
faces = {  # name: (forward, right, up) in Roblox world space; Studio-checked 2026-11-06 (Dn's turn unchecked), right = forward x up
    "ft": ((0, 0, -1), (1, 0, 0), (0, 1, 0)), "bk": ((0, 0, 1), (-1, 0, 0), (0, 1, 0)),
    "lf": ((1, 0, 0), (0, 0, 1), (0, 1, 0)), "rt": ((-1, 0, 0), (0, 0, -1), (0, 1, 0)),
    "up": ((0, 1, 0), (0, 0, -1), (1, 0, 0)), "dn": ((0, -1, 0), (1, 0, 0), (0, 0, -1)),
}
for _f, _r, _u in faces.values():   # guard: right must be forward x up (a hand edit that breaks it mirrors a face)
    assert tuple(np.cross(_f, _u)) == _r, (_f, _r, _u)
for name, (f, r, u) in faces.items():
    f, r, u = map(np.array, (f, r, u))
    d = f[None, None] + x[..., None] * r[None, None] + y[..., None] * u[None, None]
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    lon = np.arctan2(d[..., 0], -d[..., 2]) + np.radians(YAW)
    lat = np.arcsin(np.clip(d[..., 1], -1, 1))
    px = ((lon / (2 * np.pi) + 0.5) % 1) * W - 0.5; py = (0.5 - lat / np.pi) * H - 0.5
    x0 = np.floor(px).astype(int); y0 = np.clip(np.floor(py).astype(int), 0, H - 2); fx = px - x0; fy = py - y0
    x0 %= W; x1 = (x0 + 1) % W
    c = (pano[y0, x0] * ((1 - fx) * (1 - fy))[..., None] + pano[y0, x1] * (fx * (1 - fy))[..., None]
         + pano[y0 + 1, x0] * ((1 - fx) * fy)[..., None] + pano[y0 + 1, x1] * (fx * fy)[..., None])
    Image.fromarray(c.clip(0, 255).astype(np.uint8)).save(os.path.join(out, f"{PRE}_{name}.png"))
print(f"SKYBOX ok: 6 faces {N}px -> {out} (check seams in Studio before trusting the mapping)")
