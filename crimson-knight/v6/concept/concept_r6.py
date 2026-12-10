"""Planche concept 2D (v6, revue sur les photos de référence) : les deux persos des références convertis en R6 (face + dos), cel-shading anime.
Sert de plan pour la modélisation 3D (mêmes proportions en studs que l'avatar R6 de base).
python3 concept_r6.py OUT.png   (SVG -> PNG via Playwright/Node)"""
import sys, os, math, random

S = 92                      # px par stud
INK = '#140a10'
svg = []

def P(fig, x, z):
    return (fig[0] + x * S, fig[1] - z * S)

def poly(fig, pts, fill, stroke=INK, sw=3, extra=''):
    d = ' '.join(f'{a:.1f},{b:.1f}' for a, b in (P(fig, x, z) for x, z in pts))
    svg.append(f'<polygon points="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" {extra}/>')

def rect(fig, x0, z0, x1, z1, fill, r=0.08, sw=3, stroke=INK):
    a = P(fig, x0, z1); w, h = (x1 - x0) * S, (z1 - z0) * S
    svg.append(f'<rect x="{a[0]:.1f}" y="{a[1]:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r * S:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

def line(fig, pts, col=INK, sw=2.5, op=1):
    d = ' '.join(f'{a:.1f},{b:.1f}' for a, b in (P(fig, x, z) for x, z in pts))
    svg.append(f'<polyline points="{d}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round" opacity="{op}"/>')

def path(fig, cmds, fill, stroke=INK, sw=3, op=1):
    """cmds: list of ('M'|'Q'|'L'|'C', pts...) en studs."""
    out = []
    for c in cmds:
        out.append(c[0] + ' ' + ' '.join('%.1f,%.1f' % P(fig, *p) for p in c[1:]))
    svg.append(f'<path d="{" ".join(out)} Z" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" opacity="{op}"/>')

def grad(gid, stops, vertical=True):
    x2, y2 = ('0', '1') if vertical else ('1', '0')
    s = ''.join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
    svg.append(f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="{x2}" y2="{y2}">{s}</linearGradient></defs>')
    return f'url(#{gid})'

def cel(gid, light, base, shade, vertical=False):
    """3 tons plats (lumière à gauche / base / ombre à droite) = cel-shading anime."""
    return grad(gid, [(0, light), (.28, light), (.28, base), (.72, base), (.72, shade), (1, shade)], vertical)

def star(fig, x, z, r, fill):
    pts = []
    for i in range(8):
        a = math.pi / 2 + i * math.pi / 4; rr = r if i % 2 == 0 else r * .32
        pts.append((x + rr * math.cos(a), z + rr * math.sin(a)))
    poly(fig, pts, fill, sw=2)
    svg.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="%s" stroke-width="2"/>' % (*P(fig, x, z), r * .22 * S, '#f4ecff', INK))

def lock(fig, root, ctrl, tip, w, fill, side=1):
    """Mèche de panache/cheveux : ruban effilé échantillonné le long d'une bézier (pleine à la racine, pointue au bout)."""
    pts = [((1 - t) ** 2 * root[0] + 2 * (1 - t) * t * ctrl[0] + t * t * tip[0],
            (1 - t) ** 2 * root[1] + 2 * (1 - t) * t * ctrl[1] + t * t * tip[1]) for t in (i / 16 for i in range(17))]
    L, R = [], []
    for i, (x, z) in enumerate(pts):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, 16)]
        dx, dz = b[0] - a[0], b[1] - a[1]; n = math.hypot(dx, dz) or 1
        t = i / 16; ww = w * (0.7 + 0.6 * math.sin(math.pi * min(1, t * 1.6) / 2)) * (1 - t) ** 0.7
        L.append((x - dz / n * ww, z + dx / n * ww)); R.append((x + dz / n * ww, z - dx / n * ww))
    poly(fig, L + R[::-1], fill, sw=2.2)

# ------------------------------------------------------------------ palette
RED = cel('red', '#ff4d5e', '#c8142c', '#6e0616'); RED_V = cel('redv', '#ff4d5e', '#c8142c', '#6e0616', True)
SUIT = cel('suit', '#3a2630', '#1c1117', '#0c070a'); DARKRED = cel('drk', '#a81a2e', '#6a0a18', '#34040b')
CAPE = cel('cape', '#9c1426', '#6a0a18', '#2c030a'); PLUME = cel('plu', '#ff6a50', '#e0182c', '#7a0614')
SILV = cel('sil', '#f4f0ff', '#b8b4d8', '#6a6690'); GEM = '#b46cff'; EYE = '#f2e6ff'
COAT = cel('coat', '#4a5290', '#2c3264', '#161a3a'); TEE = cel('tee', '#ffffff', '#e6e6f0', '#b4b4c8')
PANTS = cel('pants', '#3e3546', '#241e2c', '#120e16'); SKIN = cel('skin', '#ffe2c4', '#f2c69e', '#c8946a')
HAIR = cel('hair', '#3a3a52', '#16161f', '#050508'); SHOE = cel('shoe', '#9aa0b4', '#6a7084', '#3a3e4e')
BLADE = cel('blade', '#ff7a5a', '#b0122a', '#3a0410'); GOLD = cel('gold', '#ffe08a', '#d4a03a', '#7a5212')

# ------------------------------------------------------------------ chevalier
def knight(fig, back=False):
    # cape derrière (visible sur les côtés de face, dominante de dos)
    hem = []
    rnd = random.Random(4)
    for i in range(15):
        x = 2.55 - i * 5.1 / 14; hem.append((x, rnd.uniform(.0, .45) if i % 2 else rnd.uniform(.25, .7)))
    def back_cape():  # de dos la cape recouvre le torse et le haut des jambes
        poly(fig, [(-1.0, 4.02), (1.0, 4.02), (1.9, 3.7)] + [(x, z + .25) for x, z in hem] + [(-1.9, 3.7)], CAPE)
        for x in (-1.4, -.7, 0, .7, 1.4):
            line(fig, [(x * .7, 3.8), (x * 1.05, 2.4), (x * 1.25, .9)], '#2c030a', 3, .7)
    if not back:
        poly(fig, [(-2.05, 4.0), (2.05, 4.0)] + hem, CAPE)
    # panache (derrière la tête de face ; devant le dos de dos)
    def plume():
        # queue de cheval épaisse : monte au-dessus du casque puis retombe d'un côté jusqu'aux genoux
        sgn = -1 if back else 1
        for k, (cx, cz, tx, tz, w) in enumerate([(1.0, 6.5, 2.3, 1.6, .34), (.8, 6.7, 1.9, 1.1, .3), (1.3, 6.3, 2.7, 2.4, .3),
                                                  (.6, 6.6, 1.5, 1.9, .26), (1.5, 6.0, 2.9, 3.4, .24), (.9, 6.2, 2.1, 2.6, .28),
                                                  (1.1, 6.6, 2.5, .9, .22)]):
            lock(fig, (.05 * sgn, 5.5), (cx * sgn, cz), (tx * sgn, tz), w, PLUME)
        lock(fig, (0, 5.45), (.2 * sgn, 6.3), (.7 * sgn, 6.55), .16, PLUME)  # mèche qui rebique vers le haut
    if not back:
        plume()
    # sous-combinaison
    for (x0, z0, x1, z1) in ((-1, 0, 0, 2), (0, 0, 1, 2), (-2, 2, -1, 4), (1, 2, 2, 4), (-1, 2, 1, 4)):
        rect(fig, x0, z0, x1, z1, SUIT)
    # jambes : cuissard à lames, genouillère en pointe, grève, soleret
    for lx in (-.5, .5):
        rect(fig, lx - .46, 1.2, lx + .46, 1.96, RED, .1)
        for z in (1.45, 1.7):
            line(fig, [(lx - .4, z), (lx, z - .06), (lx + .4, z)], '#4a0410', 2.5)
        poly(fig, [(lx - .42, 1.18), (lx, 1.32), (lx + .42, 1.18), (lx + .3, .86), (lx, .72), (lx - .3, .86)], RED)
        if not back:
            line(fig, [(lx, 1.3), (lx, .76)], '#ff8a95', 2)
        rect(fig, lx - .44, .3, lx + .44, .84, RED, .12)
        line(fig, [(lx - .2, .78), (lx - .2, .36)], '#ff9aa4', 3, .8)
        rect(fig, lx - .5, 0, lx + .5, .32, DARKRED, .06)
        for z in (.1, .2):
            line(fig, [(lx - .46, z), (lx + .46, z)], '#1a0207', 2)
    # torse
    if not back:
        # plastron : arête centrale, pectoraux en V, abdominaux en lames
        poly(fig, [(-.98, 3.96), (.98, 3.96), (.98, 3.1), (.45, 2.92), (0, 2.82), (-.45, 2.92), (-.98, 3.1)], RED)
        line(fig, [(0, 3.92), (0, 2.86)], '#ff8a95', 3)
        line(fig, [(-.9, 3.5), (0, 3.18), (.9, 3.5)], '#4a0410', 3)
        for i, z in enumerate((2.74, 2.54, 2.36)):
            w = .82 - i * .08
            poly(fig, [(-w, z), (0, z - .06), (w, z), (w, z - .16), (0, z - .22), (-w, z - .16)], RED)
        # ceinture + boucle
        rect(fig, -1.02, 2.0, 1.02, 2.18, '#0c070a', .03)
        poly(fig, [(-.22, 2.24), (.22, 2.24), (.2, 2.04), (0, 1.86), (-.2, 2.04)], SILV)
        poly(fig, [(-.06, 2.14), (.06, 2.14), (0, 1.98)], GEM, sw=1.5)
        # pans de tissu déchirés qui pendent de la ceinture (hanches)
        for sx in (-1, 1):
            poly(fig, [(.3 * sx, 2.02), (.98 * sx, 2.02), (1.02 * sx, 1.55), (.86 * sx, 1.7), (.78 * sx, 1.32), (.6 * sx, 1.6),
                       (.48 * sx, 1.38), (.36 * sx, 1.72)], DARKRED, sw=2.2)
        # mantelet déchiré sur les épaules
        rag = [(1.98, 4.08), (1.9, 3.62), (1.72, 3.78), (1.55, 3.55), (1.3, 3.72), (1.05, 3.5), (.8, 3.7), (.55, 3.55),
               (.3, 3.78), (0, 3.66), (-.3, 3.78), (-.55, 3.55), (-.8, 3.7), (-1.05, 3.5), (-1.3, 3.72), (-1.55, 3.55), (-1.72, 3.78), (-1.9, 3.62), (-1.98, 4.08)]
        poly(fig, rag, DARKRED)
        star(fig, -.45, 3.62, .2, SILV); star(fig, .45, 3.62, .2, SILV)
    else:
        rect(fig, -.98, 2.05, .98, 3.96, DARKRED, .08)
    # bras : épaulière à 3 lames, brassard, gantelet évasé
    for ax in (-1.5, 1.5):
        o = 1 if ax > 0 else -1
        for i in range(3):
            z1 = 4.18 - i * .3
            rect(fig, ax - .58 + .04 * i, z1 - .42, ax + .58 - .04 * i, z1, RED, .14)
        rect(fig, ax - .48, 2.8, ax + .48, 3.12, RED, .06)
        poly(fig, [(ax - .6, 2.62), (ax + .6, 2.62), (ax + .5, 2.0), (ax - .5, 2.0)], RED)
        line(fig, [(ax - .45, 2.4), (ax + .45, 2.4)], '#4a0410', 2.5)
        poly(fig, [(ax - .42, 2.0), (ax + .42, 2.0), (ax + .32, 1.78), (ax - .32, 1.78)], DARKRED)
        for k in range(4):  # griffes du gantelet
            cx = ax - .3 + k * .2
            poly(fig, [(cx - .06, 1.8), (cx + .06, 1.8), (cx + .02, 1.6)], '#3a0410', sw=1.5)
    if not back:  # épée longue, lame sombre à tranchant doré, pointe vers le sol (main droite = gauche de l'image)
        hx = -1.5
        rect(fig, hx - .07, 1.86, hx + .07, 2.3, '#2a1c20', .03, 2)
        poly(fig, [(hx - .36, 1.86), (hx + .36, 1.86), (hx + .3, 1.76), (hx - .3, 1.76)], SILV, sw=2)
        poly(fig, [(hx - .13, 1.76), (hx + .13, 1.76), (hx + .1, .3), (hx, -.15), (hx - .1, .3)], GOLD, sw=2)
        poly(fig, [(hx - .05, 1.72), (hx + .05, 1.72), (hx + .03, .35), (hx, .1), (hx - .03, .35)], '#3a2a1a', sw=1)
    # casque : dôme pointu, arête, crochets latéraux, fentes des yeux
    for sx in (-1, 1):  # ailerons en flammes sur les côtés du heaume (3 pointes qui montent vers l'arrière)
        poly(fig, [(.6 * sx, 4.25), (.86 * sx, 4.5), (.7 * sx, 4.55), (.98 * sx, 4.95), (.72 * sx, 4.92), (.94 * sx, 5.45),
                   (.62 * sx, 5.2), (.5 * sx, 4.6)], DARKRED, sw=2.2)
    poly(fig, [(-.64, 4.0), (.64, 4.0), (.68, 4.86), (.42, 5.22), (.16, 5.5), (0, 5.9), (-.16, 5.5), (-.42, 5.22), (-.68, 4.86)], RED)
    poly(fig, [(-.1, 4.1), (.1, 4.1), (.1, 5.4), (0, 5.84), (-.1, 5.4)], DARKRED, sw=2)  # crête centrale
    line(fig, [(0, 5.8), (0, 4.06)], '#ff8a95' if not back else '#4a0410', 3)
    if not back:
        line(fig, [(-.6, 4.72), (0, 4.42), (.6, 4.72)], '#4a0410', 3)
        for sx in (-1, 1):
            poly(fig, [(.07 * sx, 4.5), (.5 * sx, 4.66), (.48 * sx, 4.56), (.09 * sx, 4.42)], EYE, stroke='#c49bff', sw=2,
                 extra='filter="url(#glow)"')
        line(fig, [(-.62, 4.2), (0, 4.02), (.62, 4.2)], '#4a0410', 2.5)
    else:
        back_cape(); plume()

# ------------------------------------------------------------------ mage
def mage(fig, back=False):
    # pans du manteau (derrière les jambes)
    poly(fig, [(-1.05, 2.1), (1.05, 2.1), (1.75, .5), (2.15, .12), (1.3, .3), (.7, .42), (.25, .35), (0, .9) if not back else (0, .3),
               (-.25, .35), (-.7, .42), (-1.3, .3), (-2.15, .12), (-1.75, .5)], COAT)
    for x in (-1.1, -.6, .6, 1.1):
        line(fig, [(x * .9, 1.9), (x * 1.1, .6)], '#161a3a', 2.5, .7)
    # jambes : pantalon sombre, baskets
    for lx in (-.5, .5):
        rect(fig, lx - .5, .3, lx + .5, 2.05, PANTS, .06)
        line(fig, [(lx + .1 * (1 if lx > 0 else -1), 1.9), (lx, .5)], '#120e16', 2, .7)
        rect(fig, lx - .52, 0, lx + .52, .38, SHOE, .1)
        rect(fig, lx - .54, 0, lx + .54, .1, '#f4f4fa', .04, 2)
        if not back:
            for z in (.18, .26):
                line(fig, [(lx - .18, z), (lx + .18, z)], '#f4f4fa', 2)
    # torse : t-shirt blanc + manteau ouvert (de face) / dos du manteau + capuche
    if not back:
        rect(fig, -1, 2, 1, 4, TEE, .06)
        line(fig, [(-.25, 3.95), (0, 3.75), (.25, 3.95)], '#9a9ab0', 2.5)
        line(fig, [(-.4, 3.0), (.3, 2.7)], '#b4b4c8', 2, .8)
        for sx in (-1, 1):
            poly(fig, [(1.04 * sx, 4.02), (.36 * sx, 4.02), (.42 * sx, 3.2), (.46 * sx, 2.0), (1.06 * sx, 2.0)], COAT)
            line(fig, [(.38 * sx, 4.0), (.44 * sx, 2.05)], '#6a74b8', 2.5)
    else:
        rect(fig, -1.04, 2.0, 1.04, 4.02, COAT, .06)
        path(fig, [('M', (-.75, 4.05)), ('Q', (-.8, 3.2), (0, 3.05)), ('Q', (.8, 3.2), (.75, 4.05))], COAT)
        line(fig, [(-.5, 3.9), (0, 3.25), (.5, 3.9)], '#161a3a', 2.5, .8)
    # capuche baissée : col roulé autour du cou + poche qui dépasse derrière la tête
    if not back:
        path(fig, [('M', (-.95, 4.0)), ('Q', (-1.05, 4.75), (-.55, 4.95)), ('L', (.55, 4.95)), ('Q', (1.05, 4.75), (.95, 4.0))], COAT)
    rect(fig, -.82, 3.92, .82, 4.2, COAT, .12)
    # bras : manche retroussée (3/4), avant-bras nu, main
    for ax in (-1.5, 1.5):
        rect(fig, ax - .56, 2.95, ax + .56, 4.08, COAT, .12)
        rect(fig, ax - .62, 2.74, ax + .62, 3.04, COAT, .1)   # manche retroussée : bourrelet au coude
        line(fig, [(ax - .5, 2.86), (ax + .1, 2.92), (ax + .5, 2.84)], '#161a3a', 2, .8)
        line(fig, [(ax - .5, 3.4), (ax + .5, 3.5)], '#161a3a', 2.5, .7)
        rect(fig, ax - .46, 2.18, ax + .46, 2.8, SKIN, .04)
        rect(fig, ax - .48, 1.96, ax + .48, 2.2, SKIN, .1)
    # dague dentelée tenue dans la main droite (côté gauche de l'image de face)
    if not back:
        hx = -1.5
        rect(fig, hx - .08, 1.9, hx + .08, 2.32, '#3a2e28', .04, 2)
        poly(fig, [(hx - .34, 1.9), (hx + .34, 1.9), (hx + .28, 1.8), (hx - .28, 1.8)], GOLD, sw=2)
        poly(fig, [(hx - .14, 1.8), (hx + .16, 1.8), (hx + .26, 1.45), (hx + .1, 1.5), (hx + .2, 1.1), (hx + .02, 1.15),
                   (hx + .06, .75), (hx - .1, .9), (hx - .2, 1.3), (hx - .08, 1.32), (hx - .2, 1.6)], BLADE, sw=2)
    # tête : ronde Roblox + cheveux noirs en mèches
    rect(fig, -.6, 4.0, .6, 5.2, SKIN, .26)
    if not back:
        for sx in (-1, 1):
            poly(fig, [(.12 * sx, 4.64), (.36 * sx, 4.66), (.34 * sx, 4.56), (.14 * sx, 4.56)], '#1a1a2e', sw=1.5)
            poly(fig, [(.1 * sx, 4.76), (.4 * sx, 4.82), (.4 * sx, 4.77)], INK, sw=2)
        line(fig, [(-.08, 4.3), (.1, 4.32)], '#7a3a2a', 2.5)
    clumps = [(-.64, 4.45), (-.74, 5.0), (-.6, 5.45), (-.3, 5.62), (-.05, 5.52), (.22, 5.66), (.5, 5.5), (.72, 5.2), (.66, 4.5),
              (.5, 4.85), (.42, 4.62), (.28, 4.9), (.1, 4.66), (-.02, 4.92), (-.2, 4.7), (-.34, 4.92), (-.48, 4.68)] if not back else \
             [(-.66, 4.2), (-.6, 5.35), (-.2, 5.5), (.2, 5.45), (.6, 5.38), (.68, 4.2), (.4, 4.05), (0, 4.15), (-.4, 4.05)]
    poly(fig, clumps, HAIR)
    if not back:
        line(fig, [(-.4, 5.3), (-.15, 5.05)], '#4a4a66', 2.5); line(fig, [(.2, 5.32), (.35, 5.08)], '#4a4a66', 2.5)

# ------------------------------------------------------------------ planche
W, H = 2400, 1260
figs = {'kf': (330, 1040), 'kb': (860, 1040), 'mf': (1540, 1040), 'mb': (2070, 1040)}
svg.append('<defs><filter id="glow" x="-1" y="-1" width="3" height="3"><feGaussianBlur stdDeviation="5" result="b"/>'
           '<feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
           '<radialGradient id="bg" cx=".5" cy=".45" r=".75"><stop offset="0" stop-color="#2c2636"/><stop offset="1" stop-color="#121016"/></radialGradient></defs>')
body = svg[:]; svg.clear()
for k, f in figs.items():
    svg.append('<ellipse cx="%d" cy="%d" rx="200" ry="22" fill="#000" opacity=".35"/>' % (f[0], f[1] + 4))
knight(figs['kf']); knight(figs['kb'], back=True); mage(figs['mf']); mage(figs['mb'], back=True)
T = lambda x, y, s, txt, c='#f2ecff', w='bold', a='middle': svg.append(
    f'<text x="{x}" y="{y}" font-family="DejaVu Sans" font-size="{s}" font-weight="{w}" fill="{c}" text-anchor="{a}">{txt}</text>')
T(595, 70, 46, 'CHEVALIER ÉCARLATE'); T(1805, 70, 46, "MAGE D'OMBRE")
T(595, 108, 22, 'heaume à crête + ailerons · panache · mantelet et cape déchirés · fermoirs étoile · épée', '#b8a8c8', 'normal')
T(1805, 108, 22, 'cheveux en bataille · manteau long évasé à capuche · manches retroussées · dague', '#b8a8c8', 'normal')
for k, lab in (('kf', 'FACE'), ('kb', 'DOS'), ('mf', 'FACE'), ('mb', 'DOS')):
    T(figs[k][0], 1120, 26, lab, '#8a7f98')
svg.append('<line x1="1200" y1="40" x2="1200" y2="1180" stroke="#3a3346" stroke-width="2"/>')
T(1200, 1230, 20, 'Conversion R6 des références — 1 stud = 92 px · torse 2×2 · bras/jambes 1×2 · tête ronde Roblox — plan pour la modélisation 3D sur l\'avatar R6 de base', '#8a7f98', 'normal')
out = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"><rect width="{W}" height="{H}" fill="url(#bg)"/>' + ''.join(body + svg) + '</svg>'
dst = sys.argv[1] if len(sys.argv) > 1 else 'concept_r6.png'
svg_path = os.path.splitext(dst)[0] + '.svg'; open(svg_path, 'w').write(out)
import subprocess  # rendu SVG -> PNG avec le Chromium/Playwright préinstallé (Node)
js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();"
      f"const p=await b.newPage({{viewport:{{width:{W},height:{H}}}}});await p.goto('file://{os.path.abspath(svg_path)}');"
      f"await p.screenshot({{path:'{os.path.abspath(dst)}'}});await b.close();}})();")
subprocess.run(['node', '-e', js], check=True)
print('ok ->', dst)
