"""Where a palm, a chin or an arm presses several layers of cloth together they keep their order: shirt, turned-down collar, the other man's
sleeve, his skin. Heights are measured over the wearer's own skin and relaxed; nothing else of the drape is touched.
python layers.py paths.json in.npz out.npz"""
import os, sys, json, numpy as np, scipy.sparse as sp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scipy.spatial import cKDTree
import body, uniform2, headmesh as hm
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


class Over:
    """Height over a posed skin, with a softened normal so that neighbours agree on what is up."""
    def __init__(s, V, N, keep=None): i = np.arange(len(V)) if keep is None else np.nonzero(keep)[0]; s.V, s.N = V[i], N[i]; s.t = cKDTree(s.V)
    def __call__(s, X, reach=.09): d, i = s.t.query(X, k=12, distance_upper_bound=reach); ok = np.isfinite(d[:, 0]); i = np.where(np.isfinite(d), i, i[:, :1] * ok[:, None]); w = 1 / (np.where(np.isfinite(d), d, 9.) - d[:, :1] + .004) ** 2; w = np.where(ok[:, None], w, 1.); w /= w.sum(1, keepdims=True); n = nrm((s.N[i] * w[..., None]).sum(1)); f = (s.V[i] * w[..., None]).sum(1); h = ((X - f) * n).sum(1); return ok, h, n, X - h[:, None] * n


def order(p, d, log=print, rounds=70, gap=.0016, room=.0034):
    out = {k: d[k] for k in d.files}; who = ('south', 'north'); own = np.array(p.names)[p.w.argmax(0)]; arm = np.array([any(t in q for t in ('arm', 'elbow', 'hand')) for q in own]) & ~p.isHead; X = {w: d[w + '_jacket_X'].astype(float) for w in who}; T = {w: d[w + '_jacket_T'].astype(int) for w in who}; A = {}; fall = {}
    for w in who:
        n = len(X[w]); pc, v = np.zeros(n, int), np.zeros(n); pc[T[w].ravel()] = np.repeat(d[w + '_jacket_pid'].astype(int), 3); v[T[w].ravel()] = d[w + '_jacket_uv'][..., 1].ravel(); names = list(d[w + '_jacket_names']); fall[w] = (pc == names.index('collar')) & (v > uniform2.WEAR[w]['stand'] + .005); e = np.r_[T[w][:, [0, 1]], T[w][:, [1, 2]], T[w][:, [2, 0]]]; a = sp.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); a.data[:] = 1; A[w] = sp.diags(1 / np.asarray(a.sum(1)).ravel()) @ a
    for w, o in (who, who[::-1]):
        V, N = d[w + '_V'].astype(float), hm.normals(d[w + '_V'].astype(float), p.quads); F = Over(V, N, ~arm); Vo = d[o + '_V'].astype(float); ok_, ho, no, fo = F(Vo[arm | p.isHead], .10); ho, fo = ho[ok_ & (ho > 0)], fo[ok_ & (ho > 0)]; lid = cKDTree(fo)
        both = np.concatenate([X[w], X[o]]); nw = len(X[w]); ok, h, n, f = F(both, .075); lay = np.r_[np.where(fall[w], 1, 0), np.full(len(X[o]), 2)]; dl, il = lid.query(f, k=6, distance_upper_bound=.008); top = np.where(np.isfinite(dl), np.append(ho, 9.)[np.where(np.isfinite(dl), il, len(ho))], 9.).min(1) - np.where(lay == 2, .0008, .0030); top[~ok | (lay == 2) | (h > top + .010)] = 9.; use = np.nonzero(ok & (h < .070) & (h > -.004))[0]; tr = cKDTree(f[use]); pr = tr.query_pairs(.0065, output_type='ndarray'); a, b = use[pr[:, 0]], use[pr[:, 1]]; sw = lay[a] > lay[b]; a, b = np.where(sw, b, a), np.where(sw, a, b); k = (lay[a] < lay[b]) & (np.abs(h[a] - h[b]) < .030); a, b = a[k], b[k]; h0 = h.copy(); bad0 = int((h[b] < h[a] + gap * .5).sum()); W_ = sp.block_diag([A[w], A[o]]).tocsr(); low = np.where(lay == 0, room, np.where(lay == 1, room + gap, room + gap)); low = np.minimum(low, np.maximum(h0, .0024)); touched = np.zeros(len(h), bool)
        for r in range(rounds):
            v = h[a] + gap - h[b]; q = v > 0; up, dn = np.zeros(len(h)), np.zeros(len(h)); np.maximum.at(up, b[q], v[q]); np.maximum.at(dn, a[q], v[q]); touched |= (up > 0) | (dn > 0); c = np.where(lay == 2, .25, .5); step = up * c - dn * np.where(lay == 0, .6, .5); g = np.clip(h - h0 + step, -.011, .011); g = g if r > rounds - 12 else .55 * g + .45 * np.asarray(W_ @ g).ravel(); h = np.maximum(np.minimum(h0 + g, np.maximum(top, low)), np.minimum(low, h0)); h = np.where(h0 < low, np.maximum(h, h0), h)
        move = (h - h0) * ok; both = both + n * move[:, None]; X[w], X[o] = both[:nw], both[nw:]; log(w, f'pairs {len(a)}, out of order before {bad0}, after {int((h[b] < h[a] + gap * .3).sum())}; moved {int((np.abs(move) > 2e-4).sum())} points, most {np.abs(move).max() * 1000:.1f} mm')
    for w in who: out[w + '_jacket_X'] = X[w].astype(np.float32)
    return out


if __name__ == '__main__': Q = json.load(open(sys.argv[1])); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); np.savez(sys.argv[3], **order(p, np.load(sys.argv[2]), lambda *a: print(*a, flush=True)))
