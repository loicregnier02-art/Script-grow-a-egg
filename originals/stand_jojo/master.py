"""Montage : enchaine les plans, ajoute le son, sort la video finale 16:9 et la video genga/final (format du skill)."""
import os, shutil, subprocess, sys, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "reveil")); sys.path.insert(0, os.path.join(HERE, "..", "..", "jjk256"))
CUTS = [("C01", 48), ("C02", 60), ("C03", 48), ("C04", 40)]
OUT = os.path.join(HERE, "13_EXPORT")


def gather():
    seq = os.path.join(OUT, "seq")
    shutil.rmtree(seq, ignore_errors=True)
    for sub in ("genga", "final"):
        os.makedirs(os.path.join(seq, sub))
    k = 0
    for name, n in CUTS:
        for f in range(n):
            for sub in ("genga", "final"):
                os.link(os.path.join(HERE, "cuts", name, sub, f"{f:04d}.png"), os.path.join(seq, sub, f"{k:05d}.png"))
            k += 1
    return seq, k


def audio(path, total):
    import run as R
    G, sr = R.GEN, R.SR
    mix = np.zeros(int(sr * total / 24) + sr)
    off = {n: sum(c[1] for c in CUTS[:i]) for i, (n, _) in enumerate(CUTS)}
    cues = [("C01", 0, "drone", 48), ("C01", 10, "sting", 1), ("C01", 12, "tension", 30), ("C01", 22, "dododo", 26),
            ("C02", 0, "drone", 40), ("C02", 8, "whoosh", 6)]
    cues += [("C02", f, "knuckle", 4) for f in range(15, 36, 2)]
    cues += [("C02", f, "whoosh", 3) for f in range(16, 36, 4)]
    cues += [("C02", 38, "whoosh", 8), ("C02", 44, "impact_big", 14), ("C02", 44, "boom_low", 24), ("C02", 46, "knuckle", 6),
             ("C03", 0, "whoosh", 10), ("C03", 18, "land", 12), ("C03", 18, "crumble", 20), ("C03", 26, "skid", 14),
             ("C04", 0, "drone", 40), ("C04", 14, "whoosh", 8), ("C04", 18, "sting", 1)]
    for cut, f, kind, dur in cues:
        s = G[kind](dur)
        p = int(sr * (off[cut] + f) / 24); e = min(len(mix), p + len(s)); mix[p:e] += s[:e - p]
    mix = np.tanh(mix[:int(sr * total / 24)] * 1.2); mix /= (np.abs(mix).max() + 1e-6) / 0.88
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.stack([mix, mix], 1) * 32767).astype(np.int16).tobytes())


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    seq, total = gather()
    wav = os.path.join(OUT, "son.wav"); audio(wav, total)
    final = os.path.join(OUT, "combat_de_stands_final.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "24", "-i", os.path.join(seq, "final", "%05d.png"), "-i", wav,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "192k", "-shortest", final], check=True)
    cmp_silent = os.path.join(OUT, "_cmp.mp4")
    subprocess.run([sys.executable, os.path.join(HERE, "afs", "compare.py"), seq, cmp_silent, "--layout", "stack", "--loops", "1", "--hold-end", "0"], check=True)
    cmp = os.path.join(OUT, "combat_de_stands_genga_vs_final.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", cmp_silent, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", cmp], check=True)
    os.remove(cmp_silent)
    print(final, cmp, total, "images")
