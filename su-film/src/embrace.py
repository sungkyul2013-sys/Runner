"""Find how two people put their arms round each other without passing through one another: open-arm poses and timing are searched,
every moment of the movement is measured on the real skin. python embrace.py paths.json hug.npz seconds seed"""
import os, sys, json, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scipy.spatial import cKDTree
import body, uniform, headmesh as hm
T = np.diag([-1., 1., -1.])


class Search:
    def __init__(s, p, H):
        s.p, s.H = p, H; own = np.array(p.names)[p.w.argmax(0)]; r = np.random.default_rng(0); arm = np.array([any(t in q for t in ('arm', 'elbow', 'hand')) for q in own]) & ~p.isHead; fine = np.array([any(t in q for t in ('index', 'middle', 'ring', 'pinky', 'thumb')) for q in own]); near = p.V[:, 1] > .35; s.ids = np.sort(np.r_[r.permutation(np.nonzero(arm & ~fine)[0])[:1500], r.permutation(np.nonzero(arm & fine)[0])[:500], r.permutation(np.nonzero(~arm & near & (~p.isHead | (np.abs(p.V[:, 0]) < .10)))[0])[:5000]]); s.arm = arm[s.ids]; s.w = p.w[:, s.ids].astype(np.float64); s.V = p.V[s.ids]; s.N = hm.normals(p.V, p.quads)[s.ids]; s.R1 = {k: {n: q for n, q in zip(p.names, H[k + '_R'])} for k in ('south', 'north')}
    def body(s, k, R, r): G, o = s.p.fk(R, r); V = s.p.skin(s.V, s.w, G, o); N = uniform.nrm(np.einsum('jv,jab,vb->va', s.w, G, s.N, optimize=True)); return (V @ T, N @ T) if k == 'north' else (V, N)
    def seqs(s, op, n): return {k: uniform.approach(s.p, k, s.R1[k], s.H[k + '_root'], n, op=op[k]) for k in op}
    def cost(s, op, frames, n=(22, 14, 26), full=False):
        q = s.seqs(op, n); tot = 0.; low = []
        for f in frames:
            B = [s.body(k, *q[k][f]) for k in ('south', 'north')]; m = []
            for a in (0, 1): V, N = B[1 - a]; d, i = cKDTree(V).query(B[a][0][s.arm]); h = np.einsum('ij,ij->i', B[a][0][s.arm] - V[i], N[i]); g = np.where(h > 0, d, -d); m.append(g.min() * 1000); tot += float((np.maximum(.016 - g, 0) ** 2).sum()) * 1e6 / 2000
            low.append((f, round(m[0], 1), round(m[1], 1)))
        return (tot, low) if full else tot


if __name__ == '__main__':
    Q = json.load(open(sys.argv[1])); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); H = dict(np.load(sys.argv[2])); H.pop('open', None); s = Search(p, H); r = np.random.default_rng(int(sys.argv[4])); t0 = time.time(); best = json.loads(json.dumps(uniform.OPEN)); fr = list(range(24, 60, 4)); lim = float(sys.argv[3]); c = s.cost(best, fr); print('start', round(c, 1), flush=True); k = 0; sg = 1.
    lo, hi = np.array([.34, .45, .15, .30]), np.array([.72, 1.35, .58, 1.10])
    while time.time() - t0 < lim:
        k += 1; o = json.loads(json.dumps(best))
        for w in ('south', 'north'):
            for sd in ('left', 'right'):
                if r.random() < .6: o[w][sd] = [float(v) for v in np.clip(np.array(o[w][sd]) + r.normal(0, [.07, .10, .08, .12]) * sg, lo, hi)]
            if r.random() < .4: o[w]['lag'] = float(np.clip(o[w]['lag'] + r.normal(0, .12), 0, .7))
            if r.random() < .3: o[w]['hold'] = float(np.clip(o[w]['hold'] + r.normal(0, .10), 0, .35))
        e = s.cost(o, fr)
        if e < c: best, c = o, e
        elif k % 25 == 0: sg = max(.25, sg * .85)
    t, low = s.cost(best, list(range(22, 60, 2)) + [59], full=True); print('tries', k, 'cost', round(c, 2), 'closest mm (frame, south arm, north arm):', [q for q in low if min(q[1:]) < 14], flush=True); H['open'] = json.dumps(best); np.savez(sys.argv[2].replace('.npz', f'_s{sys.argv[4]}.npz'), **H); print(json.dumps(best))
