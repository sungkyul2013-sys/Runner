"""A soldier's soft cotton cap, sewn from a round top, a side strip and a sweat band, then left to slump on his head.
python softcap.py paths.json out.npz [H]"""
import os, sys, json, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tailor as W, drape
from tailor import Piece, Garment, nrm, ss, cKDTree

E6, E2 = np.zeros((0, 6)), np.zeros((0, 2))


def cut(ring, H, r=.1000, side=.041, band=.026, rise=.009):
    """ring(a) -> 3-D point where the lower edge of the cap sits on the head (a: angle, 0 = brow). Top wider than the head: it overhangs."""
    a = np.linspace(0, 2 * np.pi, 241); R = ring(a); per = W.length(np.c_[np.cumsum(np.r_[0, np.linalg.norm(np.diff(R, axis=0), axis=1)]), 0 * a]); c = R[:-1].mean(0); C = 2 * np.pi * r
    disc = np.c_[r * np.sin(a), r * np.cos(a)]; half = [('L', disc[:121]), ('R', disc[120:])]; SD = lambda x: side + rise * np.cos(np.asarray(x) / C * 2 * np.pi); edge = lambda u: np.c_[u, SD(u)]      # taller over the brow than at the nape
    # the strip is drawn at the width of the top; pleats into the band come from the seam being taken in
    st = [('low', np.array([[0, 0], [C, 0.]])), ('e1', np.array([[C, 0], [C, SD(0.)]])), ('up', edge(np.linspace(C, 0, 121))), ('e0', np.array([[0, SD(0.)], [0, 0.]]))]; bd = [('low', np.array([[0, -band], [C, -band]])), ('e1', np.array([[C, -band], [C, 0.]])), ('up', np.array([[C, 0], [0, 0.]])), ('e0', np.array([[0, 0.], [0, -band]]))]
    up = np.array([0, 1., 0])
    def pd(V): q = V / r; l = np.linalg.norm(q, axis=1); an = np.arctan2(V[:, 0], V[:, 1]) % (2 * np.pi); return c + (ring(an) - c) * (l * r / .0925)[:, None] + up * (band + side + .002 * (1 - l ** 2) + rise * np.cos(an) * l)[:, None]
    def ps(V): an = V[:, 0] / C * 2 * np.pi; k = np.clip(V[:, 1] / SD(V[:, 0]), 0, 1); return c + (ring(an) - c) * (1.015 + (r / .0925 - 1.015) * k)[:, None] + up * (band + V[:, 1])[:, None]
    def pb(V): an = V[:, 0] / C * 2 * np.pi; return c + (ring(an) - c) * 1.015 + up * (V[:, 1] + band)[:, None]
    P = [Piece('top', half, pd, 1), Piece('side', [('low1', np.array([[0, 0], [C / 2, 0.]])), ('low2', np.array([[C / 2, 0], [C, 0.]])), st[1], ('up2', edge(np.linspace(C, C / 2, 61))), ('up1', edge(np.linspace(C / 2, 0, 61))), st[3]], ps, -1), Piece('band', [bd[0], bd[1], ('up2', np.array([[C, 0], [C / 2, 0.]])), ('up1', np.array([[C / 2, 0], [0, 0.]])), bd[3]], pb, -1)]
    S = [(('top', 'L'), ('side', 'up1'), True), (('top', 'R'), ('side', 'up2'), True), (('side', 'e0'), ('side', 'e1'), True), (('side', 'low1'), ('band', 'up1'), True), (('side', 'low2'), ('band', 'up2'), True), (('band', 'e0'), ('band', 'e1'), True)]; k = per / C * 1.012
    def scale(nm, x, y): return (np.full_like(x, k) if nm == 'band' else 1 - (1 - k) * (1 - np.clip(y / side, 0, 1) ** .95) if nm == 'side' else np.ones_like(x)), np.ones_like(y)
    return Garment(P, S, H, scale), c


def wear(p, H=.006, tilt=6., at=.099, frames=40, log=print, seed=2, push=((.35, .06, -.012), (-2.2, .05, -.016))):
    """Drape it on the bare head at rest (head frame, metres); the band sits on brow and nape."""
    import headmesh as hm
    k = p.j('head'); V = p.V - p.J[k]; N = hm.normals(p.V, p.quads); m = p.isHead; V, N = V[m], N[m]; t = np.radians(tilt); n = np.array([0, np.cos(t), -np.sin(t)]); d = (V - [0, at, 0]) @ n; b = V[np.abs(d) < .006]; an = np.arctan2(b[:, 0], b[:, 2] - .010); rr = np.hypot(b[:, 0], b[:, 2] - .010); o = np.argsort(an); an, rr = an[o], rr[o]; g = np.linspace(-np.pi, np.pi, 72, endpoint=False); q = np.array([rr[np.abs((an - x + np.pi) % (2 * np.pi) - np.pi) < .12].max() for x in g]); q = np.convolve(np.r_[q[-4:], q, q[:4]], np.ones(9) / 9, 'valid') + .0055
    def ring(a): x = (np.asarray(a) + np.pi) % (2 * np.pi) - np.pi; r = np.interp(x, np.r_[g, np.pi], np.r_[q, q[0]]); X = np.stack([r * np.sin(x), 0 * r, .010 + r * np.cos(x)], -1); X[..., 1] = at + (-(X[..., 2]) * n[2]) / n[1]; return X
    G, c = cut(ring, H); C = W.Sewn(G.X0.copy(), [G], gsm=330., bend=.045, thick=.0022, rough=.012, seed=seed); lo = np.unique(G.T[G.pid == 2]); C.pin = lo; C.w[lo] = 0.; T = cKDTree(V); pos = G.X0[lo].copy(); th = np.where(True, .0042, 0)
    def skin(a, X): d_, i = T.query(X); return V[i][:, None], N[i][:, None], np.zeros((len(X), 1, 3)), np.full((len(X), 1), .0042)
    # lining and interlining keep the sides up; the top sags a little, and he has slept on it
    fl = (np.full((2, 2), -9.), -50., -50., 100.); t0 = time.time(); up_ = np.setdiff1d(np.unique(G.T), lo); hh = G.X0[up_] @ n - ring(np.zeros(1))[0] @ n; soft = 2.2e5 * (1 - .92 * ss(.050, .078, hh)); r_ = np.random.default_rng(seed); wob = sum(np.sin(G.X0[up_] @ r_.normal(0, 60, 3) + r_.uniform(0, 6)) for _ in range(5)) / 5; soft = soft * np.exp(1.6 * wob)
    for f in range(frames):
        F_ = None
        C.frame(E6, E6, E2, pos, pos, sub=26, drag=2.5 if f < frames * .75 else 9., floor=fl, skin=skin, selfc=f > 6, goal=(up_, G.X0[up_], soft))
    log(f'cap {G.n} vertices, {time.time() - t0:.0f} s'); return C.X, G, ring, n


if __name__ == '__main__':
    import body
    Q = json.load(open(sys.argv[1])); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); X, G, ring, n = wear(p, float(sys.argv[3]) if len(sys.argv) > 3 else .006, log=lambda *a: print(*a, flush=True)); a = np.linspace(-np.pi, np.pi, 145); np.savez(sys.argv[2], X=X, T=G.T, uv=G.cuv, pid=G.pid, P=G.P, ring=ring(a), n=n, seams=np.concatenate([np.r_[l, -1] for l, _, _ in G.sewn])); print('height above band mm', (X @ n).max() * 1000 - (ring(np.zeros(1))[0] @ n) * 1000)
