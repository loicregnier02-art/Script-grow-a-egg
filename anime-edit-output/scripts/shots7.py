"""Découpe une vidéo source en plans (coupes détectées) et fait une planche : une vignette par plan.

  python3 shots7.py video.mp4 --out DIR
-> DIR/shots.json  [{i, s, e, motion, sharp, text}]  et DIR/shots_XX.png (vignettes numérotées)
"""
import argparse, json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '.claude', 'skills', 'alight-motion-edit', 'scripts'))
import quality  # noqa: E402

FPS = 10


def frames(path, w, h, fps=FPS):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf', f'fps={fps},scale={w}:{h}', '-f', 'rawvideo',
                          '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    n = len(raw) // (w * h * 3)
    return np.frombuffer(raw[:n * w * h * 3], np.uint8).reshape(n, h, w, 3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video'); ap.add_argument('--out', required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    pr = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                         '-of', 'csv=p=0', a.video], capture_output=True, text=True).stdout.split(',')
    W0, H0 = int(pr[0]), int(pr[1])
    tw = 240; th = int(round(tw * H0 / W0 / 2) * 2)
    fr = frames(a.video, tw, th)
    g = fr.astype(np.float32).mean(axis=3)
    small = g[:, ::4, ::4]
    d = np.r_[0, np.abs(np.diff(small, axis=0)).mean(axis=(1, 2))]
    hist = [np.histogram(x, 16, (0, 256))[0] / x.size for x in small]
    hd = np.r_[0, [np.abs(hist[i] - hist[i - 1]).sum() for i in range(1, len(hist))]]
    med = np.median(d) + 1e-6
    cut = [0]
    for i in range(1, len(d)):
        if (d[i] > max(4 * med, 18) and hd[i] > 0.25) or hd[i] > 0.6:
            if i - cut[-1] >= 3:
                cut.append(i)
    cut.append(len(d))
    shots = []
    for k in range(len(cut) - 1):
        s, e = cut[k], cut[k + 1]
        if e - s < 3:
            continue
        seg = g[s:e]
        sharp = float(np.mean([np.abs(np.diff(x, axis=1)).mean() for x in seg]))
        mot = float(d[s + 1:e].mean()) if e - s > 1 else 0.0
        mid = fr[(s + e) // 2]
        txt = float(quality.text_score(mid))
        luma = float(seg.mean())
        shots.append(dict(i=len(shots), s=round(s / FPS, 2), e=round(e / FPS, 2), motion=round(mot, 2),
                          sharp=round(sharp, 2), text=round(txt, 2), luma=round(luma, 1), mid=(s + e) // 2))
    json.dump(shots, open(os.path.join(a.out, 'shots.json'), 'w'), indent=1)
    cols, per = 6, 36
    for p in range(0, len(shots), per):
        chunk = shots[p:p + per]
        rows = (len(chunk) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * tw, rows * (th + 16)), (20, 20, 20))
        dr = ImageDraw.Draw(sheet)
        for j, sh in enumerate(chunk):
            x, y = (j % cols) * tw, (j // cols) * (th + 16)
            sheet.paste(Image.fromarray(fr[sh['mid']]), (x, y + 16))
            dr.text((x + 3, y + 2), f"#{sh['i']} {sh['s']:.1f}-{sh['e']:.1f} m{sh['motion']:.0f}"
                    + (' TXT' if sh['text'] >= 1 else ''), fill=(255, 255, 0))
        sheet.save(os.path.join(a.out, f'shots_{p // per:02d}.png'))
    print(a.video, len(shots), 'plans')


if __name__ == '__main__':
    main()
