"""Genga reel for « Premier coup » — plays the Krita key drawings with their timing,
like an animator's key-animation check (pencil keys, blue/red pencil, key numbers).
Draws no character: only paper, annotations, camera moves and sound."""
import os, sys, wave, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "reveil"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "jjk256"))

# key, hold (frames @24), camera zoom start->end, shake px, sound
TIMING = [("B1", 18, (1.00, 1.04), 0, None), ("B2", 14, (1.06, 1.12), 3, "sting"),
          ("A1", 14, (1.00, 1.00), 0, None), ("A2", 12, (1.00, 1.03), 0, "whoosh"),
          ("A3", 3, (1.04, 1.08), 4, None), ("A4", 8, (1.12, 1.08), 16, "impact_big"),
          ("A5", 6, (1.06, 1.02), 6, "whoosh"), ("A6", 24, (1.00, 1.00), 0, "crumble")]
W, H = 1920, 1080
F = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"

def frames():
    out, rng, n = [], np.random.default_rng(3), 0
    for key, hold, (z0, z1), shake, _ in TIMING:
        img = Image.open(os.path.join(HERE, "keys", f"genga_{key}.png")).convert("RGB")
        for i in range(hold):
            t = i / max(1, hold - 1)
            z = z0 + (z1 - z0) * t
            sx, sy = (rng.uniform(-shake, shake) * (1 - t), rng.uniform(-shake, shake) * (1 - t)) if shake else (0, 0)
            w, h = int(W / z), int(H / z)
            x0, y0 = int((W - w) / 2 + sx), int((H - h) / 2 + sy)
            fr = img.crop((x0, y0, x0 + w, y0 + h)).resize((W, H), Image.LANCZOS)
            d = ImageDraw.Draw(fr)
            d.rectangle((60, 40, W - 60, H - 40), outline=(216, 53, 47), width=3)          # frame line (red pencil)
            d.ellipse((W - 230, 60, W - 90, 200), outline=(46, 43, 54), width=4)          # key number
            d.text((W - 160, 130), key, fill=(46, 43, 54), font=ImageFont.truetype(F, 64), anchor="mm")
            d.text((90, 70), "C-001  « Premier coup »  原画", fill=(46, 43, 54), font=ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 34))
            d.text((90, H - 100), f"{key}  ({hold}f)   frame {n + 1:03d}", fill=(74, 127, 224), font=ImageFont.truetype(F, 30))
            out.append(fr); n += 1
    return out

def audio(path, total):
    import run as R
    sr = R.SR
    mix = np.zeros(int(sr * total / 24) + sr)
    t = 0
    for key, hold, _, _, snd in TIMING:
        if snd:
            s = R.GEN[snd](10)
            p = int(sr * t / 24); mix[p:p + len(s)] += s[:len(mix) - p]
        t += hold
    mix = np.tanh(mix[:int(sr * total / 24)] * 1.2); mix /= (np.abs(mix).max() + 1e-6) / .85
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.stack([mix, mix], 1) * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    fr = frames()
    d = os.path.join(HERE, "out", "frames"); os.makedirs(d, exist_ok=True)
    for i, f in enumerate(fr):
        f.save(os.path.join(d, f"{i:05d}.png"))
    audio(os.path.join(HERE, "out", "audio.wav"), len(fr))
    mp4 = os.path.join(HERE, "out", "genga_premier_coup.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24", "-i", os.path.join(d, "%05d.png"), "-i",
                    os.path.join(HERE, "out", "audio.wav"), "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    "-shortest", "-movflags", "+faststart", mp4], check=True)
    # key sheet (planche des clés)
    keys = [k for k, *_ in TIMING]
    sheet = Image.new("RGB", (1920, 540 * 2), "white")
    for i, k in enumerate(keys):
        im = Image.open(os.path.join(HERE, "keys", f"genga_{k}.png")).convert("RGB").resize((480, 270))
        sheet.paste(im, ((i % 4) * 480, (i // 4) * 270 * 2 // 2 + (i // 4) * 0))
        ImageDraw.Draw(sheet).text(((i % 4) * 480 + 20, (i // 4) * 270 + 10), k, fill=(216, 53, 47), font=ImageFont.truetype(F, 40))
    sheet.crop((0, 0, 1920, 540)).save(os.path.join(HERE, "out", "planche_cles.jpg"), quality=90)
    print("VIDEO", mp4, len(fr), "frames")
