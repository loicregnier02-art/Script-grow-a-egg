"""Composition genga (feuille) + final (cel, decor, effets) image par image.
Le decor est projete avec la MEME camera 3D que les personnages (perspective et parallaxe coherentes)."""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "afs"))
import rig, ink, fx  # noqa: E402

GROUND = -4.76
JP = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
PAPER = (251, 250, 246)


def _cam(c, W, H, k=1):
    return rig.Camera(yaw=c["yaw"], pitch=c["pitch"], scale=c["scale"] * k, center=(c["cx"] * k, c["cy"] * k))


class Persp:
    """camera perspective de decor : memes angles et meme echelle au centre que la camera orthographique."""
    def __init__(self, c, k, D=26.0):
        self.o = _cam(c, 0, 0, k); self.D = D
    def screen(self, p):
        q = self.o.cam(p); zc = self.D - q[2]
        if zc < 0.6:
            return None, None
        f = self.D / zc
        return np.array([self.o.c[0] + q[0] * self.o.s * f, self.o.c[1] - q[1] * self.o.s * f]), -zc


def backdrop(c, W, H, sky=("#2B1C3D", "#B0475A", "#F2A65A"), seed=4):
    """place italienne au crepuscule : ciel peint, facades (boites 3D lointaines), dalles en perspective."""
    k = 2
    cam = Persp(c, k)
    img = Image.new("RGB", (W * k, H * k))
    d = ImageDraw.Draw(img)
    # horizon = projection d'un point tres lointain du sol, devant la camera
    inv = cam.o.R.T
    fwd = inv @ np.array([0, 0, -1.0]); fwd[1] = 0; fwd /= (np.linalg.norm(fwd) + 1e-9)
    hp = cam.screen(fwd * 3000 + np.array([0, GROUND, 0]))[0]
    hy = hp[1] if hp is not None else -1e4
    top, mid, low = (np.array(ink.hexrgb(s)) * 255 for s in sky)
    for y in range(H * k):
        t = np.clip((y - (hy - 900 * k / 2)) / (900 * k / 2), 0, 1)
        col = top + (mid - top) * min(1, t * 1.3) if t < 0.77 else mid + (low - mid) * min(1, (t - 0.77) / 0.23)
        d.line([(0, y), (W * k, y)], fill=tuple(int(v) for v in np.clip(col, 0, 255)))
    # sol (pierre chaude)
    if hy < H * k:
        d.rectangle([0, int(max(0, hy)), W * k, H * k], fill=(120, 92, 96))
    rng = np.random.default_rng(seed)
    # facades : anneau de batiments autour de la place
    blds = []
    for i in range(28):
        a = i / 28 * 2 * math.pi + rng.uniform(-0.03, 0.03)
        r = rng.uniform(34, 40)
        wdt, dep, hgt = rng.uniform(6, 10), 6, rng.uniform(10, 22)
        blds.append((a, r, wdt, dep, hgt, i))
    def P(p):
        s, z = cam.screen(np.array(p, float)); return s, z
    def seg(a, b, n=60):
        pts = [cam.screen(np.array(a) + (np.array(b) - np.array(a)) * t)[0] for t in np.linspace(0, 1, n)]
        run = []
        for q in pts:
            if q is None:
                if len(run) > 1: d.line(run, fill=(98, 74, 82), width=k)
                run = []
            else:
                run.append(tuple(q))
        if len(run) > 1: d.line(run, fill=(98, 74, 82), width=k)
    faces = []
    for a, r, wdt, dep, hgt, i in blds:
        cxw, czw = math.cos(a) * r, math.sin(a) * r
        tx, tz = -math.sin(a), math.cos(a)          # tangente
        nx, nz = -math.cos(a), -math.sin(a)         # vers le centre
        base = [cxw - tx * wdt / 2, czw - tz * wdt / 2], [cxw + tx * wdt / 2, czw + tz * wdt / 2]
        pts3 = [(base[0][0], GROUND, base[0][1]), (base[1][0], GROUND, base[1][1]),
                (base[1][0], GROUND + hgt, base[1][1]), (base[0][0], GROUND + hgt, base[0][1])]
        sc = [P(p) for p in pts3]
        if any(s_ is None for s_, _ in sc):
            continue
        zs = [z for _, z in sc]
        # face visible si tournee vers la camera (normale vers la camera)
        ctr = np.array([cxw, GROUND + hgt / 2, czw])
        camp = inv @ np.array([0, 0, cam.D])
        if np.dot(camp - ctr, np.array([nx, 0, nz])) < 0:
            continue
        faces.append((float(np.mean(zs)), [tuple(s) for s, _ in sc], hgt, i, pts3))
    faces.sort(key=lambda x: x[0])
    for z, poly, hgt, i, pts3 in faces:
        if any(abs(v) > 1e5 for p in poly for v in p):
            continue
        tone = [(152, 96, 104), (176, 118, 96), (134, 102, 128), (190, 140, 108)][i % 4]
        d.polygon(poly, fill=tone, outline=(60, 34, 48))
        # fenetres (grille sur la facade)
        p0, p1, p2, p3 = [np.array(p, float) for p in pts3]
        for fy in np.arange(2.5, hgt - 1.5, 3.2):
            for fxp in np.linspace(0.2, 0.8, 3):
                q = [p0 + (p1 - p0) * (fxp - 0.06) + (p3 - p0) * (fy / hgt), p0 + (p1 - p0) * (fxp + 0.06) + (p3 - p0) * (fy / hgt),
                     p0 + (p1 - p0) * (fxp + 0.06) + (p3 - p0) * ((fy + 1.4) / hgt), p0 + (p1 - p0) * (fxp - 0.06) + (p3 - p0) * ((fy + 1.4) / hgt)]
                qq = [cam.screen(x)[0] for x in q]
                if any(x is None for x in qq): continue
                qs = [tuple(x) for x in qq]
                lit = rng.random() < 0.3
                d.polygon(qs, fill=(255, 214, 140) if lit else (70, 44, 66))
    # dalles : grille projetee sur le sol
    for gx in np.arange(-30, 31, 2.0):
        seg([gx, GROUND, -30.0], [gx, GROUND, 30.0])
    for gz in np.arange(-30, 31, 2.0):
        seg([-30.0, GROUND, gz], [30.0, GROUND, gz])
    img = img.filter(ImageFilter.GaussianBlur(1.2 * k)).resize((W, H), Image.LANCZOS)
    a = np.asarray(img).astype(np.float32) / 255
    # desaturer / assombrir un peu pour que les personnages ressortent
    g = a.mean(2, keepdims=True)
    a = (a * 0.75 + g * 0.25) * 0.86
    return np.concatenate([a, np.ones(a.shape[:2] + (1,), np.float32)], 2)


def load_cel(outdir, f, W, H):
    g = np.asarray(Image.open(os.path.join(outdir, "cels", f"{f:04d}_genga.png")).convert("RGBA")).astype(np.float32) / 255
    fl = np.asarray(Image.open(os.path.join(outdir, "cels", f"{f:04d}_final.png")).convert("RGBA")).astype(np.float32) / 255
    own = np.asarray(Image.open(os.path.join(outdir, "cels", f"{f:04d}_owner.png"))) // 60
    j2 = json.load(open(os.path.join(outdir, "cels", f"{f:04d}_j2d.json")))
    return dict(genga=g, final=fl, owner=own, j2=j2, mask=fl[..., 3] > 0.5)


def text_layer(W, H, items):
    """items = [(texte, (x, y), taille, couleur, contour, angle)]"""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for s, (x, y), size, col, outl, ang in items:
        f = ImageFont.truetype(JP, size)
        t = Image.new("RGBA", (size * len(s) + 40, size + 40), (0, 0, 0, 0))
        dd = ImageDraw.Draw(t)
        dd.text((20, 20), s, font=f, fill=col, stroke_width=max(2, size // 12), stroke_fill=outl)
        t = t.rotate(ang, expand=True, resample=Image.BICUBIC)
        im.alpha_composite(t, (int(x - t.width / 2), int(y - t.height / 2)))
    return np.asarray(im).astype(np.float32) / 255


def focus_lines(W, H, center, seed, strength=0.75, color=(1, 1, 1), inner=0.36):
    """lignes de concentration (shuchu-sen) dessinees en bord de cadre"""
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(seed)
    R = math.hypot(W, H)
    for i in range(90):
        a = rng.uniform(0, 2 * math.pi)
        r0 = R * rng.uniform(inner, inner + 0.2)
        w = rng.uniform(1.0, 4.5)
        p0 = (center[0] + math.cos(a) * r0, center[1] + math.sin(a) * r0)
        p1 = (center[0] + math.cos(a) * R, center[1] + math.sin(a) * R)
        pa = (center[0] + math.cos(a + w / R) * R, center[1] + math.sin(a + w / R) * R)
        d.polygon([p0, p1, pa], fill=int(255 * strength))
    lay = ink.new_layer(W, H)
    return ink.comp_over(lay, np.array(color, np.float32), np.asarray(im).astype(np.float32) / 255 * 0.9)


def compose_cut(name, outdir, cut, dmap, tasks, keys_only=False):
    W, H = cut.get("size", [1280, 720])
    fxl = cut.get("fx", [])
    if keys_only:
        fxl = [e for e in fxl if e["type"] not in ("afterimage", "speed", "dust")]
    tasks_by_f = {t["f"]: t for t in tasks}
    frames = range(cut["frames"]) if not keys_only else [t["f"] for t in tasks]
    shake = {}
    for e in fxl:
        if e["type"] == "shake":
            for k, o in enumerate(fx.shake_offsets(e["n"], e["amp"], seed=e.get("seed", 1))):
                shake[e["frame"] + k] = o
    keyset = {t["f"] for t in tasks if t["key"]}
    order = sorted({dmap[f] for f in range(cut["frames"])})
    celname = {d: f"{cut.get('cel_prefix', 'A')}{i + 1}" for i, d in enumerate(order)}
    cache = {}
    bgcache = {}
    for fno in frames:
        d = dmap[fno] if not keys_only else fno
        if d not in cache:
            cache.clear(); cache[d] = load_cel(outdir, d, W, H)
        C = cache[d]
        cam = tasks_by_f[d]["cam"]
        bkey = json.dumps(cam, sort_keys=True)
        if bkey not in bgcache:
            bgcache.clear(); bgcache[bkey] = backdrop(cam, W, H, sky=tuple(cut.get("sky", ("#2B1C3D", "#B0475A", "#F2A65A"))))
        img = bgcache[bkey].copy()
        genga = np.ones((H, W, 4), np.float32); genga[..., :3] = np.array(PAPER) / 255
        over_f, over_g, texts = [], [], []
        for e in fxl:
            t = e["type"]
            if t == "aura" and e["from"] <= fno <= e["to"]:
                m = C["owner"] == {"E": 1, "V": 2, "S": 3}[e["actor"]]
                if m.any():
                    img = ink.layer_over(img, fx.aura(m, e.get("color", "#5CFFB5"), e.get("strength", 1.0), fno // 2, seed=e.get("seed", 0)))
                    over_g.append(fx.aura(m, "#E0475A", e.get("strength", 1.0), fno // 2, seed=e.get("seed", 0), genga=True))
            elif t == "speed" and fno in e["frames"]:
                trail = []
                for back in range(e.get("trail", 4), -1, -1):
                    ff = max(0, fno - back)
                    dd = dmap[ff]
                    p = os.path.join(outdir, "cels", f"{dd:04d}_j2d.json")
                    if os.path.exists(p):
                        trail.append(json.load(open(p))[f"{e['actor']}_{e['joint']}"])
                if len(trail) > 1:
                    over_f.append(fx.speed_lines(W, H, trail, color=e.get("color", "#FFFFFF")))
                    over_g.append(fx.speed_lines(W, H, trail, genga=True))
            elif t == "dust" and e["frame"] <= fno < e["frame"] + e.get("frames", 16):
                src = load_cel(outdir, dmap[e["frame"]], W, H)["j2"] if dmap[e["frame"]] != d else C["j2"]
                org = src[f"{e['at'][0]}_{e['at'][1]}"]
                over_f.append(fx.dust(W, H, org, fno - e["frame"], e.get("count", 18), e.get("seed", 0)))
            elif t == "menacing" and e["from"] <= fno <= e["to"]:
                ph = (fno // 2) % 3
                for i, (x, y) in enumerate(e["pos"]):
                    texts.append(("ゴ", (x + (ph - 1) * 3, y - (ph * 4) - i * 2), e.get("size", 70) - i * 6, (126, 52, 160, 255), (255, 240, 250, 255), 8 - i * 3))
            elif t == "sfx" and e["from"] <= fno <= e["to"]:
                k = (fno - e["from"]) / max(1, e["to"] - e["from"])
                texts.append((e["text"], tuple(e["pos"]), int(e.get("size", 120) * (1.15 - 0.15 * k)), tuple(e.get("color", (255, 255, 255, 255))),
                              tuple(e.get("outline", (20, 10, 20, 255))), e.get("angle", -8)))
            elif t == "focus" and e["from"] <= fno <= e["to"]:
                over_f.append(focus_lines(W, H, e.get("center", [W / 2, H / 2]), seed=fno // 2, color=e.get("color", (1, 1, 1))))
        # images remanentes (rafale) : dessins precedents du Stand en transparence, sous le dessin courant
        for e in fxl:
            if e["type"] == "afterimage" and e["from"] <= fno <= e["to"]:
                oid = {"E": 1, "V": 2, "S": 3}[e["actor"]]
                prevs = [dd for dd in order if dd < d][-e.get("count", 2):]
                for k, dd in enumerate(reversed(prevs)):
                    P = load_cel(outdir, dd, W, H)
                    mm = (P["owner"] == oid).astype(np.float32) * (0.5 / (k + 1))
                    lay = P["final"].copy(); lay[..., 3] = lay[..., 3] * mm
                    img = ink.layer_over(img, lay)
        # ombre portee douce au sol + personnage
        m = C["mask"].astype(np.float32)
        sh = ink.blur(np.clip(ink.shift(m, 16, 12, fill=0), 0, 1), 8) * 0.32
        ink.comp_over(img, ink.hexrgb("#1E1A22"), sh * (1 - m))
        img = ink.layer_over(img, C["final"])
        for lay in over_f:
            img = ink.layer_over(img, lay)
        if texts:
            img = ink.layer_over(img, text_layer(W, H, texts))
        for e in fxl:
            if e["type"] == "impact" and fno in e["frames"]:
                org = C["j2"].get(f"{e['at'][0]}_{e['at'][1]}", [W / 2, H / 2])
                img = fx.impact_frame(img, C["mask"].astype(np.float32), org, e.get("accent", "#E8452F"), seed=fno)
            if e["type"] == "flash" and fno in e["frames"]:
                img[..., :3] = img[..., :3] * 0.35 + 0.65
        if fno in shake:
            dx, dy = shake[fno]
            img = fx.translate(img, int(dx), int(dy))
        # --- genga
        genga = ink.layer_over(genga, C["genga"])
        for lay in over_g:
            genga = ink.layer_over(genga, lay)
        gimg = ink.to_image(genga)
        ink.cel_number(gimg, (W - 150, 26), celname[d], 30, key=d in keyset)
        if d == order[-1]:
            ink.hand_text(gimg, (W - 110, H - 60), "END", 26)
        ink.hand_text(gimg, (24, 18), cut.get("cut", name), 22)
        gimg.convert("RGB").save(os.path.join(outdir, "genga", f"{fno:04d}.png"))
        ink.to_image(img).convert("RGB").save(os.path.join(outdir, "final", f"{fno:04d}.png"))
    print("compose", name, len(list(frames)), "images")
