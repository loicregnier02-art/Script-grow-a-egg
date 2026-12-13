"""Textures VFX de la cinématique « arise » v10, dessinées avec vfx-pro/scripts/vfxtex.py (skill roblox-game-studio).
Une texture DIFFÉRENTE par couche (Quality Bar §1), blanc (§2) : la couleur vient du matériau.
Les textures d'encre de v7 (flaque, fissures, flammes, volutes, tentacules) sont réutilisées telles quelles.
    python3 vfx_tex.py            -> vfx/*.png + vfx/review.png
"""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.expanduser('~/.claude/skills/roblox-game-studio/vfx-pro/scripts'))
import vfxtex as vt
HERE = os.path.dirname(os.path.abspath(__file__)); vt.OUTPUT_DIR = os.path.join(HERE, 'vfx')


def arc_ring(seed, n_arcs, width, gap, jag):
    """Anneau d'arcs brisés, épaisseur qui s'affine (coup de pinceau), bords déchirés."""
    def img(size):
        x, y = vt.tex_coords(size); x, y = vt.tex_warp(x, y, .035, 4, seed)
        rng = np.random.default_rng(seed); f = np.full(x.shape, -1.0, np.float32)
        a0 = rng.uniform(0, 2 * math.pi); span = 2 * math.pi / n_arcs
        for i in range(n_arcs):
            s = a0 + i * span; e = s + span * (1 - gap) * rng.uniform(.75, 1.0); r = .78 + rng.uniform(-.06, .04)
            pts = [(r * math.cos(s + (e - s) * k / 12), r * math.sin(s + (e - s) * k / 12)) for k in range(13)]
            w = width * rng.uniform(.7, 1.15)
            f = np.maximum(f, vt.tex_stroke(x, y, vt.tex_curve(pts, 96), width=lambda u, w=w: w * np.sin(np.pi * np.clip(u, .02, .98)) ** .6))
        n = vt.tex_noise(size, 10, 3, seed + 7)
        return vt.tex_edge(f - jag * (n - .5), 0, .006)
    return img


def needle(size):
    x, y = vt.tex_coords(size)
    f = vt.tex_stroke(x, y, np.array([[0, -.95], [0, .95]], np.float32), width=lambda u: .2 * (1 - u) ** 1.5 + .01)
    core = vt.tex_edge(f, 0, .01)
    return core, .75 + .25 * vt.tex_edge(f, .03, .02)


def speck(size):
    x, y = vt.tex_coords(size); x, y = vt.tex_warp(x, y, .06, 3, 4)
    d = np.abs(x) * 1.0 + np.abs(y) * .55                      # losange allongé (pas une étoile symétrique)
    return vt.tex_edge(.5 - d, 0, .03)


def smoke_ring(t, size):
    """Anneau de fumée qui s'ouvre (ease-out) et se ronge (seuil de bruit qui monte)."""
    x, y = vt.tex_coords(size); x, y = vt.tex_warp(x, y, .09, 3, 11, t * .3)
    r, a = vt.tex_polar(x, y); R = .3 + .55 * vt.tex_ease(t, 3); w = .22 * (1 - .45 * t)
    band = w - np.abs(r - R)
    n = vt.tex_noise(size, 6, 4, 21); n2 = vt.tex_noise(size, 12, 3, 22)
    f = band - .16 * (n - .5) - t * .16 * n2
    al = vt.tex_edge(f, 0, .02 + .04 * t)
    return al, .55 + .45 * vt.tex_edge(f, .05, .04)


def ink_burst(t, size):
    """Gerbe d'encre qui éclate : blob + pointes qui partent vers l'extérieur, puis s'émiette."""
    x, y = vt.tex_coords(size); x, y = vt.tex_warp(x, y, .05, 4, 31, t * .2)
    e = vt.tex_ease(t, 2.5)
    f = vt.tex_blob(x, y, .16 + .16 * e, 7, .8, 5)
    rng = np.random.default_rng(9)
    for i in range(11):
        a = rng.uniform(0, 2 * math.pi); L = rng.uniform(.6, .97) * (.3 + .7 * e)
        p = vt.tex_curve([(0, 0), (L * .55 * math.cos(a + .15), L * .55 * math.sin(a + .15)), (L * math.cos(a), L * math.sin(a))], 32)
        f = np.maximum(f, vt.tex_stroke(x, y, p, width=lambda u: .2 * (1 - u) + .01, start=max(0, t * 1.1 - .45)))
    n = vt.tex_noise(size, 9, 3, 33)
    f = f - t ** 2 * .22 * n
    return vt.tex_edge(f, 0, .008)


def dark_flare(size):
    """Éclat sombre en croix asymétrique (le « flash » de l'arise, peint en noir : LE négatif)."""
    x, y = vt.tex_coords(size); r, a = vt.tex_polar(x, y)
    f = np.full(x.shape, -1.0, np.float32)
    for ang, L, w in ((90, .98, .16), (-90, .7, .14), (8, .9, .1), (188, .75, .1), (50, .45, .07), (140, .5, .07)):
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        f = np.maximum(f, vt.tex_stroke(x, y, np.array([[0, 0], [c * L, s * L]], np.float32), width=lambda u, w=w: w * (1 - u) ** 1.3 + .004))
    core = .22 - r
    return vt.tex_edge(np.maximum(f, core), 0, .01)


if __name__ == '__main__':
    out = [vt.draw_texture('arc_ring_a', arc_ring(3, 3, .16, .18, .05), 1024),
           vt.draw_texture('arc_ring_b', arc_ring(8, 5, .07, .3, .03), 1024),
           vt.draw_texture('arc_ring_c', arc_ring(15, 2, .22, .1, .09), 1024),
           vt.draw_texture('needle', needle, 256), vt.draw_texture('speck', speck, 128),
           vt.draw_texture('dark_flare', dark_flare, 1024),
           vt.draw_flipbook('smoke_ring', smoke_ring, grid=4, fps=16), vt.draw_flipbook('ink_burst', ink_burst, grid=4, fps=24)]
    print('\n'.join(map(str, out)))
