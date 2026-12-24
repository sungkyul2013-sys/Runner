"""Hands for extreme close-ups: photoscanned hands made posable. The skin keeps every crease of the scan; fingers bend about joints found inside the mesh.
Units: metres. A pose is {finger: (flex at knuckle, spread, flex middle, flex end)} in degrees, thumb: (oppose, spread, middle, end)."""
import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
R0 = '/tmp/claude-0/s/673020358756/scratchpad'
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
FINGERS = ('thumb', 'index', 'middle', 'ring', 'little')
# distance from the tip over the skin to the joints, millimetres, for a hand 190 mm long: end, middle, knuckle
REACH = dict(thumb=(33, 66, 112), index=(26, 50, 92), middle=(27, 55, 101), ring=(27, 52, 95), little=(23, 42, 76))
SCANS = {
    'grip': dict(file='raw_4373.npz', mm=38.7, tips=dict(thumb=(3.499, -12.061, -7.710), index=(2.639, -11.061, -6.962), middle=(2.285, -10.443, -7.812), ring=(3.276, -10.752, -8.354), little=(3.195, -11.961, -9.085)), wrist=(2.447, -14.031, -10.561), left=True),
    'open': dict(file='raw_40f7.npz', mm=1., tips=dict(thumb=(33.6, -11.0, 62.3), index=(-20.4, -16.5, 89.2), middle=(-49., -17., 79.), ring=(-60.8, -22.5, 57.0), little=(-72.5, -15.3, 16.6)), wrist=(60., -5., -70.), left=False)}


def rotvec(X, c, ax, ang):
    """Turn every point about one axis by its own angle (radians)."""
    q = X - c; ca, sa = np.cos(ang)[:, None], np.sin(ang)[:, None]; return c + q * ca + np.cross(ax, q) * sa + ax * (q @ ax)[:, None] * (1 - ca)


class Hand:
    def __init__(s, which='open', cache=True):
        c = SCANS[which]; s.which, s.left = which, c['left']; p = f'{R0}/work/scanhand_{which}.npz'
        if cache and os.path.exists(p): z = np.load(p, allow_pickle=True); [setattr(s, k, z[k]) for k in ('V', 'F', 'D', 'joints', 'axes', 'own', 'cav', 'cav2', 'nail', 'nuv', 'tips', 'reach', 'frame', 'wrist')]; s.graph(); return
        z = np.load(f"{R0}/work/{c['file']}"); V, F = z['V'].astype(float) * c['mm'], z['F']; q = np.round(V * 50).astype(np.int64); _, i, inv = np.unique(q, axis=0, return_index=True, return_inverse=True); V = V[i]; F = inv.ravel()[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
        # keep the one connected piece
        from scipy.sparse.csgraph import connected_components as cc
        n = len(V); A = coo_matrix((np.ones(len(F) * 3), (F.ravel(), np.roll(F, -1, 1).ravel())), (n, n)); _, lab = cc(A, False); b = np.bincount(lab).argmax(); k = lab == b; inv = np.full(n, -1); inv[k] = np.arange(k.sum()); F = inv[F[k[F].all(1)]]; V = V[k]; s.V, s.F = V * .001, F; s.graph(); t = cKDTree(V); s.tips = np.array([t.query(np.array(c['tips'][f]) * c['mm'])[1] for f in FINGERS])
        N = s.normals(s.V); w = t.query(np.array(c['wrist']) * c['mm'])[1]
        for r in range(3):          # slide each seed to the true end of its finger: the farthest point from the wrist nearby
            dw = dijkstra(s.A, indices=w)
            for j in range(5): near = np.array(t.query_ball_point(V[s.tips[j]], 9.)); s.tips[j] = near[np.argmax(dw[near] * 1000 + 0)]
        s.D = dijkstra(s.A, indices=s.tips) * 1000; size = np.linalg.norm(V[s.tips[2]] - V[w]) / 178.; s.reach = np.array([REACH[f] for f in FINGERS]) * size; print(which, 'verts', n, '->', len(V), 'size', round(size, 3))
        s.own = s.D.argmin(0); s.bones(); s.relief(); s.nails()
        np.savez(p, **{k: getattr(s, k) for k in ('V', 'F', 'D', 'joints', 'axes', 'own', 'cav', 'cav2', 'nail', 'nuv', 'tips', 'reach', 'frame', 'wrist')})

    def graph(s):
        F, V = s.F, s.V; e = np.unique(np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1), axis=0); w = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1) + 1e-9; n = len(V); s.E = e; s.A = coo_matrix((np.r_[w, w], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); B = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); s.L = csr_matrix((B.data / np.repeat(np.maximum(np.diff(B.indptr), 1), np.diff(B.indptr)), B.indices, B.indptr), (n, n))

    def normals(s, V):
        F = s.F; f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); return nrm(np.stack([np.bincount(F.ravel(), np.repeat(f[:, k], 3), minlength=len(V)) for k in range(3)], 1))

    def smooth(s, X, n):
        for _ in range(n): X = .5 * X + .5 * (s.L @ X)
        return X

    def bones(s):
        """Joint centres on the middle line of each finger. Knuckles lie deeper than the web, so they are found by following the first bone back into the palm."""
        V = s.V * 1000; c = SCANS[s.which]; W = V[cKDTree(V).query(np.array(c['wrist']) * c['mm'], k=1)[1]]; s.joints = np.zeros((5, 4, 3)); s.axes = np.zeros((5, 3, 3)); Q = {}
        ring = lambda j, r: V[(np.abs(s.D[j] - r) < 1.8) & (s.own == j)].mean(0)
        for j in range(5):
            e, m = s.reach[j][:2]; Q[j] = (V[s.tips[j]], ring(j, e), ring(j, m), ring(j, m + (13. if j else 5.)), ring(j, 5.))
        cut = V[(s.D.min(0) > s.D.min(0).max() - 22.)]; W = cut.mean(0); J = np.zeros((5, 4, 3))
        for j in range(1, 5): t, e, m, b, _ = Q[j]; d = nrm(b - m); J[j] = [t, e, m, m + d * (s.reach[j][2] - s.reach[j][1]) * (1.02)]
        n = nrm(np.cross(J[1, 3] - W, J[4, 3] - W)); mid = J[1:, 3].mean(0); tipm = J[1:, 0].mean(0); n = n if (V[s.tips[0]] - mid) @ n > 0 else -n      # out of the palm, on the side of the thumb's reach
        fw = nrm(mid - W); lat = nrm(np.cross(n, fw)); lat = lat if (V[s.tips[0]] - W) @ lat > 0 else -lat; s.frame = np.array([lat, fw, n]); s.wrist = W / 1000
        t, e, m, b, _ = Q[0]; J[0] = [t, e, m, m + 45. * nrm(W + lat * 13. + fw * 8. - m)]
        for j in range(5):
            t, e, m, k = J[j]; f = nrm(m - k); v = np.cross(k - m, e - m) + np.cross(m - e, t - e); base = nrm(np.cross(n, f)) if j else nrm(np.cross(fw, f)); base = base if np.cross(base, f) @ n > 0 or not j else -base
            if j: v = v if v @ base > 0 else -v; a = nrm(nrm(v) * min(np.linalg.norm(v) / 700., 1.) + base * .8); a = nrm(a - f * (a @ f) * .5)
            else: v = v if np.cross(v, e - m) @ (-lat * .7 + n * .3) > 0 else -v; a = nrm(v)
            s.axes[j] = a; ang = lambda a_, b_: float(np.degrees(np.arccos(np.clip(nrm(a_) @ nrm(b_), -1, 1)))); print(f'{FINGERS[j]:7s} knuckle', k.round(1), 'axis in hand frame (thumb side, forward, out of palm)', (s.frame @ a).round(2), 'bends', round(ang(e - m, m - k), 1), round(ang(t - e, e - m), 1))
        s.joints = J / 1000

    def relief(s):
        """Creases and pores as numbers: how deep each point lies below its neighbourhood (mm), fine and broad."""
        N = s.normals(s.V); a = s.smooth(s.V, 6); b = s.smooth(a, 60); s.cav = ((a - s.V) * N).sum(1) * 1000; s.cav2 = ((b - s.V) * N).sum(1) * 1000

    NAIL = dict(thumb=(7.2, 1.2, 15.5), index=(5.5, 1.0, 12.2), middle=(5.8, 1.0, 12.8), ring=(5.4, 1.0, 12.2), little=(4.4, .9, 10.2))       # half width, front and back edge behind the tip, mm
    def nails(s):
        """Coordinates on every nail: nuv = (across -1 .. 1, along 0 at the cuticle .. 1 at the free edge); nail = finger number + 1 on the back of a fingertip."""
        s.nail = np.zeros(len(s.V)); s.nuv = np.full((len(s.V), 2), 9.); N = s.normals(s.smooth(s.V, 12)); size = s.reach[1][0] / REACH['index'][0]
        for j, fn in enumerate(FINGERS):
            Jt, Je, Jm, Jk = s.joints[j]; k = np.nonzero((s.own == j) & (s.D[j] < 30 * size))[0]; f = nrm(Jt - Je); X = s.V[k]
            # the pad is the rounder, softer side; the nail plate the flattest patch on the other
            ax = s.axes[j][2]; pad = nrm(np.cross(ax, f)); q = X - X[(X @ f) > np.percentile(X @ f, 40)].mean(0); l = nrm(np.cross(f, pad)); back = N[k] @ -pad; tip = (X @ f).max(); a = (tip - X @ f) * 1000 / size; w, a0, a1 = s.NAIL[fn]; r = back > .55; c = np.median((X @ l)[r & (a > 3) & (a < 11)]); b = ((X @ l) - c) * 1000 / size; g = back > .05; q = s.cav[k][g]; ag, bg = a[g], b[g]; best = (-9,)
            for dc in np.arange(-2.8, 2.81, .35):       # slide the outline until it lies in the groove the scan has around the nail
                for kw in (.84, .92, 1., 1.08, 1.16):
                    for ka in (.86, .95, 1.04, 1.13, 1.22, 1.31):
                        for rt in (-.14, 0., .14):
                            u_, v_ = (bg - dc) + rt * (ag - 6.), 1 - (ag - a0) / (a1 * ka - a0); r = (np.abs(u_ / (w * kw)) ** 4 + np.abs(v_ * 2 - 1) ** 3.4) ** .27; e = np.abs(r - 1.03) < .07; m_ = r < .82; e = e & (v_ < .8)
                            if e.sum() > 12 and m_.sum() > 30: sc = q[e].mean() - .6 * np.abs(q[m_]).mean() - .004 * abs(dc) - .02 * abs(ka - 1); best = max(best, (sc, dc, kw, ka, rt))
            sc, dc, kw, ka, rt = best; s.nail[k[g]] = j + 1; s.nuv[k[g]] = np.c_[((bg - dc) + rt * (ag - 6.)) / (w * kw), 1 - (ag - a0) / (a1 * ka - a0)]; print(fn, 'nail', np.round(best, 2).tolist())

    def pose(s, P=None, **kw):
        """Returns the posed vertices (metres, scan frame). Fingers: (knuckle, spread, middle, end). Thumb: (across the palm, closing towards the index, middle, end)."""
        P = {**(P or {}), **kw}; X = s.V.copy(); J = s.joints; lat, fw, n = s.frame
        for j, f in enumerate(FINGERS):
            if f not in P: continue
            k, sp, m, e = np.radians(np.asarray(P[f], float)); r = s.reach[j]; d = s.D[j]; other = np.min(np.delete(s.D, j, 0), 0); Jt, Je, Jm, Jk = J[j]; ax = s.axes[j]; q = s.V - Jk; u = nrm(Jm - Jk); L = np.linalg.norm(Jm - Jk); al = q @ u; mem = s.own == j; wE = (1 - ss(r[0] - 7, r[0] + 7, d)) * mem; wM = (1 - ss(r[1] - 10, r[1] + 10, d)) * mem
            if j: off = np.linalg.norm(q - np.outer(np.clip(al, 0, L), u), axis=1); wK = ss(-.012, .016, al) * np.maximum(ss(-9., 6., other - d) * (d < r[2] + 8), 0) * (1 - ss(.014, .024, off) * (al < L * .55))
            else: off = np.linalg.norm(q - np.outer(np.clip(al, 0, L), u), axis=1); wK = ss(-.014, .020, al) * (1 - ss(.012, .040, off) * (d > r[1])) * (1 - ss(-4., 26., d - other)); wK = np.maximum(wK, (d < r[1]).astype(float))
            if not j: wK = s.smooth(wK, 60)
            else: wK = s.smooth(wK, 25)
            X = rotvec(X, Je, ax[2], e * wE); X = rotvec(X, Jm, ax[1], m * wM)
            if j: X = rotvec(X, Jk, ax[0], k * wK); X = rotvec(X, Jk, n, sp * wK)
            else: X = rotvec(X, Jk, fw * (1 if np.cross(fw, lat) @ n > 0 else -1), k * wK); X = rotvec(X, Jk, n * (1 if np.cross(n, lat) @ fw > 0 else -1), sp * wK)
        return X


    def pad(s, f, X=None, at=11.5):
        """The soft point of a fingertip and the way it faces, on posed vertices X."""
        j = FINGERS.index(f); X = s.V if X is None else X; k = np.nonzero((s.own == j) & (np.abs(s.D[j] - at) < 2.2))[0]; Jt, Je, Jm, Jk = s.joints[j]; face = nrm(np.cross(s.axes[j][2], nrm(Jt - Je))); q = (s.V[k] - s.V[k].mean(0)) @ face; b = k[np.argsort(-q)[:14]]; N = s.normals(X); return X[b].mean(0), nrm(N[b].mean(0)), b

    LIMIT = {'finger': ((-25, 70), (-9, 9), (-18, 75), (-12, 40)), 'thumb': ((-12, 42), (-14, 34), (-16, 34), (-22, 48))}

    def pinch(s, base=None, fingers=('thumb', 'index'), gap=.0, at=11.5, face=2.2, keep=.05, start=None, extra=None):
        """Bend thumb and finger(s) until their pads meet with `gap` metres between them, inside what human joints allow. Returns the pose."""
        import copy; from scipy.optimize import least_squares
        base = {k: list(map(float, v)) for k, v in (base or {}).items()}; [base.setdefault(f, [0., 0., 0., 0.]) for f in FINGERS]; nm = list(fingers); x0 = np.concatenate([base[f] for f in nm]); lim = np.concatenate([np.array(s.LIMIT['thumb' if f == 'thumb' else 'finger'], float) for f in nm]); sub = {f: s.pad(f, at=at)[2] for f in nm}
        ids = np.unique(np.concatenate([np.nonzero((s.own == FINGERS.index(f)) & (s.D[FINGERS.index(f)] < 26))[0] for f in nm])); small = copy.copy(s); small.V = s.V[ids]; small.D = s.D[:, ids]; small.own = s.own[ids]; small.smooth = lambda x, n: x; look = np.full(len(s.V), -1); look[ids] = np.arange(len(ids)); pd = {f: look[sub[f]] for f in nm}; mid = {f: np.nonzero(small.own == FINGERS.index(f))[0] for f in nm}; nb = {f: mid[f][cKDTree(small.V[mid[f]]).query(s.V[sub[f]].mean(0), k=80)[1]] for f in nm}; W = np.concatenate([np.array([1., 2.5, .8, 1.3]) if f != 'thumb' else np.array([1., 1., 1.1, 1.]) for f in nm])
        def facts(x):
            X = small.pose({**base, **{f: x[4 * i:4 * i + 4] for i, f in enumerate(nm)}}); P = {}
            for f in nm: c = X[pd[f]].mean(0); q = X[nb[f]] - X[nb[f]].mean(0); w = np.linalg.svd(q, full_matrices=False)[2][2]; c0 = X[mid[f]].mean(0); P[f] = (c, w if (c - c0) @ w > 0 else -w)
            return P
        def res(x):
            P = facts(x); a, na = P[nm[0]]; r = []
            for f in nm[1:]: b, nb_ = P[f]; m = nrm(na - nb_); r += list((b - a - m * gap) * 1000 * 1.2) + list((na + nb_) * face)
            if extra is not None: r += list(extra(P))
            return np.r_[r, (x - x0) * W * keep]
        lo, hi = lim[:, 0], lim[:, 1]; best = None
        for st in ([np.clip(x0, lo + 1, hi - 1)] if start is None else [np.asarray(start, float)]) + [np.clip(x0 + np.tile([12., 0., 14., 8.], len(nm)), lo + 1, hi - 1)]:
            q = least_squares(res, st, bounds=(lo, hi), diff_step=.02, x_scale=10., max_nfev=40); best = q if best is None or q.cost < best.cost else best
        x = best.x; P = facts(x); a = P[nm[0]]; print('pinch', {f: x[4 * i:4 * i + 4].round(0).astype(int).tolist() for i, f in enumerate(nm)}, 'pads apart mm', [round(float(np.linalg.norm(P[f][0] - a[0])) * 1000, 1) for f in nm[1:]], 'facing', [round(float(np.degrees(np.arccos(np.clip(-P[f][1] @ a[1], -1, 1))))) for f in nm[1:]], 'cost', round(best.cost, 2)); return {**base, **{f: x[4 * i:4 * i + 4].tolist() for i, f in enumerate(nm)}}
