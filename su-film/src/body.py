"""Whole person: GNM body for torso, arms and hands; GNM head (higher fidelity face) welded on the same vertices."""
import sys, os, numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
from perf_fit import rodr, rlog

ex, ey, ez = np.eye(3)
rot = lambda axis, deg: rodr(np.asarray(axis, float) / np.linalg.norm(axis) * np.radians(deg))


def between(a, b):
    """Shortest rotation taking direction a to direction b."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); v = np.cross(a, b); s = np.linalg.norm(v); return np.eye(3) if s < 1e-9 else rodr(v / s * np.arctan2(s, a @ b))


def twist(r, ax):
    """How far rotation r turns about the unit axis ax (swing taken away), radians."""
    v = np.array([r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1]]); w = max(1. + np.trace(r), 1e-9); return 2. * np.arctan2(v @ ax, w)


class Person:
    def __init__(s, body_npz, h2b, head_base, shape=None):
        z = np.load(body_npz, allow_pickle=True); s.names = [str(n) for n in z['joint_names']]; s.par = z['joint_parent_indices']; s.w = z['skinning_weights'].astype(np.float32); s.quads = z['quads']; s.g = dict(zip([str(n) for n in z['vertex_group_names']], z['vertex_groups']))
        T, J = z['template_vertex_positions'].astype(np.float64), z['template_joint_positions'].astype(np.float64); B, JB = z['vertex_identity_basis'], z['joint_identity_basis'].astype(np.float64); s.idn = [str(n) for n in z['identity_names']]; s.uv = z['quad_uvs']
        shape = np.load(os.path.join(os.path.dirname(head_base), '..', f"build_{os.environ['BUILD']}.npy")) if shape is None and os.environ.get('BUILD') else shape; x = np.zeros(len(s.idn)) if shape is None else shape; V = T + np.tensordot(x, B, 1); s.J = J + np.tensordot(x, JB, 1); s.x = x
        h = np.load(head_base); s.h2b = np.load(h2b); s.hv = np.nonzero(s.h2b >= 0)[0]; s.off = s.J[s.names.index('neck')] - s.head_joint0(h); Vh = h['V'].astype(np.float64) + s.off; b = s.h2b[s.hv]; d = Vh[s.hv] - V[b]; s.isHead = np.zeros(len(V), bool); s.isHead[np.nonzero(s.g['head'] > .5)[0]] = True
        # carry the shape difference at the collar smoothly into the torso
        ring = np.unique(s.quads[(s.isHead[s.quads].any(1)) & (~s.isHead[s.quads].all(1))]); rh = ring[s.isHead[ring]]; look = {int(k): i for i, k in enumerate(b)}; rd = np.array([d[look[int(k)]] for k in rh if int(k) in look]); rp = V[[int(k) for k in rh if int(k) in look]]; o = np.nonzero(~s.isHead)[0]; dd, i = cKDTree(rp).query(V[o], k=6); w = np.exp(-dd / .02) + 1e-12; w /= w.sum(1, keepdims=True); V[o] += (rd[i] * w[..., None]).sum(1) * np.exp(-(dd[:, :1] / .09) ** 2); V[b] = Vh[s.hv]; s.V = V; s.wh = s.w[:, np.where(s.h2b >= 0, s.h2b, 0)].astype(np.float64); s.wh[:, s.h2b < 0] = 0; k = s.h2b < 0
        # teeth, tongue and eyes ride on the head joint (their own motion is added by the head model)
        s.wh[s.names.index('head'), k] = 1.
        s.wc = s.w; s.nc = len(s.names); s.own = np.array(s.names)[s.w.argmax(0)]; s.rig = None
        if 'deformation_rig/joint_names' in z.files and os.environ.get('TWIST', '0') == '1': s.helpers(z)
    def helpers(s, z):
        """The body model's own twist bones: a turned arm or forearm shares its turn along its length instead of wringing the shoulder or the wrist.
        Rows 0..nc-1 stay the joints everything else refers to; the rows after them only carry skin."""
        q = 'deformation_rig/'; c, d, f = z[q + 'control_joint_indices'].astype(int), z[q + 'twist_driver_indices'].astype(int), z[q + 'twist_fractions'].astype(float); W = z[q + 'skinning_weights'].astype(np.float32); n = s.nc; ax = z['bone_aligned_template_joint_orientations'].astype(float)[:, :, 2]; use = np.nonzero(d >= 0)[0]; keep = W[:n].copy(); keep[[i for i in use if i < n]] = 0
        s.rig = [(int(c[i]), int(d[i]), ax[c[i]] / np.linalg.norm(ax[c[i]]), float(f[i]) - (1. if c[i] == d[i] else 0.)) for i in use]; s.w = np.concatenate([keep, W[use]]); s.names = s.names + [s.names[c[i]] + f'_t{int(round(f[i] * 4))}' for i in use]; s.par = np.r_[s.par, c[use]]; s.J = np.concatenate([s.J, s.J[c[use]]])
        w = np.zeros((n, W.shape[1]), np.float32); np.add.at(w, c, W); s.wc = w; s.own = np.array(s.names[:n])[w.argmax(0)]; s.wh = s.w[:, np.where(s.h2b >= 0, s.h2b, 0)].astype(np.float64); k = s.h2b < 0; s.wh[:, k] = 0; s.wh[s.names.index('head'), k] = 1.
    def head_joint0(s, h): return np.array([-1e-4, .1338, -.0069]) if 'J' not in h.files else h['J'][0]
    def fk(s, R, root=None):
        """R: {joint: 3x3 local rotation}. Returns global rotations and joint positions."""
        n = len(s.names); G, o = np.empty((n, 3, 3)), np.empty((n, 3)); root = np.zeros(3) if root is None else np.asarray(root, float)
        for j in range(s.nc):
            r = R.get(s.names[j], np.eye(3)); p = s.par[j]
            if p < 0: G[j], o[j] = r, s.J[j] + root
            else: G[j], o[j] = G[p] @ r, G[p] @ (s.J[j] - s.J[p]) + o[p]
        if s.rig:
            for i, (c, d, ax, f) in enumerate(s.rig): r = R.get(s.names[d]); G[s.nc + i] = G[c] if r is None or f == 0 else G[c] @ rodr(ax * f * twist(r, ax) + 1e-12); o[s.nc + i] = o[c]
        return G, o
    def skin(s, V, w, G, o): return np.einsum('jv,jab,vb->va', w, G, V, optimize=True) + np.einsum('jv,ja->va', w, o - np.einsum('jab,jb->ja', G, s.J))
    def verts(s, G, o): return s.skin(s.V, s.w, G, o)
    def head(s, Vh, G, o):
        """Vh: head-model vertices with expression and eye rotation only (neck and head unrotated), head-model frame."""
        return s.skin(Vh + s.off, s.wh, G, o)
    def j(s, n): return s.names.index(n)
    def reach(s, R, side, wrist, pole, root=None, hand=None):
        """Two-bone reach: put the wrist at a world position with the elbow pointing toward `pole`."""
        a, b, c = (s.j(side + k) for k in ('_arm', '_elbow', '_hand')); G, o = s.fk(R, root); P, u0, f0 = o[a], s.J[b] - s.J[a], s.J[c] - s.J[b]; Lu, Lf = np.linalg.norm(u0), np.linalg.norm(f0); t = np.asarray(wrist, float) - P; D = min(np.linalg.norm(t), (Lu + Lf) * .998); td = t / np.linalg.norm(t); cosA = (Lu ** 2 + D ** 2 - Lf ** 2) / (2 * Lu * D); pl = np.asarray(pole, float) - P; pl = pl - td * (pl @ td); pl /= np.linalg.norm(pl); E = P + td * Lu * cosA + pl * Lu * np.sqrt(max(1 - cosA ** 2, 0)); W = P + td * D
        gu = between(u0, E - P); gf = between(gu @ f0, W - E) @ gu; Gp = G[s.par[a]]; R = dict(R); R[side + '_arm'] = Gp.T @ gu; R[side + '_elbow'] = gu.T @ gf
        if hand is not None: R[side + '_hand'] = gf.T @ hand
        return R


def shape_solve(z, target, lam=1.):
    """Find a body build from a few girths. target: {(y0,y1,axis): multiplier}; arms and legs use joint names."""
    T = z['template_vertex_positions'].astype(np.float64); B = z['vertex_identity_basis']; w = z['skinning_weights']; n = [str(k) for k in z['joint_names']]; J0, JB = z['template_joint_positions'].astype(np.float64), z['joint_identity_basis'].astype(np.float64); rows, rhs = [], []
    for k, v in target.items():
        if k[0] == 'slab':
            _, y0, y1, ax = k; m = (T[:, 1] > y0) & (T[:, 1] < y1) & (w[[n.index(q) for q in n if any(t in q for t in ('arm', 'elbow', 'hand'))]].sum(0) < .2); i = np.nonzero(m)[0]; hi, lo = i[np.argmax(T[i, ax])], i[np.argmin(T[i, ax])]; rows.append(B[:, hi, ax] - B[:, lo, ax]); rhs.append((T[hi, ax] - T[lo, ax]) * (v - 1))
        elif k[0] == 'girth':
            _, a, b, f = k; a, b = n.index(a), n.index(b); c = J0[a] * (1 - f) + J0[b] * f; d = J0[b] - J0[a]; L = np.linalg.norm(d); d /= L; q = T - c; al = q @ d; m = (np.abs(al) < .012) & (w[a] > .5); r = q[m] - al[m][:, None] * d; r0 = np.linalg.norm(r, axis=1); u = r / r0[:, None]; rows.append(np.einsum('ivk,vk->i', B[:, m], u) / m.sum()); rhs.append(r0.mean() * (v - 1))
        elif k[0] == 'bone': _, a, b = k; a, b = n.index(a), n.index(b); d = J0[b] - J0[a]; L = np.linalg.norm(d); rows.append((JB[:, b] - JB[:, a]) @ (d / L)); rhs.append(L * (v - 1))
    A, y = np.array(rows, np.float64) * 1000, np.array(rhs) * 1000; return np.linalg.solve(A.T @ A / 1.5 ** 2 + lam * np.eye(A.shape[1]), A.T @ y / 1.5 ** 2)


_LR = lambda a, b, v: {('bone', f'{q}_{a}', f'{q}_{b}'): v for q in ('left', 'right')}
_GI = lambda a, b, f, v: {('girth', f'{q}_{a}', f'{q}_{b}', f): v for q in ('left', 'right')}
SOLDIER = {('slab', 1.18, 1.24, 0): 1.02, ('slab', 1.18, 1.24, 2): .885, ('slab', 1.29, 1.32, 2): 1.0, ('slab', 1.03, 1.07, 0): .955, ('slab', 1.03, 1.07, 2): .86, ('slab', .95, .98, 0): .93, ('slab', .95, .98, 2): .90, ('slab', .86, .92, 0): .90, ('slab', .86, .92, 2): .885, ('bone', 'spine_1', 'spine_2'): 1., ('bone', 'spine_2', 'spine_3'): 1., ('bone', 'spine_3', 'neck'): 1., ('bone', 'neck', 'head'): 1., ('bone', 'hips', 'spine_1'): 1., **_LR('shoulder', 'arm', 1.06), **_LR('arm', 'elbow', 1.01), **_LR('elbow', 'hand', 1.01), **_LR('leg', 'knee', 1.02), **_LR('knee', 'foot', 1.02), **_GI('arm', 'elbow', .5, 1.03), **_GI('arm', 'elbow', .2, 1.03), **_GI('elbow', 'hand', .4, 1.02), **_GI('leg', 'knee', .4, .91), **_GI('knee', 'foot', .3, .96)}      # a lean young man of 1953
BUILD = dict(soldier=SOLDIER,
    mother={('slab', 1.18, 1.24, 0): .86, ('slab', 1.18, 1.24, 2): .88, ('slab', 1.03, 1.07, 0): .80, ('slab', 1.03, 1.07, 2): .80, ('slab', .86, .92, 0): .93, ('bone', 'left_shoulder', 'left_arm'): .92, ('bone', 'right_shoulder', 'right_arm'): .92, ('girth', 'left_arm', 'left_elbow', .5): .76, ('girth', 'right_arm', 'right_elbow', .5): .76, ('girth', 'left_elbow', 'left_hand', .4): .80, ('girth', 'right_elbow', 'right_hand', .4): .80, ('girth', 'left_leg', 'left_knee', .4): .88, ('girth', 'right_leg', 'right_knee', .4): .88},
    son={('slab', 1.18, 1.24, 0): .86, ('slab', 1.18, 1.24, 2): .80, ('slab', 1.03, 1.07, 0): .80, ('slab', 1.03, 1.07, 2): .76, ('slab', .86, .92, 0): .88, ('bone', 'left_shoulder', 'left_arm'): .97, ('bone', 'right_shoulder', 'right_arm'): .97, ('girth', 'left_arm', 'left_elbow', .5): .76, ('girth', 'right_arm', 'right_elbow', .5): .76, ('girth', 'left_elbow', 'left_hand', .4): .82, ('girth', 'right_elbow', 'right_hand', .4): .82, ('girth', 'left_leg', 'left_knee', .4): .84, ('girth', 'right_leg', 'right_knee', .4): .84})
