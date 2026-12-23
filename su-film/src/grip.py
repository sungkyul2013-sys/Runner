"""After the embrace is solved, every finger is bent on its own until its pads lie on the other's back, neck or cloth.
python grip.py paths.json hug.npz clothes.npz|- out.npz   (- = not dressed yet)"""
import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scipy.spatial import cKDTree
import body, hug, headmesh as hm
from acts import hand_rest
from body import rot

FING = ('index', 'middle', 'ring', 'pinky'); PRIOR = dict(index=10., middle=14., ring=18., pinky=24.)


def run(p, H, C, log=print):
    own = np.array(p.names)[p.w.argmax(0)]; N0 = hm.normals(p.V, p.quads); out = {k: H[k] for k in H.files}; T = hug.TURN; both = ('south', 'north'); V = {k: H[k + '_V'].astype(float) for k in both}; R = {k: {n: H[k + '_R'][i].copy() for i, n in enumerate(p.names)} for k in both}; root = {k: H[k + '_root'].astype(float) for k in both}
    for me, ot in (both, both[::-1]):
        tr = cKDTree(V[ot]); No = hm.normals(V[ot], p.quads); bare = p.isHead | np.array(['hand' in n for n in own]); over = np.where(bare, .0052, .0125)          # room the cloth takes there
        if C is not None: X = np.concatenate([C[f'{ot}_{q}_X'] for q in ('jacket', 'trousers')]).astype(float); dc, ic = cKDTree(X).query(V[ot], distance_upper_bound=.030); over = np.where(np.isfinite(dc), np.minimum(dc, .012) + .0045, .0022)
        def world(ids):
            G, o = p.fk(R[me], root[me]); v = p.skin(p.V[ids], p.w[:, ids].astype(float), G, o); return v @ T if me == 'north' else v
        def gap(v): d, i = tr.query(v, k=3); s = ((v[:, None] - V[ot][i]) * No[i]).sum(2).mean(1); return np.where((s < 0) | (d[:, 0] < .02), s, d[:, 0]) - over[i[:, 0]]
        for sd in ('left', 'right'):
            sg = 1 if sd == 'left' else -1; ax = np.array([.70, 0, .71 * sg]); u = hand_rest(p, sd)[:, 1]
            for f in FING:
                nm = [f'{sd}_hand_{f}_{k}' for k in (1, 2, 3)]; pad = [np.nonzero((own == n) & (N0 @ -u > .35))[0] for n in nm]; ids = np.concatenate(pad); cut = np.r_[0, np.cumsum([len(q) for q in pad])]; base = [R[me][n].copy() for n in nm]; best = (1e9,)
                def cost(a, b):
                    for n, B, w in zip(nm, base, (a, b, .62 * b)): R[me][n] = B @ rot(ax, w + 1e-6)
                    g = gap(world(ids)); m = np.array([np.percentile(g[cut[k]:cut[k + 1]], 12) for k in range(3)]) * 1000; return float((np.where(m > 0, m / 5., -m / 1.2) ** 2 * [.5, 1., 1.5]).sum() + ((a - .3 * PRIOR[f]) / 38) ** 2 + ((b - PRIOR[f]) / 42) ** 2), m
                for a in range(-24, 73, 8):
                    for b in range(-16, 81, 8): c, m = cost(a, b); best = (c, a, b, m) if c < best[0] else best
                _, a0, b0, _ = best
                for a in np.arange(a0 - 6, a0 + 7, 2.): 
                    for b in np.arange(b0 - 6, b0 + 7, 2.): c, m = cost(a, b); best = (c, a, b, m) if c < best[0] else best
                cost(best[1], best[2]); log(f'{me:5s} {sd:5s} {f:6s} bend {best[1]:5.0f} {best[2]:5.0f}   pads above cloth mm {best[3].round(1)}')
        G, o = p.fk(R[me], root[me]); v = p.verts(G, o)
        if me == 'north': v = v @ T; o = o @ T; G = np.einsum('ij,njk->nik', T, G)
        V[me] = v; out |= {me + '_V': v, me + '_G': G, me + '_o': o, me + '_R': np.array([R[me].get(n, np.eye(3)) for n in p.names])}
    for a, b in (both, both[::-1]): d = hug.Field.exact(V[b], hm.normals(V[b], p.quads), V[a]) * 1000; log(a, 'deepest inside', b, f'{max(0, -d.min()):.1f} mm')
    return out


if __name__ == '__main__':
    Q = json.load(open(sys.argv[1])); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); np.savez(sys.argv[4], **run(p, np.load(sys.argv[2]), None if sys.argv[3] == '-' else np.load(sys.argv[3]), lambda *a: print(*a, flush=True)))
