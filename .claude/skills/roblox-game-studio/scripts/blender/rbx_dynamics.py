"""Secondary motion for R6 characters (Blender): cape, coat tails, hair, plume, tattered cloth.

Each dynamic piece (a MeshPart `<Part>__<piece>` of the exported FBX) gets a grid of spring strands generated
from its own geometry: columns across the piece, rows along the hang direction. The first rows are pinned to
the R6 part; the rest is simulated (Verlet, gravity, drag, shape-keeping goal springs that soften toward the
tips, inextensible strands, cloth links between columns, R6 box colliders, ground, wind). The mesh is then
skinned to the strand frames and written as a PC2 point cache read by a Mesh Cache modifier, so it renders
like any baked simulation and the character keeps its baked atlas.

    import rbx_dynamics as D
    sim = D.Secondary(fps=24, frames=240)
    sim.track(part, [Matrix_world per frame ...])           # R6 parts (joints) world matrices, frame 1..N
    sim.add(obj, 'Torso', D.CAPE, collide=('Torso', 'Left Leg', 'Right Leg'))
    sim.wind = lambda t, x: ...                              # optional (N,3) force field in studs/s^2
    sim.run(cache_dir)                                       # simulates, writes <obj>.pc2, adds Mesh Cache

Presets (dicts, copy + tweak): CAPE, COAT, HAIR, PLUME, TATTERS, HOOD.
Units: 1 Blender unit = 1 stud, Z up. Rest = the pose the meshes were built in (R6 standing)."""
import os, math, struct
import numpy as np
import bpy
from mathutils import Matrix, Quaternion, Vector

# R6 parts as boxes: centre offset in the part frame + half size (studs), joints at the kit's rest centres
R6_BOX = {'Torso': (1.0, 0.5, 1.0), 'Head': (0.62, 0.62, 0.62), 'Left Arm': (0.5, 0.5, 1.0),
          'Right Arm': (0.5, 0.5, 1.0), 'Left Leg': (0.5, 0.5, 1.0), 'Right Leg': (0.5, 0.5, 1.0)}
R6_REST = {'Torso': (0, 0, 3), 'Head': (0, 0, 4.5), 'Left Arm': (1.5, 0, 3), 'Right Arm': (-1.5, 0, 3),
           'Left Leg': (0.5, 0, 1), 'Right Leg': (-0.5, 0, 1)}

# mode: 'sheet' (across = x of the part, cape), 'radial' (across = azimuth around the part axis: skirts, hair),
#       'root' (rows = distance from `root`, a point in part space: plume, ponytail)
# stiff: goal-spring strength (per substep, 0..1) at the root row and at the tip row
# pin: fraction of rows pinned to the part;  link: cloth links between neighbouring columns
CAPE = dict(mode='sheet', cols=9, rows=10, pin=0.12, stiff=(0.20, 0.006), drag=0.035, gravity=1.0, link=True,
            margin=0.16, mass=1.0)
COAT = dict(mode='radial', cols=16, rows=9, pin=0.2, stiff=(0.25, 0.012), drag=0.05, gravity=1.0, link=True,
            margin=0.12, mass=1.0)
HAIR = dict(mode='radial', cols=14, rows=7, pin=0.42, stiff=(0.35, 0.06), drag=0.08, gravity=0.6, link=False,
            margin=0.0, mass=0.6)
PLUME = dict(mode='root', cols=5, rows=12, pin=0.08, stiff=(0.22, 0.012), drag=0.04, gravity=0.8, link=True,
             margin=0.1, mass=0.5)
TATTERS = dict(mode='radial', cols=14, rows=6, pin=0.35, stiff=(0.3, 0.03), drag=0.05, gravity=1.0, link=True,
               margin=0.1, mass=0.8)
HOOD = dict(mode='radial', cols=12, rows=5, pin=0.5, stiff=(0.5, 0.15), drag=0.1, gravity=0.6, link=True,
            margin=0.05, mass=0.6)


def _mats_to_np(mats):
    return np.array([[list(r) for r in m] for m in mats], float)


def _frames_from(a, b):
    """Orthonormal frames from 'along' (a) and 'across' (b) vectors, shape (...,3) -> (...,3,3) columns."""
    e1 = a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)
    b = b - (b * e1).sum(-1, keepdims=True) * e1
    nb = np.linalg.norm(b, axis=-1, keepdims=True)
    fallback = np.cross(e1, np.array([0.0, 0.0, 1.0]))
    fallback2 = np.cross(e1, np.array([1.0, 0.0, 0.0]))
    fallback = np.where(np.linalg.norm(fallback, axis=-1, keepdims=True) > 1e-3, fallback, fallback2)
    b = np.where(nb > 1e-6, b, fallback)
    e2 = b / np.maximum(np.linalg.norm(b, axis=-1, keepdims=True), 1e-9)
    e3 = np.cross(e1, e2)
    return np.stack([e1, e2, e3], axis=-1)


class _Piece:
    def __init__(self, obj, part, cfg, collide):
        self.obj, self.part, self.cfg, self.collide = obj, part, dict(cfg), tuple(collide)
        mw = obj.matrix_world
        self.V = np.array([tuple(mw @ v.co) for v in obj.data.vertices], float)  # rest, world


class Secondary:
    def __init__(self, fps=24, frames=240, substeps=4, iters=4, ground=0.03):
        self.fps, self.frames, self.substeps, self.iters, self.ground = fps, frames, substeps, iters, ground
        self.tracks = {}          # part -> (frames,4,4) world matrices
        self.rest = {p: np.array(Matrix.Translation(c)) for p, c in R6_REST.items()}
        self.pieces = []
        self.wind = None          # f(t, X (n,3)) -> (n,3) acceleration
        self.report = []

    # ---------------------------------------------------------------- inputs
    def track(self, part, mats, rest=None):
        self.tracks[part] = _mats_to_np(mats)
        if rest is not None:
            self.rest[part] = np.array(rest, float)

    def add(self, obj, part, cfg, collide=(), **over):
        c = dict(cfg); c.update(over)
        self.pieces.append(_Piece(obj, part, c, collide)); return self.pieces[-1]

    # ---------------------------------------------------------------- part motion, sub-frame
    def _part_at(self, part, f):
        """World matrix of a part at fractional frame index f (0-based), slerp + lerp between keys."""
        M = self.tracks[part]; n = len(M)
        f = min(max(f, 0.0), n - 1.0); i = int(math.floor(f)); j = min(i + 1, n - 1); u = f - i
        if u < 1e-6 or i == j:
            return M[i]
        A, B = Matrix(M[i].tolist()), Matrix(M[j].tolist())
        q = A.to_quaternion().slerp(B.to_quaternion(), u)
        t = A.translation.lerp(B.translation, u)
        out = np.eye(4); out[:3, :3] = np.array(q.to_matrix()); out[:3, 3] = t
        return out

    # ---------------------------------------------------------------- strand grid from geometry
    def _layout(self, pc):
        cfg = pc.cfg; Rinv = np.linalg.inv(self.rest[pc.part])
        U = (Rinv[:3, :3] @ pc.V.T).T + Rinv[:3, 3]          # part space
        mode = cfg['mode']
        if mode == 'root':
            root = np.array(cfg.get('root', (0, 0, 0)), float)
            T = np.linalg.norm(U - root, axis=1)
            A = U[:, 0] if cfg.get('across', 'x') == 'x' else U[:, 1]
            cyc = False
        elif mode == 'radial':
            ctr = np.array(cfg.get('center', (U[:, 0].mean(), U[:, 1].mean())), float)
            ax = cfg.get('axis', 'z')
            T = U[:, 2].max() - U[:, 2] if ax == 'z' else U[:, 1] - U[:, 1].min()
            A = np.arctan2(U[:, 0] - ctr[0], -(U[:, 1] - ctr[1]))   # 0 = front (-Y), +pi/2 = +X (left)
            cyc = True
        else:  # sheet
            T = U[:, 2].max() - U[:, 2]
            A = U[:, 0]
            cyc = False
        C, Rn = cfg['cols'], cfg['rows']
        # columns at quantiles of the across coordinate (every column has vertices; gaps such as an open coat
        # front end up between two columns that are NOT linked: link distance is checked below)
        if cyc:
            srt = np.sort(A); gaps = np.diff(np.concatenate([srt, [srt[0] + 2 * math.pi]]))
            k = int(np.argmax(gaps)); start = srt[(k + 1) % len(srt)]
            Aw = (A - start) % (2 * math.pi)
            big_gap = gaps[k] > 0.5
            cyc = not big_gap
        else:
            Aw = A
        acol = np.quantile(Aw, (np.arange(C) + 0.5) / C)
        t0, t1 = T.min(), T.max(); trow = np.linspace(t0, t1, Rn)
        # rest particle positions: kernel average in (across, t) normalised space
        sa = max((acol[-1] - acol[0]) / max(C - 1, 1), 1e-3); st = max((t1 - t0) / max(Rn - 1, 1), 1e-3)
        P = np.zeros((C, Rn, 3))
        for c in range(C):
            da = (Aw - acol[c]) / sa
            if cyc:
                per = 2 * math.pi / sa; da = (da + per / 2) % per - per / 2
            for r in range(Rn):
                d2 = da ** 2 + ((T - trow[r]) / st) ** 2
                w = np.exp(-d2 / 0.5)
                if w.sum() < 1e-3:
                    w = np.exp(-(d2 - d2.min()) / 0.5)
                P[c, r] = (w[:, None] * pc.V).sum(0) / w.sum()
        pc.P0 = P; pc.cyc = cyc
        # bind each vertex: bilinear over (column, row)
        if cyc:
            per = 2 * math.pi
            x = np.interp(Aw, np.concatenate([acol - per, acol, acol + per]),
                          np.arange(-C, 2 * C, dtype=float))
        else:
            x = np.interp(Aw, acol, np.arange(C, dtype=float))
        y = np.interp(T, trow, np.arange(Rn, dtype=float))
        c0 = np.floor(x).astype(int); wc = x - c0; r0 = np.clip(np.floor(y).astype(int), 0, Rn - 2); wr = np.clip(y - r0, 0, 1)
        if cyc:
            c1 = (c0 + 1) % C; c0 = c0 % C
        else:
            c0 = np.clip(c0, 0, C - 1); c1 = np.clip(c0 + 1, 0, C - 1); wc = np.where(c0 == c1, 0, wc)
        pc.bind = [(c0, r0, (1 - wc) * (1 - wr)), (c1, r0, wc * (1 - wr)), (c0, r0 + 1, (1 - wc) * wr), (c1, r0 + 1, wc * wr)]
        F0 = self._node_frames(P, cyc)
        pc.local = [np.einsum('nji,nj->ni', F0[c, r], pc.V - P[c, r]) for c, r, _ in pc.bind]
        # constraint rest lengths
        pc.Lrow = np.linalg.norm(P[:, 1:] - P[:, :-1], axis=2)
        nxt = np.roll(P, -1, axis=0) if cyc else P[1:]
        Lc = np.linalg.norm(nxt - (P if cyc else P[:-1]), axis=2)
        pc.Lcol = Lc
        # an across link only if the two columns are really neighbours (not across an open front / slit)
        lim = 2.5 * np.median(Lc) + 1e-6
        pc.colok = (Lc < lim)
        npin = max(1, int(round(cfg['pin'] * (Rn - 1))) + 1)
        pc.pinned = np.zeros(Rn, bool); pc.pinned[:npin] = True
        s0, s1 = cfg['stiff']; u = np.clip((np.arange(Rn) - npin + 1) / max(Rn - npin, 1), 0, 1)
        pc.k = s0 * (s1 / s0) ** u                               # geometric falloff root -> tip
        pc.Ppart = np.einsum('ij,crj->cri', Rinv[:3, :3], P) + Rinv[:3, 3]   # particle rest in part space
        self.report.append(f'{pc.obj.name}: {C}x{Rn} strands, {len(pc.V)} verts, mode {mode}, cyclic {cyc}')

    @staticmethod
    def _node_frames(P, cyc):
        along = np.zeros_like(P)
        along[:, :-1] = P[:, 1:] - P[:, :-1]; along[:, -1] = P[:, -1] - P[:, -2]
        if cyc:
            across = np.roll(P, -1, axis=0) - np.roll(P, 1, axis=0)
        else:
            across = np.zeros_like(P)
            across[1:-1] = P[2:] - P[:-2]; across[0] = P[1] - P[0]; across[-1] = P[-1] - P[-2]
            if P.shape[0] == 1:
                across[:] = np.array([1.0, 0, 0])
        return _frames_from(along, across)

    # ---------------------------------------------------------------- simulation
    def _collide(self, X, f, parts, margin, T=None):
        """Push particles out of the R6 boxes. The exit face is the one on the side of the particle's TARGET (where
        the cloth was modelled): a coat point squeezed by a leg never pops out on the wrong side and gets trapped."""
        for part in parts:
            if part not in self.tracks:
                continue
            M = self._part_at(part, f); R = M[:3, :3]; t = M[:3, 3]
            L = (X - t) @ R                                        # world -> part (R orthonormal)
            h = np.array(R6_BOX[part]) + margin
            inside = np.all(np.abs(L) < h, axis=1)
            if not inside.any():
                continue
            Li = L[inside]; pen = h - np.abs(Li)
            ax = np.argmin(pen, axis=1); idx = np.arange(len(Li)); sgn = np.sign(Li[idx, ax] + 1e-9)
            if T is not None:
                LT = ((T - t) @ R)[inside]; ex = np.abs(LT) / h          # target outside the box: leave on its side
                out = ex.max(axis=1) > 1.0
                axT = np.argmax(ex, axis=1)
                ax = np.where(out, axT, ax); sgn = np.where(out, np.sign(LT[idx, axT] + 1e-9), sgn)
            Li[idx, ax] = sgn * h[ax]
            L[inside] = Li
            X[:] = L @ R.T + t
        return X

    def run(self, cache_dir, report=None):
        os.makedirs(cache_dir, exist_ok=True)
        dt = 1.0 / (self.fps * self.substeps); g = np.array([0, 0, -196.2 / 6.0])  # Roblox gravity, softened ~1/6
        for pc in self.pieces:
            self._layout(pc)
        for pc in self.pieces:
            cfg = pc.cfg; C, Rn = pc.P0.shape[:2]
            def target(f):
                M = self._part_at(pc.part, f)
                return np.einsum('ij,crj->cri', M[:3, :3], pc.Ppart) + M[:3, 3]
            X = target(0.0); Xp = X.copy(); out = []
            drag = cfg['drag']; grav = g * cfg['gravity']
            for fi in range(self.frames):
                for s in range(self.substeps):
                    f = fi - 1 + (s + 1) / self.substeps if fi > 0 else 0.0
                    T = target(f)
                    vel = (X - Xp) * (1 - drag)
                    Xp = X.copy()
                    acc = np.broadcast_to(grav, X.shape).copy()
                    if self.wind is not None:
                        acc += self.wind(f / self.fps, X.reshape(-1, 3)).reshape(X.shape) / cfg.get('mass', 1.0)
                    X = X + vel + acc * dt * dt
                    X += (T - X) * pc.k[None, :, None]               # shape memory, soft toward the tips
                    X[:, pc.pinned] = T[:, pc.pinned]
                    for _ in range(self.iters):
                        # inextensible strands (root -> tip, the root side is heavier when pinned)
                        for r in range(1, Rn):
                            d = X[:, r] - X[:, r - 1]; L = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
                            corr = d * (1 - pc.Lrow[:, r - 1:r] / L)
                            if pc.pinned[r - 1]:
                                X[:, r] -= corr
                            else:
                                X[:, r] -= corr * 0.5; X[:, r - 1] += corr * 0.5
                        if cfg['link']:                              # cloth: columns may come closer, not apart
                            nxt_idx = np.roll(np.arange(C), -1) if pc.cyc else np.arange(1, C)
                            cur_idx = np.arange(C) if pc.cyc else np.arange(C - 1)
                            d = X[nxt_idx] - X[cur_idx]; L = np.linalg.norm(d, axis=2, keepdims=True) + 1e-9
                            over = np.maximum(L - pc.Lcol[..., None] * 1.04, 0) / L
                            corr = d * over * 0.5 * pc.colok[..., None]
                            corr[:, pc.pinned] = 0
                            np.add.at(X, cur_idx, corr); np.add.at(X, nxt_idx, -corr)
                        flat = X.reshape(-1, 3)
                        Tf = T.reshape(-1, 3)
                        self._collide(flat, f, pc.collide, cfg['margin'], Tf)
                        above = Tf[:, 2] > self.ground + 0.05        # no ground while the actor is under it
                        flat[above, 2] = np.maximum(flat[above, 2], self.ground)
                        X = flat.reshape(X.shape)
                        X[:, pc.pinned] = T[:, pc.pinned]
                out.append(self._skin(pc, X))
            self._write_pc2(pc, np.array(out, np.float32), cache_dir)
        if report:
            open(report, 'w').write('\n'.join(self.report) + '\n')
        return self.report

    def _skin(self, pc, X):
        F = self._node_frames(X, pc.cyc)
        V = np.zeros_like(pc.V)
        for (c, r, w), loc in zip(pc.bind, pc.local):
            V += w[:, None] * (X[c, r] + np.einsum('nij,nj->ni', F[c, r], loc))
        return V

    def _write_pc2(self, pc, frames, cache_dir):
        """Vertices are written in WORLD space: the object is unparented and set to identity."""
        o = pc.obj; path = os.path.join(cache_dir, o.name.replace(':', '_').replace(' ', '_') + '.pc2')
        with open(path, 'wb') as fh:
            fh.write(struct.pack('<12siiffi', b'POINTCACHE2\0', 1, frames.shape[1], 0.0, 1.0, frames.shape[0]))
            fh.write(frames.astype('<f4').tobytes())
        o.parent = None; o.matrix_world = Matrix.Identity(4)
        # mesh in world rest coordinates so that the cache frames and the mesh agree
        for v, p in zip(o.data.vertices, pc.V):
            v.co = Vector(p)
        m = o.modifiers.new('secondary', 'MESH_CACHE'); m.cache_format = 'PC2'; m.filepath = path
        m.frame_start = 1.0; m.frame_scale = 1.0; m.forward_axis = 'POS_Y'; m.up_axis = 'POS_Z'
        lim = np.abs(frames - pc.V[None]).max()
        self.report.append(f'  {o.name}: cache {os.path.basename(path)} max offset from rest {lim:.2f}')
