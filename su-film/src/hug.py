"""Contact solver for two people holding each other. The first pose (pair.py) only says where every hand should go; here all joints
are turned until palms and fingertips lie on the other's back and nothing - finger, wrist, forearm, chest, chin - is inside
anything. Distances are taken from the real skin surfaces. python hug.py paths.json out.npz"""
import os, sys, json, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scipy.spatial import cKDTree
from scipy.optimize import least_squares
from scipy.ndimage import map_coordinates
import body, pair, headmesh as hm
from body import rot, ex, ey, ez
from acts import leg
from perf_fit import rodr

TURN = pair.TURN
JOINTS = ['spine_1', 'spine_2', 'spine_3', 'neck', 'head'] + [f'{s}_{j}' for s in ('left', 'right') for j in ('shoulder', 'arm', 'elbow', 'hand')]
SIG = np.radians([5, 5, 5, 9, 11] + [10, 28, 28, 22] * 2)
FING = ('index', 'middle', 'ring', 'pinky')


class Field:
    """Signed distance to a posed skin, on a grid (metres; negative inside)."""
    def __init__(s, V, N, lo, hi, h=.009):
        s.lo, s.h = np.asarray(lo, float), h; n = np.ceil((np.asarray(hi) - s.lo) / h).astype(int) + 1; g = np.stack(np.meshgrid(*[s.lo[i] + h * np.arange(n[i]) for i in range(3)], indexing='ij'), -1).reshape(-1, 3); s.D = Field.exact(V, N, g).reshape(n).astype(np.float32)
    @staticmethod
    def exact(V, N, g):
        d, i = cKDTree(V).query(g, k=4, workers=2); r = g[:, None] - V[i]; t = np.einsum('nkj,nkj->nk', r, N[i]); w = 1 / (d + 1e-4) ** 2; m = (t * w).sum(1) / w.sum(1); sg = np.where(m >= 0, 1., -1.); a = np.clip((d[:, 0] - .008) / .014, 0, 1); return m * (1 - a) + sg * d[:, 0] * a
    def __call__(s, P): return map_coordinates(s.D, ((P - s.lo) / s.h).T, order=1, mode='nearest')


class Solver:
    LO, HI = (-.46, .28, -.52), (.46, 1.30, .52)

    def __init__(s, p):
        s.p = p; n = np.array(p.names)[p.w.argmax(0)]; s.own = n; hd = p.isHead; s.part = np.array(['head' if h else 'hand' if 'hand' in q else 'forearm' if 'elbow' in q else 'upper' if 'arm' in q or 'shoulder' in q else 'leg' if any(t in q for t in ('leg', 'knee', 'foot', 'toe')) else 'trunk' for q, h in zip(n, hd)]); s.N0 = hm.normals(p.V, p.quads); rng = np.random.default_rng(0); pick = lambda k, m: np.sort(rng.permutation(np.nonzero(k)[0])[:m]); front = p.V[:, 2] > -.02; up = p.V[:, 1] > 1.0
        s.sets = dict(hand=pick(s.part == 'hand', 1500), forearm=pick(s.part == 'forearm', 420), upper=pick(s.part == 'upper', 420), trunk=pick((s.part == 'trunk') & front & (p.V[:, 1] > .82), 420), head=pick((s.part == 'head') & (np.abs(p.V[:, 0]) < .11), 700)); s.ids = np.concatenate(list(s.sets.values())); s.seg = {}; a = 0
        for k, v in s.sets.items(): s.seg[k] = slice(a, a + len(v)); a += len(v)
        s.w = p.w[:, s.ids].astype(np.float64); s.V = p.V[s.ids]; h = s.ids[s.seg['hand']]; s.palm = {}; s.left = np.array([q.startswith('left') for q in n[s.ids]])
        from acts import hand_rest
        for sd in ('left', 'right'): u = hand_rest(p, sd)[:, 1]; k = np.array([q.startswith(sd) and 'thumb' not in q for q in n[h]]); s.palm[sd] = np.nonzero(k & (s.N0[h] @ -u > .62))[0]
    def base(s, who, hands): return pair.hug(s.p, who, hands=hands)
    def build(s, who, R0, r0, x):
        """x: root shift (3), rotation vectors of JOINTS, finger curls (left 4, right 4)."""
        n = who == 'north'; root = r0 + x[:3]; R = dict(R0); q = x[3:3 + 3 * len(JOINTS)].reshape(-1, 3)
        for j, w in zip(JOINTS, q): R[j] = R0.get(j, np.eye(3)) @ rodr(w + 1e-12)
        for i, sd in enumerate(('left', 'right')):
            c = x[3 + 3 * len(JOINTS) + 4 * i:][:4]
            for f, a in zip(FING, c):
                for k, w in ((1, .85), (2, 1.), (3, .6)): sg = 1 if sd == 'left' else -1; R[f'{sd}_hand_{f}_{k}'] = R0[f'{sd}_hand_{f}_{k}'] @ rot(np.array([.70, 0, .71 * sg]), np.degrees(a) * w + 1e-6)
        F = s.feet[who]; R = leg(s.p, R, root, 'left', *F[0]); R = leg(s.p, R, root, 'right', *F[1]); return R, root
    def world(s, who, R, root, sub=True):
        G, o = s.p.fk(R, root); V = s.p.skin(s.V, s.w, G, o) if sub else s.p.verts(G, o)
        if who == 'north': V = V @ TURN; o = o @ TURN; G = np.einsum('ij,njk->nik', TURN, G)
        return V, G, o
    def solve(s, rounds=3, log=print):
        p = s.p; two = pair.both(p); s.feet = dict(south=(([.120, .165, -.590], [.13, -.20, 1.2], [.04, -1., .1]), ([-.165, .160, -.575], [-.20, -.20, 1.2], [-.04, -1., .2])), north=(([.165, .165, -.640], [.24, -.30, 1.2], [.06, -1., .10]), ([-.205, .160, -.625], [-.30, -.30, 1.2], [-.08, -1., .15]))); s.feet = {k: tuple(tuple(np.array(q, float) for q in f) for f in v) for k, v in s.feet.items()}; nq = 3 + 3 * len(JOINTS) + 8; X = {k: np.zeros(nq) for k in ('south', 'north')}; B = {k: pair.hug(p, k, hands=two[k][3]) for k in X}; P = {k: s.build(k, *B[k], X[k]) for k in X}
        CL = dict(hand=.011, forearm=.021, upper=.017, trunk=.017, head=.010); W = dict(hand=1 / .0012, forearm=1 / .0015, upper=1 / .002, trunk=1 / .002, head=1 / .002); goal = {k: {sd: s.world(k, *P[k])[2][p.j(sd + '_hand')].copy() for sd in ('left', 'right')} for k in X}
        for r in range(rounds):
            for k, q in (('south', 'north'), ('north', 'south')):
                t0 = time.time(); Vo, Go, oo = s.world(q, *P[q], sub=False); No = hm.normals(Vo, p.quads); E = Field(Vo, No, s.LO, s.HI); Vm, Gm, om = s.world(k, *P[k], sub=False); tr = (s.part == 'trunk') | (s.part == 'leg'); own = Field(Vm[tr], hm.normals(Vm, p.quads)[tr], s.LO, s.HI, .012); sig = np.r_[[.03, .02, .03], np.repeat(SIG, 3), np.full(8, np.radians(16))]
                def res(x):
                    R, root = s.build(k, *B[k], x); V, G, o = s.world(k, R, root); d = E(V); out = [x / sig * .55]
                    for a, g in s.seg.items(): out.append(np.maximum(CL[a] - d[g], 0) * W[a] * .30)
                    dh = d[s.seg['hand']]; L = V[s.seg['forearm']]; out.append(np.maximum(.018 - own(L), 0) / .004 * .25); out.append(np.maximum(.012 - own(V[s.seg['hand']][::3]), 0) / .004 * .2)
                    for sd in ('left', 'right'): e = dh[s.palm[sd]] - CL['hand']; out.append(np.clip(e, 0, .05) / .008 * (9. / np.sqrt(len(e)))); out.append((o[p.j(sd + '_hand')] - goal[k][sd]) / (.007 if (k, sd) == ('north', 'left') else .035))
                    fc = x[-8:]; out.append(np.maximum(-np.radians(12) - fc, 0) / .1); return np.concatenate(out)
                S = least_squares(res, X[k], method='trf', x_scale=sig, max_nfev=14, diff_step=1e-4); X[k] = S.x; P[k] = s.build(k, *B[k], S.x); V = s.world(k, *P[k])[0]; d = E(V); log(f'round {r} {k:5s} cost {S.cost:8.1f}  deepest mm: ' + '  '.join(f'{a} {max(0, -d[g].min()) * 1000:.1f}' for a, g in s.seg.items()) + '   palm gap mm ' + ' '.join(f'{np.median(d[s.seg["hand"]][s.palm[sd]]) * 1000:.0f}' for sd in ('left', 'right')) + f'   {time.time() - t0:.0f} s')
        return P, X
    def report(s, P, log=print):
        W_ = {k: s.world(k, *P[k], sub=False) for k in P}
        for a, b in (('south', 'north'), ('north', 'south')):
            d = Field.exact(W_[b][0], hm.normals(W_[b][0], s.p.quads), W_[a][0]) * 1000; log(a, '  '.join(f'{q}: deepest {max(0, -d[s.part == q].min()):.1f}, sunk {int((d[s.part == q] < -.5).sum())}' for q in ('hand', 'forearm', 'upper', 'trunk', 'head', 'leg')))
        return W_


if __name__ == '__main__':
    Q = json.load(open(sys.argv[1])); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); s = Solver(p); t = time.time(); P, X = s.solve(int(os.environ.get('ROUNDS', 3)), lambda *a: print(*a, flush=True)); W_ = s.report(P, lambda *a: print(*a, flush=True)); out = {}
    for k in P: out |= {k + '_R': np.array([P[k][0].get(n, np.eye(3)) for n in p.names]), k + '_root': P[k][1], k + '_V': W_[k][0], k + '_G': W_[k][1], k + '_o': W_[k][2]}
    np.savez(sys.argv[2], **out); print('done', round(time.time() - t), 's')
