"""Compose the Krita frame-by-frame drawings (dessins_krita/punch_XXXX.png) into a reel:
 A) shot with camera (push-in, shake, impact frames, tracking) + sound
 B) line test: raw drawings at 24 fps with frame counter
 C) line test slowed x3 (anticipation -> hit -> knock back)
Nothing is redrawn here: every frame shown is the drawing Krita holds at that frame."""
import os, sys, wave, subprocess, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "reveil")); sys.path.insert(0, os.path.join(HERE, "..", "..", "jjk256"))
W, H = 1920, 1080
FONT = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
DR = [np.asarray(Image.open(os.path.join(HERE, "dessins_krita", f"punch_{i:04d}.png")).convert("RGB")).astype(np.float32) / 255 for i in range(61)]
LAY = Image.open(os.path.join(HERE, "..", "combat_stand", "production", "backgrounds", "layout_plaza_wide.png")).convert("RGB")
LAY = np.asarray(LAY).astype(np.float32) / 255; LAY = 1 - (1 - LAY) * .38
LAY = Image.fromarray((LAY * 255).astype(np.uint8))
HIT = (953, 316)

def ease(t): t = max(0, min(1, t)); return 3 * t * t - 2 * t ** 3
CAM = [(0, (800, 560, 1.18)), (8, (760, 540, 1.28)), (15, (700, 500, 1.5)), (17, (780, 450, 1.62)), (19, (900, 400, 1.85)),
       (22, (930, 430, 1.6)), (28, (980, 500, 1.35)), (38, (1010, 560, 1.18)), (50, (930, 560, 1.1)), (72, (900, 560, 1.08))]
def cam(f):
    for (f0, a), (f1, b) in zip(CAM, CAM[1:]):
        if f0 <= f <= f1:
            t = (f - f0) / (f1 - f0); t = t if f0 in (15, 17) else ease(t)   # whip on the strike
            return tuple(x + (y - x) * t for x, y in zip(a, b))
    return CAM[-1][1]

def view(img, cx, cy, z, rot=0.0):
    """crop the canvas around (cx,cy) at zoom z (camera) -> W x H"""
    w, h = W / z, H / z; cx = min(max(cx, w / 2), W - w / 2); cy = min(max(cy, h / 2), H - h / 2)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    a, b = c / z, s / z; d, e = -s / z, c / z
    x0 = cx - (a * W / 2 + b * H / 2); y0 = cy - (d * W / 2 + e * H / 2)
    return img.transform((W, H), Image.AFFINE, (a, b, x0, d, e, y0), Image.BICUBIC, fillcolor=(251, 250, 246))

def shot_frame(f):
    df = min(f, 60)
    cx, cy, z = cam(f)
    sx = sy = rot = 0.0
    if 19 <= f < 29:
        k = (29 - f) / 10; sx = math.sin(f * 2.7) * 22 * k; sy = math.cos(f * 3.9) * 16 * k; rot = math.sin(f * 1.7) * 1.6 * k
    bg = np.asarray(LAY.resize((W, H)).transform((W, H), Image.AFFINE, (1, 0, (cx - 900) * .35, 0, 1, (cy - 560) * .35), Image.BICUBIC, fillcolor=(251, 250, 246))).astype(np.float32) / 255
    comp = bg * DR[df]
    im = view(Image.fromarray((comp * 255).astype(np.uint8)), cx - sx, cy - sy, z, rot)
    a = np.asarray(im).astype(np.float32) / 255
    if f in (19, 21):                      # impact frames: negative
        a = 1 - a; a = np.clip(a * np.array([1.0, .92, .95]) * 1.1, 0, 1)
    elif f == 20:                          # red flash frame
        g = a.mean(2, keepdims=True); t = np.clip((g - .35) / .5, 0, 1); a = np.array([.08, .02, .04]) * (1 - t) + np.array([.86, .12, .12]) * t
    elif f == 22:
        a = np.clip(a * .8 + .2, 0, 1)
    v = np.linspace(-1, 1, W)[None, :] ** 2 + np.linspace(-1, 1, H)[:, None] ** 2
    a *= (1 - .18 * np.clip(v - .4, 0, 1))[..., None]
    out = Image.fromarray((a * 255).astype(np.uint8))
    d = ImageDraw.Draw(out)
    d.text((40, 30), "C-01  « Premier coup »   genga · Krita", font=ImageFont.truetype(FONT, 26), fill=(216, 53, 47) if f not in (19, 21) else (255, 255, 255))
    d.text((W - 170, 30), f"{df:04d}", font=ImageFont.truetype(FONT, 30), fill=(46, 43, 54) if f not in (19, 21) else (255, 255, 255))
    return out

def test_frame(df, label):
    im = Image.fromarray((DR[df] * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.rectangle((24, 20, W - 24, H - 20), outline=(216, 53, 47), width=3)
    d.text((48, 36), label, font=ImageFont.truetype(FONT, 28), fill=(216, 53, 47))
    d.text((W - 230, 36), f"frame {df:02d}", font=ImageFont.truetype(FONT, 30), fill=(46, 43, 54))
    new = df in (0,) or df % 2 == 0 or 16 <= df <= 28
    d.ellipse((W - 290, 38, W - 262, 66), fill=(74, 127, 224) if new else None, outline=(74, 127, 224), width=3)
    return im

def timeline():
    seq = [("A", f) for f in range(72)]
    seq += [("B", f) for f in range(61)] + [("B", 60)] * 12
    seq += [("C", f) for f in range(8, 40) for _ in range(3)]
    return seq

def render(i, item, d):
    k, f = item
    im = shot_frame(f) if k == "A" else test_frame(f, "LINE TEST — 24 i/s (dessins Krita bruts)" if k == "B" else "LINE TEST — ralenti x3")
    im.save(os.path.join(d, f"{i:05d}.png"))

def audio(path, seq):
    import run as R
    G = R.GEN; sr = R.SR; mix = np.zeros(int(sr * len(seq) / 24) + sr)
    cues = [(2, "tension", 14), (10, "whoosh", 8), (16, "whoosh", 6), (19, "impact_big", 12), (19, "knuckle", 6), (20, "boom_low", 24),
            (30, "skid", 14), (44, "land", 10), (46, "crumble", 20)]
    for f, kind, dur in cues:
        s = G[kind](dur); p = int(sr * f / 24); e = min(len(mix), p + len(s)); mix[p:e] += s[:e - p]
    for i, (k, f) in enumerate(seq):           # pencil-test: soft tick on each new drawing
        if k != "A" and (i == 0 or seq[i - 1] != (k, f)) and (f % 2 == 0 or 16 <= f <= 28):
            s = G["tick"](1) * .12; p = int(sr * i / 24); e = min(len(mix), p + len(s)); mix[p:e] += s[:e - p]
    mix = np.tanh(mix[:int(sr * len(seq) / 24)] * 1.2); mix /= (np.abs(mix).max() + 1e-6) / .88
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.stack([mix, mix], 1) * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    from multiprocessing import Pool
    seq = timeline(); d = os.path.join(HERE, "out", "frames"); os.makedirs(d, exist_ok=True)
    if len(sys.argv) > 1:
        for f in map(int, sys.argv[1:]): shot_frame(f).save(os.path.join(HERE, "out", f"test_{f}.png"))
        sys.exit()
    with Pool(4) as p: p.starmap(render, [(i, it, d) for i, it in enumerate(seq)])
    wav = os.path.join(HERE, "out", "audio.wav"); audio(wav, seq)
    mp4 = os.path.join(HERE, "out", "coup_frame_par_frame.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24", "-i", os.path.join(d, "%05d.png"), "-i", wav, "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "192k", "-shortest", mp4], check=True)
    print(mp4, len(seq), "frames")
