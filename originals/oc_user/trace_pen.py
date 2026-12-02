"""Prepare le decalque a la plume : ligne mediane de chaque trait de la planche + epaisseur locale.
Un disque de rayon dt (distance au bord) centre sur l'axe median reconstruit exactement la forme encree :
en repassant chaque axe au pinceau rond de diametre 2*dt on recouvre traits ET aplats noirs.
Sortie : 01_DECALQUE/plume_traits.json  [{pts:[[x,y]...], size: diametre_px}]  (coordonnees du decalque x2)"""
import json, math, os, sys
import numpy as np
import cv2
from skimage.morphology import skeletonize

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from decalque import ink_mask   # noqa: E402

BINS = [2.2, 3, 4, 5.5, 7.5, 10, 14, 19, 26, 36, 50]


def trace_skeleton(sk):
    H, W = sk.shape
    ys, xs = np.nonzero(sk)
    S = set(zip(ys.tolist(), xs.tolist()))
    def nb(p):
        y, x = p
        return [(y + dy, x + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy or dx) and (y + dy, x + dx) in S]
    deg = {p: len(nb(p)) for p in S}
    nodes = {p for p, d in deg.items() if d != 2}
    used = set()
    paths = []
    def walk(a, b):
        path = [a, b]; prev, cur = a, b
        while cur not in nodes:
            nxt = [q for q in nb(cur) if q != prev and (min(cur, q), max(cur, q)) not in used]
            if not nxt:
                break
            q = nxt[0]
            used.add((min(cur, q), max(cur, q)))
            prev, cur = cur, q
            path.append(cur)
        return path
    for a in nodes:
        for b in nb(a):
            e = (min(a, b), max(a, b))
            if e in used:
                continue
            used.add(e)
            paths.append(walk(a, b))
    # boucles fermees sans noeud
    rest = S - {p for pa in paths for p in pa}
    while rest:
        a = rest.pop()
        n = nb(a)
        if not n:
            paths.append([a, a]); continue
        pa = walk(a, n[0]) if False else [a]
        prev, cur = None, a
        while True:
            nxt = [q for q in nb(cur) if q != prev and q in rest]
            if not nxt:
                break
            prev, cur = cur, nxt[0]; rest.discard(cur); pa.append(cur)
        pa.append(a)
        paths.append(pa)
    return paths


def build():
    m, _ = ink_mask()
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    mass = cv2.morphologyEx(m, cv2.MORPH_OPEN, k)                     # zones plus epaisses que ~9 px
    thin = (m > 0) & ~(cv2.erode(mass, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) > 0)   # les traits entrent dans les aplats
    dt = cv2.distanceTransform(m, cv2.DIST_L2, 5)
    strokes = []
    # ---- 1) traits fins : un passage de plume par trait, epaisseur mediane
    sk = skeletonize(thin)
    for pa in trace_skeleton(sk):
        if len(pa) < 3:
            continue
        P = np.array([(x, y) for y, x in pa], float)
        size = float(np.clip(2 * np.median([dt[y, x] for y, x in pa]) - 0.8, 2.0, 8))
        for i0 in range(0, len(P), 140):
            seg = P[max(0, i0 - 1):i0 + 140]
            pts = seg[::3].tolist()
            if seg[-1].tolist() != pts[-1]:
                pts.append(seg[-1].tolist())
            if len(pts) >= 2:
                strokes.append({"pts": [[round(a, 1), round(b, 1)] for a, b in pts], "size": round(size, 1), "kind": "line"})
    # ---- 2) aplats noirs : contour net + remplissage par passages paralleles a 45 degres
    # petits aplats : un seul coup de plume large (pas d'anneau creux)
    n_m, lab_m, st_m, cen_m = cv2.connectedComponentsWithStats(mass, 8)
    inner_test = cv2.erode(mass, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    small = np.zeros(n_m, bool)
    for r in range(1, n_m):
        x, y, w_, h_, a_ = st_m[r]
        sub = lab_m[y:y + h_, x:x + w_] == r
        if (inner_test[y:y + h_, x:x + w_][sub] > 0).sum() < 40:
            small[r] = True
            sk_ = skeletonize(sub)
            ys_, xs_ = np.nonzero(sk_)
            dd = dt[y:y + h_, x:x + w_][sub].max()
            if len(xs_) < 2:
                xs_, ys_ = np.array([w_ // 2, w_ // 2 + 1]), np.array([h_ // 2, h_ // 2])
            order = np.argsort(xs_ + ys_ * 0.01) if w_ >= h_ else np.argsort(ys_ + xs_ * 0.01)
            pts = [[float(x + xs_[i]), float(y + ys_[i])] for i in order][::2] or [[float(x), float(y)]]
            if len(pts) < 2:
                pts.append([pts[0][0] + 0.8, pts[0][1]])
            strokes.append({"pts": pts, "size": float(min(14, 2 * dd + 0.5)), "kind": "fill"})
    mass_big = (~small[lab_m] & (lab_m > 0)).astype(np.uint8)
    cs, _ = cv2.findContours(mass_big, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    for c in cs:
        P = c[:, 0, :].astype(float)
        if len(P) < 8:
            continue
        P = np.vstack([P, P[:1]])
        for i0 in range(0, len(P), 140):
            seg = P[max(0, i0 - 1):i0 + 141]
            pts = seg[::3].tolist() + [seg[-1].tolist()]
            strokes.append({"pts": pts, "size": 3.0, "kind": "edge"})
    inner = cv2.erode(mass, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    n_, lab_, st_, _ = cv2.connectedComponentsWithStats(inner, 8)          # pas de remplissage pour les miettes
    keep_ = np.zeros(n_, bool); keep_[1:] = st_[1:, cv2.CC_STAT_AREA] >= 40
    inner = keep_[lab_].astype(np.uint8)
    H, W = m.shape
    sp = 6
    for c0 in range(-H, W + H, sp):          # diagonales x - y = c0
        xs = np.arange(max(0, c0), min(W, c0 + H))
        ys = xs - c0
        ok = (ys >= 0) & (ys < H)
        xs, ys = xs[ok], ys[ok]
        if len(xs) == 0:
            continue
        v = inner[ys, xs] > 0
        if not v.any():
            continue
        d = np.diff(np.concatenate([[0], v.astype(int), [0]]))
        for s0, e0 in zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]):
            if e0 - s0 < 1:
                continue
            pts = [[float(xs[s0]), float(ys[s0])], [float(xs[(s0 + e0) // 2]), float(ys[(s0 + e0) // 2])], [float(xs[e0 - 1]), float(ys[e0 - 1])]]
            strokes.append({"pts": pts, "size": 8.0, "kind": "fill"})
    return m, strokes


def render_check(m, strokes, out):
    H, W = m.shape
    img = np.zeros((H, W), np.uint8)
    for s in strokes:
        P = np.array(s["pts"], np.int32)
        r = max(1, int(round(s["size"] / 2)))
        cv2.polylines(img, [P], False, 255, max(1, int(round(s["size"]))), cv2.LINE_AA)
        for q in P[[0, -1]]:
            cv2.circle(img, tuple(int(v) for v in q), r, 255, -1, cv2.LINE_AA)
    cov = (img > 127) & (m > 0)
    over = (img > 127) & (m == 0)
    print("couverture de l'encre : %.1f %%   debordement : %.1f %%" % (100 * cov.sum() / m.sum(), 100 * over.sum() / m.sum()))
    cv2.imwrite(out, 255 - img)


if __name__ == "__main__":
    m, strokes = build()
    json.dump({"size": [m.shape[1], m.shape[0]], "strokes": strokes}, open(os.path.join(HERE, "01_DECALQUE", "plume_traits.json"), "w"))
    print(len(strokes), "passages :", {k: sum(1 for s in strokes if s["kind"] == k) for k in ("line", "edge", "fill")})
    render_check(m, strokes, sys.argv[1] if len(sys.argv) > 1 else "/tmp/check.png")
