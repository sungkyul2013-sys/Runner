"""Sleeves that have slid up a raised forearm. The cloth moves along itself: every point takes the place the drape had further up the sleeve, so
nothing tears, the cuff ends above the wrist clear of thumb and palm, and the length it gave up gathers in rings.
python cuffs.py paths.json in.npz out.npz north:right:millimetres ..."""
import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import body, headmesh as hm
from layers import Over
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
from scipy.sparse import coo_matrix
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12); ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))


def vnormals(X, T): f = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); return nrm(np.stack([np.bincount(T.ravel(), np.repeat(f[:, k], 3), minlength=len(X)) for k in range(3)], 1))


def slide(p, V, o, X, T, uv, pid, names, side, by=.085, span=.40, seed=3, gather=1., log=print):
    e, w = o[p.j(side + '_elbow')], o[p.j(side + '_hand')]; L = np.linalg.norm(w - e); ax = (w - e) / L; own = np.array(p.names)[p.w.argmax(0)]; arm = np.isin(own, [side + '_elbow', side + '_hand', side + '_arm']) | np.array([side + '_hand' in q for q in own])
    k = [i for i, n in enumerate(names) if 'sleeve' in str(n)]; k = min(k, key=lambda i: np.linalg.norm(X[np.unique(T[pid == i])] - (e + w) / 2, axis=1).mean()); f = pid == k; c = T[f].ravel(); q = uv[f].reshape(-1, 2).astype(float); t = (X[c] - e) @ ax / L
    # which way the sleeve runs on its pattern: the direction along which it moves down the forearm
    g = (t > -.1) & (t < .9); a = np.linalg.lstsq(np.c_[q[g], np.ones(g.sum())], t[g], rcond=None)[0][:2]; m = int(np.abs(a).argmax()); sg = np.sign(a[m]); d = (q[:, m] * sg).max() - q[:, m] * sg; b = q[:, 1 - m]; mid = np.median(b[d < .06]); b = b - mid; key = np.round(np.c_[c, b * 1e4, d * 1e4]).astype(np.int64); _, u = np.unique(key, axis=0, return_index=True); c, b, d = c[u], b[u], d[u]
    bins = np.linspace(0, span + by + .02, 40); half = np.array([np.percentile(np.abs(b[np.abs(d - z) < .012]), 99) for z in bins]); H = lambda z: np.interp(z, bins, half); P = np.c_[b, d]; I = LinearNDInterpolator(P, X[c]); J = NearestNDInterpolator(P, X[c]); s = 1 - ss(0, span, d); on = d < span; d2 = d + by * s; b2 = b * H(d2) / H(d) * .996; Y = I(b2[on], d2[on]); log('pattern: length axis', 'uv'[m], 'half width at the cuff and above', H(np.array([0., .1, .2, .4])).round(3), 'finite', np.isfinite(b2).all(), 'outside', int((~np.isfinite(Y).all(1)).sum()), 'of', len(Y)); bad = ~np.isfinite(Y).all(1); Y[bad] = J(b2[on][bad], d2[on][bad])
    Z = X.copy(); n = np.zeros(len(X)); S = np.zeros_like(X); np.add.at(S, c[on], Y); np.add.at(n, c[on], 1.); i = np.nonzero(n)[0]; Z[i] = S[i] / n[i][:, None]; dd = np.full(len(X), 9.); dd[c] = d; th = np.zeros(len(X)); th[c] = b / H(d) * np.pi
    # the cuff keeps its own width: drawn in around the arm where the old sleeve was wider
    tt = (Z[i] - e) @ ax; r = H(dd[i]) / H(dd[i] + by * (1 - ss(0, span, dd[i]))); F = V[arm]; tf = (F - e) @ ax; gz = np.linspace(-.05, L + .03, 30); near = np.linalg.norm(F - e - np.clip(tf, 0, L)[:, None] * ax, axis=1) < .07; F, tf = F[near], tf[near]; cs = np.array([F[np.argsort(np.abs(tf - z))[:60]].mean(0) for z in gz]); ce = np.stack([np.interp(tt, gz, cs[:, k_]) for k_ in range(3)], 1); ce = ce + ax * (tt - (ce - e) @ ax)[:, None]; wr = (1 - ss(.05, .12, dd[i]))[:, None]; Z[i] = Z[i] + (ce - Z[i]) * (1 - np.minimum(r, 1.))[:, None] * wr
    N = vnormals(Z, T); rng = np.random.default_rng(seed); y = dd[i]; an = th[i]; fo = np.zeros(len(i)); zone = ss(.045, .085, y) * (1 - ss(.22, span * .9, y))
    for _ in range(15):          # single folds, each its own place, slant, length around the arm and breadth
        y0, a0, wd, ln, sl = rng.uniform(.055, .27), rng.uniform(-np.pi, np.pi), rng.uniform(.0055, .0125), rng.uniform(.7, 1.9), rng.normal(0, .011); da = (an - a0 + np.pi) % (2 * np.pi) - np.pi; u = (y - y0 - sl * da - .006 * np.sin(1.7 * da + a0)) / wd; fo += rng.uniform(.8, 1.9) * (np.exp(-u * u) - .45 * np.exp(-((np.abs(u) - 1.9) / .9) ** 2)) * np.exp(-(da / ln) ** 4)
    sgn = np.sign(((Z[i] - ce) * N[i]).sum(1).mean()); Z[i] = Z[i] + N[i] * (sgn * np.clip(fo / 1.7, -.7, 1.35) * zone * min(.0046, .052 * by) * gather + sgn * .0010 * zone)[:, None]
    O = Over(V, hm.normals(V, p.quads), arm); ed = np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]; A = coo_matrix((np.ones(2 * len(ed)), (np.r_[ed[:, 0], ed[:, 1]], np.r_[ed[:, 1], ed[:, 0]])), (len(X),) * 2).tocsr(); A.data[:] = 1; dg = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
    for r_ in range(4):
        ok, h, nn, _ = O(Z[i], .06); Z[i] += nn * np.where(ok & (h < .0044), .0044 - h, 0)[:, None]
        if r_ < 3: Q = (A @ Z) / dg[:, None]; Z[i] = Z[i] * .65 + Q[i] * .35
    ok, h, nn, _ = O(Z[i], .06); Z[i] += nn * np.where(ok & (h < .0036), .0036 - h, 0)[:, None]; l0 = np.linalg.norm(X[ed[:, 0]] - X[ed[:, 1]], axis=1); l1 = np.linalg.norm(Z[ed[:, 0]] - Z[ed[:, 1]], axis=1); z = n[ed].all(1); t1 = (Z[i][y < .01] - e) @ ax / L; log(side, str(names[k]), 'moved', len(i), 'points; cuff now ends at', t1.mean().round(2), 'of the forearm; edges 1/50/99 %', np.percentile(l1[z] / l0[z], [1, 50, 99]).round(2)); return Z


if __name__ == '__main__':
    Q = json.load(open(sys.argv[1])); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); d = dict(np.load(sys.argv[2]))
    for a in sys.argv[4:]:
        w, side, *r = a.split(':'); g = lambda k: d[f'{w}_jacket_{k}']; d[w + '_jacket_X'] = slide(p, d[w + '_V'].astype(float), d[w + '_o'].astype(float), g('X').astype(float), g('T').astype(int), g('uv'), g('pid').astype(int), list(g('names')), side, float(r[0]) / 1000 if r else .085, log=lambda *q: print(w, *q, flush=True)).astype(np.float32)
    np.savez(sys.argv[3], **d)
