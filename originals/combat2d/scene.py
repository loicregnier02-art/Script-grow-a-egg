"""Combat de Stands 2D - chaque image est un dessin complet refait a partir des poses cles (interpolees),
camera = cadrage recalcule (le dessin est refait a la bonne taille, pas agrandi)."""
import math, os, sys, copy, subprocess, wave
import numpy as np
import skia
from pen import Pen, C
from char2d import draw_character, V

FW, FH = 1920, 1080
HERE = os.path.dirname(os.path.abspath(__file__))
JP = skia.Typeface.MakeFromFile("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc")


def ease(t, k="io"):
    t = min(1.0, max(0.0, t))
    return {"io": t * t * (3 - 2 * t), "out": 1 - (1 - t) ** 3, "in": t ** 3, "lin": t, "snap": 1 - (1 - t) ** 6, "hold": 0.0, "in3": t ** 4, "out3": 1 - (1 - t) ** 4}[k]


def blend(a, b, t):
    if isinstance(a, dict) or isinstance(b, dict):
        a, b = a or {}, b or {}
        return {k: blend(a.get(k, b.get(k)), b.get(k, a.get(k)), t) for k in set(a) | set(b)}
    if isinstance(a, (tuple, list)):
        return tuple(x + (y - x) * t for x, y in zip(a, b))
    if isinstance(a, bool) or isinstance(b, bool) or isinstance(a, str):
        return b if t >= 0.5 else a
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a + (b - a) * t
    return b if t >= 0.5 else a


def at(keys, f):
    if f <= keys[0][0]:
        return copy.deepcopy(keys[0][1])
    for (f0, p0, e), (f1, p1, _) in zip(keys, keys[1:]):
        if f0 <= f <= f1:
            return blend(p0, p1, ease((f - f0) / max(1, f1 - f0), e))
    return copy.deepcopy(keys[-1][1])


# ------------------------------------------------------------------ decor 2D peint (crepuscule, place, dalles)
def background(cv, cam, f, palette):
    z, cx, cy = cam["z"], cam["cx"], cam["cy"]
    top, mid, low = palette
    cv.drawRect(skia.Rect(0, 0, FW, FH), skia.Paint(Shader=skia.GradientShader.MakeLinear(
        [(0, 0), (0, FH)], [C(top), C(mid), C(low)], [0, 0.55, 1.0])))
    def W2S(x, y, par=1.0):
        return ((x - cx) * z * par + FW / 2, (y - cy) * z * par + FH / 2)
    # silhouettes de batiments (parallaxe)
    rng = np.random.default_rng(3)
    for layer, (par, col) in enumerate(((0.45, "#3A2348"), (0.7, "#2A1838"))):
        x = -800
        while x < 2800:
            w = rng.uniform(120, 260); hgt = rng.uniform(220, 520) * (1 + layer * 0.3)
            x0, y0 = W2S(x, 900 - hgt, par); x1, y1 = W2S(x + w, 900, par)
            cv.drawRect(skia.Rect(x0, y0, x1, FH), skia.Paint(Color=C(col)))
            for wy in np.arange(900 - hgt + 30, 880, 60):
                for wx in np.arange(x + 20, x + w - 30, 46):
                    if rng.random() < 0.35:
                        a, b = W2S(wx, wy, par); c_, d = W2S(wx + 18, wy + 26, par)
                        cv.drawRect(skia.Rect(a, b, c_, d), skia.Paint(Color=C("#F2B860", 0.85)))
            x += w + rng.uniform(10, 60)
    gx0, gy0 = W2S(-2000, 900)
    cv.drawRect(skia.Rect(0, gy0, FW, FH), skia.Paint(Color=C("#4A3040")))
    for k in range(-40, 41):
        a = W2S(k * 120, 900); b = W2S(k * 120 * 2.2, 1400)
        cv.drawLine(a[0], a[1], b[0], b[1], skia.Paint(AntiAlias=True, Color=C("#3A2232"), StrokeWidth=2 * z))
    for yy in (930, 980, 1060, 1180):
        a = W2S(-3000, yy); b = W2S(3000, yy)
        cv.drawLine(a[0], a[1], b[0], b[1], skia.Paint(AntiAlias=True, Color=C("#3A2232"), StrokeWidth=2 * z))


def to_screen(P, cam, h):
    z = cam["z"]
    Q = dict(P)
    Q["x"] = (P["x"] - cam["cx"]) * z + FW / 2
    Q["y"] = (P["y"] - cam["cy"]) * z + FH / 2
    return Q, h * z


def actor_surface(who, P, h, cam, lineart=False):
    p = Pen(FW, FH, lineart=lineart)
    p.cv.clear(skia.ColorTRANSPARENT)
    Q, hs = to_screen(P, cam, h)
    J = draw_character(p, Q, hs, who)
    return p.surf.makeImageSnapshot(), J


def glow(cv, img, color, radius, alpha=1.0):
    pt = skia.Paint(ImageFilter=skia.ImageFilters.Blur(radius, radius),
                    ColorFilter=skia.ColorFilters.Blend(C(color, alpha), skia.BlendMode.kSrcIn))
    cv.drawImage(img, 0, 0, skia.SamplingOptions(), pt)


def fade_legs(img, J):
    """Stand : le bas du corps s'efface (il flotte)"""
    s = skia.Surface(FW, FH); c = s.getCanvas(); c.clear(skia.ColorTRANSPARENT)
    c.drawImage(img, 0, 0)
    y0 = J["pel"][1]; y1 = y0 + (J["aN"][1] - y0) * 0.9
    c.drawRect(skia.Rect(0, 0, FW, FH), skia.Paint(BlendMode=skia.BlendMode.kDstIn, Shader=skia.GradientShader.MakeLinear(
        [(0, y0), (0, y1)], [C("#000000", 1.0), C("#000000", 0.0)])))
    return s.makeImageSnapshot()


def text(cv, s, x, y, size, fill, outline, rot=0):
    cv.save(); cv.translate(x, y); cv.rotate(rot)
    fnt = skia.Font(JP, size)
    cv.drawString(s, 0, 0, fnt, skia.Paint(AntiAlias=True, Color=C(outline), Style=skia.Paint.kStroke_Style, StrokeWidth=size / 6))
    cv.drawString(s, 0, 0, fnt, skia.Paint(AntiAlias=True, Color=C(fill)))
    cv.restore()


def speed_lines(cv, center, f, color="#FFFFFF", n=70, inner=0.35, alpha=0.85):
    rng = np.random.default_rng(f // 2)
    R = math.hypot(FW, FH)
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi); r0 = R * rng.uniform(inner, inner + 0.2); w = rng.uniform(2, 6)
        p = skia.Path()
        p.moveTo(center[0] + math.cos(a) * r0, center[1] + math.sin(a) * r0)
        p.lineTo(center[0] + math.cos(a + w / R) * R, center[1] + math.sin(a + w / R) * R)
        p.lineTo(center[0] + math.cos(a - w / R) * R, center[1] + math.sin(a - w / R) * R); p.close()
        cv.drawPath(p, skia.Paint(AntiAlias=True, Color=C(color, alpha)))


def spark(cv, c, r, f, color="#FFF6C8"):
    rng = np.random.default_rng(f)
    for i in range(14):
        a = rng.uniform(0, 2 * math.pi); L = r * rng.uniform(0.6, 1.4)
        p = skia.Path(); p.moveTo(c[0], c[1])
        p.lineTo(c[0] + math.cos(a + 0.08) * L * 0.3, c[1] + math.sin(a + 0.08) * L * 0.3)
        p.lineTo(c[0] + math.cos(a) * L, c[1] + math.sin(a) * L)
        p.lineTo(c[0] + math.cos(a - 0.08) * L * 0.3, c[1] + math.sin(a - 0.08) * L * 0.3); p.close()
        cv.drawPath(p, skia.Paint(AntiAlias=True, Color=C(color)))
    cv.drawCircle(c[0], c[1], r * 0.28, skia.Paint(AntiAlias=True, Color=C("#FFFFFF")))


def impact_frame(img_arr, accent, center, f):
    """image d'impact : silhouettes claires sur fond noir a rayons de couleur (bichromie)"""
    a = img_arr.astype(np.float32) / 255
    lum = a[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32)
    out = np.zeros_like(a); out[..., 3] = 1
    yy, xx = np.mgrid[0:FH, 0:FW]
    ang = np.arctan2(yy - center[1], xx - center[0])
    rng = np.random.default_rng(f)
    ray = (np.sin(ang * 22 + rng.uniform(0, 6)) * np.sin(ang * 9 + 1.3)) > 0.3
    acc = np.array([int(accent[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
    out[..., :3] = np.where(ray[..., None], acc, np.array([0.06, 0.04, 0.06]))
    return out, lum


def render_cut(cut, outdir, start_index):
    os.makedirs(outdir, exist_ok=True)
    ghosts = {}
    n = cut["frames"]
    for f in range(n):
        d = f if any(a <= f <= b for a, b in cut.get("ones", [])) else f - f % 2
        cam = at(cut["camera"], d)
        surf = skia.Surface(FW, FH); cv = surf.getCanvas()
        background(cv, cam, d, cut.get("sky", ("#1C1030", "#7A3060", "#E8904E")))
        if cut.get("lines") and cut["lines"][0] <= d <= cut["lines"][1]:
            speed_lines(cv, (FW / 2, FH / 2), d, alpha=0.35)
        layers = []
        for name, (who, keys, depth) in cut["actors"].items():
            P = at(keys, d)
            if P.get("hide"):
                continue
            img, J = actor_surface(who, P, cut["h"], cam)
            layers.append((P.get("depth", depth), name, who, img, J, P))
        layers.sort(key=lambda x: x[0])
        joints = {}
        for _, name, who, img, J, P in layers:
            joints[name] = J
            if who.startswith("stand"):
                img = fade_legs(img, J)
                col = "#7CFFD8" if who == "stand_n" else "#FF9AE6"
                glow(cv, img, col, 14 * cam["z"], 0.9)
                for k, g in enumerate(ghosts.get(name, [])[-2:][::-1]):   # images remanentes (dessins precedents)
                    if cut.get("ghost") and cut["ghost"][0] <= d <= cut["ghost"][1]:
                        cv.drawImage(g, 0, 0, skia.SamplingOptions(), skia.Paint(Alpha=int(110 / (k + 1))))
                ghosts.setdefault(name, []).append(img)
            cv.drawImage(img, 0, 0)
        for e in cut.get("fx", []):
            if e.get("from", -1) <= d <= e.get("to", -2):
                if e["type"] == "spark" and e["at"][0] in joints:
                    j = joints[e["at"][0]][e["at"][1]]
                    spark(cv, j, e.get("r", 90) * cam["z"] * (1 + 0.3 * ((d + e.get("seed", 0)) % 2)), d + e.get("seed", 0))
                if e["type"] == "text":
                    ph = (d // 2) % 3
                    text(cv, e["s"], e["x"] + ph * 3, e["y"] - ph * 4, e["size"], e.get("fill", "#7A2EA0"), e.get("outline", "#FFF4FA"), e.get("rot", 0))
                if e["type"] == "lines":
                    speed_lines(cv, e.get("c", (FW / 2, FH / 2)), d, e.get("color", "#FFFFFF"), alpha=e.get("alpha", 0.8))
        arr = np.array(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))
        for e in cut.get("fx", []):
            if e["type"] == "impact" and d in e["frames"]:
                j = joints[e["at"][0]][e["at"][1]] if e["at"][0] in joints else (FW / 2, FH / 2)
                out, lum = impact_frame(arr, e.get("accent", "#E8452F"), j, d)
                mask = np.zeros((FH, FW), bool)
                for _, name, who, img, J, P in layers:
                    a_ = np.array(img.toarray(colorType=skia.kRGBA_8888_ColorType))[..., 3] > 40
                    mask |= a_
                inside = mask & (lum > 0.2)
                out[mask, :3] = 0.06; out[inside, :3] = np.array([0.97, 0.95, 0.9])
                arr = (out * 255).astype(np.uint8)
            if e["type"] == "shake" and e["from"] <= d <= e["to"]:
                k = (e["to"] - d) / max(1, e["to"] - e["from"])
                rng = np.random.default_rng(d // 2)
                dx, dy = (rng.uniform(-1, 1, 2) * e["amp"] * k).astype(int)
                arr = np.roll(np.roll(arr, dy, 0), dx, 1)
            if e["type"] == "flash" and d in e["frames"]:
                arr[..., :3] = (arr[..., :3] * 0.4 + 153).astype(np.uint8)
        skia.Image.fromarray(np.ascontiguousarray(arr), colorType=skia.kRGBA_8888_ColorType).save(os.path.join(outdir, f"{start_index + f:05d}.png"))
        print(cut["name"], f, flush=True)
    return start_index + n
